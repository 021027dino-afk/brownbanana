# game-kit: 게임 개발용 도구 모음

게임은 이 저장소가 아니라 **게임마다 새 프로젝트**에서 만듭니다. 엔진 연동 도구는 엔진(Godot, Unreal)이나 GPU가 있는 PC에서만 돌아가서, 이 저장소의 공통 세션 구성에 넣으면 모든 세션에서 연결 실패만 납니다. 그래서 여기에는 새 게임 프로젝트를 바로 세팅하는 스크립트와, 도구별 설치 방법을 모아 둡니다.

## 새 게임 시작

```bash
bash game-kit/new-game.sh ~/games/my-game godot    # 또는 unreal, none
```

1. [Claude Code Game Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) 템플릿(검토한 커밋으로 고정)을 새 폴더로 복사하고 새 git 저장소로 시작합니다.
2. 고른 엔진의 Claude 연동을 미리 켭니다.
   - `godot`: Godot MCP를 `.mcp.json`에 등록
   - `unreal`: Epic 공식 Unreal 플러그인을 `.claude/settings.json`에 켬
3. 새 폴더에서 `claude`를 실행하고 `/start`로 시작합니다.

## 도구 목록 (모두 GitHub에서 직접 확인)

| 도구 | 주소 | 필요한 것 | 비고 |
|---|---|---|---|
| Claude Code Game Studios | [Donchitos/Claude-Code-Game-Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) (MIT) | Git, Python 3, Bash | 에이전트 49개, 스킬 78개, 훅·규칙 포함 템플릿. Godot·Unity·Unreal 전문 에이전트 있음. `new-game.sh`가 자동으로 받음 |
| Godot MCP | [Coding-Solo/godot-mcp](https://github.com/Coding-Solo/godot-mcp) (MIT) | Godot 4 설치 | 에디터 실행, 프로젝트 실행, 디버그 출력 읽기, 씬 편집. Godot 위치를 못 찾으면 `GODOT_PATH` 환경변수 지정 |
| Unreal Engine Skills (Epic 공식) | [EpicGames/unreal-engine-skills-for-claude-code-plugin](https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin) (MIT) | Unreal 5.7 에디터 | **UnrealClaude 대신 추천.** Anthropic 공식 마켓플레이스에 있고 30개 이상 툴셋(액터, 블루프린트, 머티리얼, Niagara, Sequencer 등) 제공. 에디터를 직접 조작하므로 권한을 주의해서 쓰기 |
| UnrealClaude | [Natfii/UnrealClaude](https://github.com/Natfii/UnrealClaude) | Unreal 5.7 에디터 | 에디터 안에 Claude 채팅 패널을 붙이는 C++ 플러그인. 원하면 `git clone --recurse-submodules`로 받아 게임 프로젝트의 `Plugins/`에 넣고 `Plugins/UnrealClaude/Resources/mcp-bridge`에서 `npm install` |
| ACE-Step 1.5 | [ACE-Step/ACE-Step-1.5](https://github.com/ACE-Step/ACE-Step-1.5) (MIT) | Python 3.11~3.12, GPU 권장 (4GB VRAM부터) | 분위기를 글로 쓰면 배경음악 생성. 생성 음악 상업 이용 가능. 설치 없이 [acemusic.ai](https://acemusic.ai)에서 무료로도 써볼 수 있음 |
| NVIDIA MotionBricks | [NVlabs/GR00T-WholeBodyControl](https://github.com/NVlabs/GR00T-WholeBodyControl)의 `motionbricks/` 폴더 | Python 3.10+, CUDA GPU, Git LFS | 목표 지점을 주면 걷기·달리기·점프 등 캐릭터 모션 생성. 코드는 Apache 2.0, 모델 가중치는 NVIDIA Open Model License(출처 표기 시 상업 이용 가능) |

### ACE-Step 설치 (GPU 있는 PC)

```bash
git clone https://github.com/ACE-Step/ACE-Step-1.5.git
cd ACE-Step-1.5
uv sync
```

이후 실행 방법은 저장소 README의 Quick Start를 따릅니다. 첫 실행 때 모델을 자동으로 받습니다.

### MotionBricks 설치 (NVIDIA GPU 있는 PC)

저장소의 [`motionbricks/README.md`](https://github.com/NVlabs/GR00T-WholeBodyControl/tree/main/motionbricks)의 Setup 절을 따릅니다. Git LFS가 먼저 필요합니다.

## 엔진 고르기

- **Godot**: 가볍고 무료, 2D와 소규모 3D에 좋음. 첫 게임이라면 추천.
- **Unreal**: 고품질 3D. PC 사양이 높아야 하고 프로젝트가 큼.
- 정하지 못했으면 `none`으로 시작해서 템플릿의 `/setup-engine`으로 나중에 정해도 됩니다.
