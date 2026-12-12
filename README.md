# brownbanana

Claude Code 세션 구성(스킬 + 플러그인)을 보관하는 저장소입니다. 이 저장소로 세션을 열면 아래 구성이 자동으로 적용됩니다.

## 스킬 (`.agents/skills/`, `.claude/skills/`는 심링크)

| 스킬 | 출처 | 용도 |
|---|---|---|
| frontend-design | anthropics/skills | UI 디자인 방향 가이드 |
| ui-ux-pro-max | nextlevelbuilder/ui-ux-pro-max-skill | 스타일·팔레트·폰트·UX 가이드 검색 DB |
| impeccable | pbakaus/impeccable | 기존 UI 진단·비평·다듬기 |
| canvas-design | anthropics/skills | 포스터·아트 PNG/PDF 제작 (한글 폰트 Pretendard, Noto Serif KR 추가) |
| hairline-create | lucasmarkes/hairline | 마우스에 반응하는 아이소메트릭 라인 그래픽을 HTML 한 파일로 제작 |
| hairline-adopt | lucasmarkes/hairline | 기존 SVG(아이콘·로고)를 Hairline 스타일 라인 그래픽으로 변환 |

출처와 해시는 `skills-lock.json`에 있습니다. 갱신: `npx skills add <저장소> --skill <이름>`

## 플러그인 (`.claude/settings.json`)

- 마켓플레이스: `anthropics/claude-plugins-official`, `epoko77-ai/im-not-ai`, `morluto/rea`, `meta/astryx`, `21st-dev/magic-mcp` (뒤의 셋은 검토한 커밋으로 고정)
- code-review, code-simplifier, commit-commands, feature-dev, hookify, plugin-dev, pr-review-toolkit, security-guidance, skill-creator
- humanize-korean (한국어 AI 티 제거)
- rea (리버스 엔지니어링 MCP + 조사 스킬: 네이티브 바이너리, JS/Electron 앱, .NET, 웹사이트, Android 분석)
- astryx (Meta의 React 디자인 시스템 Astryx 사용 안내 스킬. 프로젝트에서는 `npx @astryxdesign/cli init`으로 시작)
- 21st (21st MCP: UI 컴포넌트 검색·설치 + UI 스킬 9개. 처음 쓸 때 21st.dev 로그인(OAuth) 필요)

## MCP 서버 (`.mcp.json`)

| 서버 | 출처 | 용도 |
|---|---|---|
| chrome-devtools | ChromeDevTools/chrome-devtools-mcp | 브라우저 조작·스크린샷·콘솔/네트워크 확인·성능 트레이스·Lighthouse |

`scripts/chrome-devtools-mcp.sh`로 실행합니다. 로컬에서는 설치된 Chrome을 쓰고, 클라우드 세션에서는 내장 Chromium을 헤드리스로 띄웁니다.

## 원칙

기능이 겹치는 스킬·플러그인은 설치하지 않습니다.

## 게임 개발 (`game-kit/`)

게임은 게임마다 새 프로젝트로 만듭니다. `bash game-kit/new-game.sh <새 폴더> [godot|unreal|none]`이 Claude Code Game Studios 템플릿과 엔진 연동(Godot MCP, Epic 공식 Unreal 플러그인)을 세팅합니다. 음악(ACE-Step), 모션(MotionBricks) 같은 GPU 도구의 설치 방법도 [`game-kit/README.md`](game-kit/README.md)에 있습니다.
