# brownbanana

Claude Code 세션 구성(스킬 + 플러그인)을 보관하는 저장소입니다. 이 저장소로 세션을 열면 아래 구성이 자동으로 적용됩니다.

전체 목록은 `docs/index.html`(스킬 설명, 도구 고정 커밋, 플러그인, 구조도)에서 볼 수 있습니다. 이 쪽은 `scripts/build-catalog.py`가 `skills-lock.json`, `scripts/setup-tools.sh`, 아래 도구 표, `.claude/settings.json`, `.mcp.json`에서 만듭니다. 스킬이나 도구를 바꾸면 스크립트를 다시 돌리세요. PR 검사가 낡은 쪽을 잡습니다.

## 스킬 (`.agents/skills/`, `.claude/skills/`는 심링크)

| 스킬 | 출처 | 용도 |
|---|---|---|
| frontend-design | anthropics/skills | UI 디자인 방향 가이드 |
| ui-ux-pro-max | nextlevelbuilder/ui-ux-pro-max-skill | 스타일·팔레트·폰트·UX 가이드 검색 DB |
| impeccable | pbakaus/impeccable | 기존 UI 진단·비평·다듬기 |
| canvas-design | anthropics/skills | 포스터·아트 PNG/PDF 제작 (한글 폰트 Pretendard, Noto Serif KR 추가) |
| 그 외 anthropics/skills 전체 | anthropics/skills | docx, pdf, pptx, xlsx, skill-creator, mcp-builder, webapp-testing 등 |
| superpowers (15개) | obra/superpowers | 브레인스토밍→계획→TDD→검증 개발 흐름 |
| diagram-design | cathrynlavery/diagram-design | 디자이너 품질 다이어그램 HTML/SVG/PNG |
| last30days | mvanhorn/last30days-skill | 최근 30일 소셜 반응 조사·요약 |
| stitch 스킬 (16개) | google-labs-code/stitch-skills | Google Stitch 디자인 ↔ 코드 |
| security-audit | cloudflare/security-audit-skill | 다단계 보안 감사 |
| hallmark | Nutlope/hallmark | AI 티 안 나는 페이지 디자인 |
| hyperframes 스킬 (9개) | heygen-com/hyperframes | HTML로 영상 제작·렌더 (`tools/hyperframes` CLI와 함께 사용) |

`.claude/skills/`의 위 스킬들은 심링크가 아닌 복사본입니다.

출처와 해시는 `skills-lock.json`에 있습니다. 갱신: `npx skills add <저장소> --skill <이름>`

스킬을 추가하거나 갱신한 뒤에는 `scripts/check-skills.py`로 `skills-lock.json`과 `.claude/skills/`가 맞는지 확인하세요. `npx skills add`가 다른 스킬의 기록까지 바꾸는 일이 있습니다. PR마다 GitHub Actions(`.github/workflows/checks.yml`)가 이 검사와 목록 쪽 최신 여부, 도구 고정 검사, media-use 다운로드 차단 테스트를 돌립니다.

## 도구 (`tools/`, git에는 안 올라감)

`scripts/setup-tools.sh [이름...]`로 받아서 빌드합니다. 이름을 빼면 전부 받습니다. 각 저장소는 빌드와 동작을 확인한 커밋으로 고정돼 있고, 이미 받은 폴더가 다른 커밋이면 멈춥니다. 고정 커밋을 바꾸려면 새 커밋을 확인한 뒤 스크립트의 SHA를 고치세요. 검사: `scripts/tests/setup-tools.test.sh`

| 도구 | 저장소 | 실행 |
|---|---|---|
| Orca | stablyai/orca | `node tools/orca/out/cli/index.js` (데스크톱 앱 필요) |
| AutoClip | zhouxiaoka/autoclip | `tools/.venvs/autoclip/bin/autoclip` |
| CLI-Anything | HKUDS/CLI-Anything | `tools/.venvs/clihub/bin/cli-hub` |
| AFFiNE | toeverything/AFFiNE | `.docker/selfhost/compose.yml`로 자체 호스팅 |
| Forma | wrong-nebula/forma | `tools/forma/target/release/sculta` |
| T3 Code | pingdotgg/t3code | `node tools/t3code/apps/server/dist/bin.mjs` |
| Magpie | yetone/magpie | `tools/magpie/magpie` |
| DeepTutor | HKUDS/DeepTutor | `tools/.venvs/deeptutor/bin/deeptutor` |
| HyperFrames | heygen-com/hyperframes | `node tools/hyperframes/packages/cli/bin/hyperframes.mjs` |
| Kiri | libracoder/kiri | `tools/kiri/target/release/kiri` |
| claude-mem | thedotmack/claude-mem | `bun tools/claude-mem/plugin/scripts/worker-service.cjs start` |
| Cursor 플러그인 | cursor/plugins | 파일만 (Cursor 전용) |
| awesome-design-md | VoltAgent/awesome-design-md | 파일만 (DESIGN.md 134개) |

## 플러그인 (`.claude/settings.json`)

- 마켓플레이스: `anthropics/claude-plugins-official`, `epoko77-ai/im-not-ai`, `morluto/rea`
- code-review, code-simplifier, commit-commands, feature-dev, hookify, plugin-dev, pr-review-toolkit, security-guidance, skill-creator
- humanize-korean (한국어 AI 티 제거)
- rea (리버스 엔지니어링 MCP + 조사 스킬: 네이티브 바이너리, JS/Electron 앱, .NET, 웹사이트, Android 분석)

## MCP 서버 (`.mcp.json`)

| 서버 | 출처 | 용도 |
|---|---|---|
| chrome-devtools | ChromeDevTools/chrome-devtools-mcp | 브라우저 조작·스크린샷·콘솔/네트워크 확인·성능 트레이스·Lighthouse |

`scripts/chrome-devtools-mcp.sh`로 실행합니다. 로컬에서는 설치된 Chrome을 쓰고, 클라우드 세션에서는 내장 Chromium을 헤드리스로 띄웁니다.

## 원칙

기능이 겹치는 스킬·플러그인은 설치하지 않습니다.
