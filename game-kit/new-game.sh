#!/usr/bin/env bash
# 새 게임 프로젝트를 Claude Code Game Studios 템플릿으로 만들고, 고른 엔진의 Claude 연동을 미리 설정한다.
#
# 사용법: bash game-kit/new-game.sh <새 폴더> [godot|unreal|none]
#   godot  : Godot MCP(Coding-Solo/godot-mcp)를 .mcp.json에 등록. PC에 Godot 4가 설치돼 있어야 함.
#   unreal : Epic 공식 Unreal Engine Skills 플러그인을 .claude/settings.json에 켬. Unreal 5.7 에디터 필요.
#   none   : 템플릿만 (엔진은 나중에 /setup-engine 등으로 결정)
set -euo pipefail

TEMPLATE_REPO=https://github.com/Donchitos/Claude-Code-Game-Studios.git
TEMPLATE_REF=abc0de79d6ceb0b5d7aa693945849b3937afbe6a  # 검토한 커밋으로 고정. 올릴 때 여기만 바꾸면 됨
GODOT_MCP=@coding-solo/godot-mcp@0.1.1

dir=${1:?"사용법: bash game-kit/new-game.sh <새 폴더> [godot|unreal|none]"}
engine=${2:-none}
case "$engine" in godot|unreal|none) ;; *) echo "엔진은 godot, unreal, none 중 하나: $engine" >&2; exit 1;; esac
[[ -e "$dir" ]] && { echo "이미 있는 경로: $dir" >&2; exit 1; }

git clone -q "$TEMPLATE_REPO" "$dir"
git -C "$dir" checkout -q "$TEMPLATE_REF"
rm -rf "$dir/.git"
git -C "$dir" init -q

python3 - "$dir" "$engine" "$GODOT_MCP" <<'PY'
import json, os, sys
d, engine, godot_pkg = sys.argv[1:]
sp = os.path.join(d, ".claude", "settings.json")
s = json.load(open(sp))
if engine == "godot":
    mp = os.path.join(d, ".mcp.json")
    m = json.load(open(mp)) if os.path.exists(mp) else {"mcpServers": {}}
    m.setdefault("mcpServers", {})["godot"] = {"command": "npx", "args": ["-y", godot_pkg]}
    json.dump(m, open(mp, "w"), indent=2); open(mp, "a").write("\n")
    s.setdefault("enabledMcpjsonServers", [])
    if "godot" not in s["enabledMcpjsonServers"]:
        s["enabledMcpjsonServers"].append("godot")
elif engine == "unreal":
    s.setdefault("extraKnownMarketplaces", {})["claude-plugins-official"] = {
        "source": {"source": "github", "repo": "anthropics/claude-plugins-official"}}
    s.setdefault("enabledPlugins", {})["unreal-engine-skills-for-claude-code@claude-plugins-official"] = True
json.dump(s, open(sp, "w"), indent=2); open(sp, "a").write("\n")
PY

echo "완료: $dir (엔진 설정: $engine)"
echo "다음: cd \"$dir\" && claude   → 첫 세션에서 /start 로 시작"
