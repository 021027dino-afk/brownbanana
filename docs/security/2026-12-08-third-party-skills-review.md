# 외부 스킬 보안 검토 (2026-12-08)

## 범위

`origin/main..claude/laughing-johnson-1hc3a1`에서 추가한 외부 스킬(`.claude/skills/`)의 실행 코드 약 500개(py, mjs, js, ts, sh)와 `scripts/setup-tools.sh`를 봤다. 스킬은 에이전트 권한 그대로 실행되므로, 다음을 위주로 찾았다.

- 외부 입력으로 내부망에 요청을 보내는 코드(SSRF)
- 셸 명령 주입
- 자격 증명과 쿠키 접근
- 원격 코드 다운로드와 실행
- 텔레메트리(사용 통계 전송)

모든 파일을 한 줄씩 읽지는 않았다. 위험 패턴을 검색해 찾은 곳을 추적하는 방식의 집중 검토이고, 전체 감사가 아니다.

## 확인된 문제

### 1. `media-use`: IPv6 안에 담긴 IPv4 주소로 내부망 차단 우회 (보통) — 수정함

- **위치:** `.claude/skills/media-use/scripts/lib/media-fetch.mjs`, `isBlockedAddress`
- **허점:** 이 함수는 미디어 URL과 DNS 응답, 리다이렉트 대상이 공개 주소인지 검사한다. 그런데 IPv6 주소를 IPv6 차단 목록으로만 확인했다. 그래서 IPv4를 감싼 IPv6 형식이 통과했다.
  - NAT64 `64:ff9b::7f00:1` → 127.0.0.1
  - NAT64 `64:ff9b::a9fe:a9fe` → 169.254.169.254 (클라우드 메타데이터)
  - 6to4 `2002:7f00:1::` → 127.0.0.1
  - IPv4 호환 `::127.0.0.1` → 127.0.0.1
- **영향:** NAT64나 6to4 경로가 있는 네트워크라면, 공격자가 지정한 URL이나 그런 주소로 응답하는 DNS 이름으로 로컬 서비스나 메타데이터에 접근할 수 있다.
- **수정 내용:**
  - IPv6 주소에 담긴 IPv4(IPv4 매핑·호환, NAT64 `64:ff9b::/96`, 6to4 `2002::/16`)를 꺼내서 IPv4 차단 목록으로도 검사한다.
  - 공개 경로가 없는 지역용 NAT64 `64:ff9b:1::/48`은 IPv4를 담는 위치가 여러 가지라 통째로 막았다.
  - 자동 보안 검사의 두 번째 지적을 받아 IPv6는 기본 차단으로 바꿨다. IPv4를 꺼낼 수 있는 형식이 아니면 공개 유니캐스트 대역(`2000::/3`)만 허용한다. 그 안에서도 Teredo 터널(`2001::/32`)과 문서용 대역(`3fff::/20`)은 막는다. SIIT 변환 주소(`::ffff:0:0:0/96`)도 IPv4를 꺼내서 검사한다.
- **테스트:**
  - `media-fetch.test.mjs`를 새로 만들었다. 우회 주소 10개와 공개 유니캐스트 밖의 IPv6 주소 3개는 차단되고 공개 주소는 계속 허용되는지 확인한다.
  - 수정 전에 실패하는 것을 확인했다.
  - 수정 후 media-use 테스트 413개를 돌려 실패 0개였다(건너뜀 8개).

**원래 저장소에 올릴 이슈 초안** (heygen-com/hyperframes, `skills/media-use`):

> `isBlockedAddress` in `scripts/lib/media-fetch.mjs` checks IPv6 literals and DNS answers only against the IPv6 block list, so IPv6 forms that embed an IPv4 address pass: NAT64 `64:ff9b::7f00:1` (127.0.0.1), `64:ff9b::a9fe:a9fe` (169.254.169.254), 6to4 `2002:7f00:1::`, IPv4-compatible `::127.0.0.1`. On a network with a NAT64/6to4 path this reaches loopback, private ranges and cloud metadata. Suggested fix: extract the embedded IPv4 (mapped, compatible, SIIT ::ffff:0:0:0/96, 64:ff9b::/96, 2002::/16) and check it against the IPv4 list; block 64:ff9b:1::/48 and Teredo 2001::/32 outright; otherwise allow only global unicast 2000::/3.

## 설정으로 대응한 것

### 2. `media-use`: 사용 통계가 기본으로 켜져 있음 — 이 저장소에서는 끔

- **동작:** `scripts/lib/telemetry.mjs`는 기본적으로 PostHog(`us.i.posthog.com`)에 사용 통계를 보낸다. 코드 설명으로는 작업 내용이나 파일 경로는 보내지 않는다고 한다.
- **대응:** `.claude/settings.json`의 `env`에 `HYPERFRAMES_NO_TELEMETRY=1`, `DO_NOT_TRACK=1`을 넣었다. `optedOut()`이 `true`를 돌려주는 것까지 확인했다. `DO_NOT_TRACK`은 이 값을 따르는 다른 도구들도 함께 끈다.

## 확인했지만 문제가 아닌 것

- **`last30days` 브라우저 쿠키 읽기:** X 로그인용 쿠키(`auth_token`, `ct0`)를 Chrome 디버그 포트나 쿠키 DB에서 읽는다. 사용자 설정이나 환경변수의 `BROWSER_CONSENT`/`FROM_BROWSER`로 명시적으로 동의해야만 동작한다. 프로젝트 안의 설정 파일은 사용자가 `LAST30DAYS_TRUST_PROJECT_CONFIG`로 따로 허용하기 전에는 읽지 않는다. 그래서 받아 온 저장소가 동의를 대신 켤 수는 없다.
- **`webapp-testing/scripts/with_server.py`의 `shell=True`:** 실행할 서버 명령을 사용자가 직접 넘기는 도구다. 같은 사용자 권한 안의 일이라 경계를 넘지 않는다.
- **원격 스크립트 실행:** `curl | sh` 같은 패턴은 없다.
- **사용자 지정 URL 다운로드:** media-use 안에서 사용자가 지정한 URL을 받는 경로는 모두 `media-fetch.mjs`를 거친다(위 1번 수정으로 보호됨).
- **외부 API 호출:** 나머지 fetch는 고정된 API 주소(HeyGen, Together, jsDelivr 등)만 부른다.

## 남은 위험

- **스킬 내용:** 이 검토는 패턴 검색 위주였다. 스킬 설명(SKILL.md) 안의 지시문이 에이전트를 어떻게 움직이는지는 따로 보지 않았다.
- **스킬 갱신 시 수정이 사라짐:** 1번은 받아 온 스킬 파일을 직접 고친 것이라 `skills-lock.json`의 `media-use` 해시와 맞지 않는다. `npx skills update`를 돌리면 원래 코드로 덮어써진다. 원래 저장소에 수정이 반영되기 전에는 갱신 후 이 수정을 다시 적용해야 한다.
- **`setup-tools.sh`:** 13개 저장소를 빌드와 동작을 확인한 커밋으로 고정했다. 이미 받은 폴더가 다른 커밋에 있으면 스크립트가 멈춘다. 다만 빌드할 때 받는 npm·pip·cargo 의존성은 각 저장소의 lock 파일 기준이고, 이 검토에서 따로 보지 않았다.
