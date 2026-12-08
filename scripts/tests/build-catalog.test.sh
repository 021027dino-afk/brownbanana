#!/usr/bin/env bash
# Checks scripts/build-catalog.py: the page covers every skill and tool, and --check catches a stale page.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BUILD="$ROOT/scripts/build-catalog.py"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
fail() { echo "FAIL: $*"; exit 1; }

# Frontmatter descriptions: plain, quoted and folded YAML all come out as one line.
PYTHONDONTWRITEBYTECODE=1 python3 - "$BUILD" <<'PY' || fail "frontmatter parsing"
import importlib.util, sys
spec = importlib.util.spec_from_file_location("bc", sys.argv[1]); bc = importlib.util.module_from_spec(spec); spec.loader.exec_module(bc)
cases = {
    "---\nname: a\ndescription: Plain text here\n---\n": "Plain text here",
    "---\nname: a\ndescription: \"Quoted: text\"\n---\n": "Quoted: text",
    "---\nname: a\ndescription: >-\n  Folded first\n  and second\nlicense: x\n---\n": "Folded first and second",
    "---\nname: a\ndescription: |-\n  Literal line\n---\n": "Literal line",
    "---\nname: a\n---\n": "",
    "---\nname: a\ndescription: \"Say \\\"hi\\\" now\"\n---\n": 'Say "hi" now',
    "---\nname: a\ndescription: 'It''s here'\n---\n": "It's here",
}
for text, want in cases.items():
    got = bc.description(text)
    assert got == want, (text, got, want)
PY

# Work on a copy of the inputs so the real page is never touched.
copy() {
  local r="$WORK/$1"; mkdir -p "$r/scripts" "$r/docs" "$r/.claude"
  cp -r "$ROOT/.claude/skills" "$r/.claude/skills"; cp -r "$ROOT/.agents" "$r/.agents"
  cp "$ROOT/skills-lock.json" "$ROOT/README.md" "$ROOT/.mcp.json" "$r/"
  cp "$ROOT/.claude/settings.json" "$r/.claude/"; cp "$ROOT/scripts/setup-tools.sh" "$r/scripts/"
  echo "$r"
}

r=$(copy fresh)
python3 "$BUILD" "$r" >/dev/null || fail "build on a copy of this repo"
page="$r/docs/index.html"
for name in $(python3 -c 'import json,sys; print(" ".join(json.load(open(sys.argv[1]))["skills"]))' "$r/skills-lock.json"); do
  grep -qF ">$name<" "$page" || fail "page lacks skill $name"
done
for sha in $(grep -oE '@[0-9a-f]{40}' "$r/scripts/setup-tools.sh" | cut -c2-13); do
  grep -qF "$sha" "$page" || fail "page lacks pinned commit $sha"
done
grep -qF 'chrome-devtools' "$page" || fail "page lacks the MCP server"
# Source repos are counted once even when one repo is both a skill source and a tool.
want=$(python3 -c '
import json, re, sys
r = sys.argv[1]
skills = {v["source"] for v in json.load(open(r + "/skills-lock.json"))["skills"].values()}
tools = set(re.findall(r"=\"([^\"@]+)@[0-9a-f]{40}\"", open(r + "/scripts/setup-tools.sh").read()))
print(len(skills | tools))' "$r")
grep -qF "<dt>출처 저장소</dt><dd class=\"reading\">$want</dd>" "$page" || fail "repo count is not $want distinct repos"
python3 "$BUILD" --check "$r" >/dev/null || fail "--check right after a build"

# A new lock entry the page does not show yet must make --check fail.
python3 - "$r/skills-lock.json" <<'PY'
import json,sys; p=sys.argv[1]; d=json.load(open(p))
d["skills"]["zz-new"]={"source":"o/zz","sourceType":"github","skillPath":"SKILL.md","computedHash":"z"}; json.dump(d,open(p,"w"))
PY
mkdir -p "$r/.claude/skills/zz-new"; printf -- '---\nname: zz-new\ndescription: New one\n---\n' > "$r/.claude/skills/zz-new/SKILL.md"
if out=$(python3 "$BUILD" --check "$r" 2>&1); then fail "--check passed on a stale page"; fi
grep -q "stale" <<<"$out" || fail "--check output lacks 'stale': $out"

# Rows outside the README tools section never supply a run command.
r=$(copy othertable); printf '\n## 기타\n\n| 이름 | 저장소 | 비고 |\n|---|---|---|\n| X | heygen-com/hyperframes | NOT-A-COMMAND |\n' >> "$r/README.md"
python3 "$BUILD" "$r" >/dev/null || fail "build with an extra README table"
if grep -qF "NOT-A-COMMAND" "$r/docs/index.html"; then fail "run command taken from a table outside the tools section"; fi

# A pinned tool with no row in the README tools table is an error, not a blank cell.
r=$(copy norow); sed -i '/^| Kiri |/d' "$r/README.md"
if out=$(python3 "$BUILD" "$r" 2>&1); then fail "build passed without a README row for kiri"; fi
grep -q "kiri" <<<"$out" || fail "error does not name kiri: $out"

# The committed page must be current.
python3 "$BUILD" --check "$ROOT" >/dev/null || fail "docs/index.html is stale: run scripts/build-catalog.py"

echo "PASS"
