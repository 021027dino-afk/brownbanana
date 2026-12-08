#!/usr/bin/env bash
# Checks scripts/check-skills.py against small fixture repos.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
CHECK="$ROOT/scripts/check-skills.py"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
fail() { echo "FAIL: $*"; exit 1; }

# fixture NAME: a repo with skills a (copied) and b (symlink into .agents), both locked.
fixture() {
  local r="$WORK/$1"
  mkdir -p "$r/.claude/skills/a" "$r/.agents/skills/b"
  echo "---" > "$r/.claude/skills/a/SKILL.md"
  echo "---" > "$r/.agents/skills/b/SKILL.md"
  ln -s ../../.agents/skills/b "$r/.claude/skills/b"
  cat > "$r/skills-lock.json" <<'JSON'
{"version": 1, "skills": {
  "a": {"source": "o/a", "sourceType": "github", "skillPath": "SKILL.md", "computedHash": "x"},
  "b": {"source": "o/b", "sourceType": "github", "skillPath": "SKILL.md", "computedHash": "y"}}}
JSON
  echo "$r"
}

expect_ok() { python3 "$CHECK" "$1" >/dev/null 2>&1 || fail "$2: expected success"; }
expect_err() {
  local out; if out=$(python3 "$CHECK" "$1" 2>&1); then fail "$2: expected failure"; fi
  grep -q "$3" <<<"$out" || fail "$2: output lacks '$3': $out"
}

r=$(fixture ok); expect_ok "$r" "consistent repo"

r=$(fixture unlocked); mkdir -p "$r/.claude/skills/c"; echo "---" > "$r/.claude/skills/c/SKILL.md"
expect_err "$r" "skill dir without lock entry" "c: installed but not in skills-lock.json"

r=$(fixture missing); rm -rf "$r/.claude/skills/a"
expect_err "$r" "lock entry without skill dir" "a: in skills-lock.json but not installed"

r=$(fixture dangling); rm -rf "$r/.agents/skills/b"
expect_err "$r" "dangling symlink" "b: .claude/skills/b is a broken symlink"

r=$(fixture noskillmd); rm "$r/.claude/skills/a/SKILL.md"
expect_err "$r" "dir without SKILL.md" "a: no SKILL.md"

r=$(fixture badentry); python3 - "$r/skills-lock.json" <<'PY'
import json,sys; p=sys.argv[1]; d=json.load(open(p)); del d["skills"]["a"]["source"]; json.dump(d,open(p,"w"))
PY
expect_err "$r" "lock entry missing source" "a: lock entry lacks source"

r=$(fixture strayfile); echo "x" > "$r/.claude/skills/notes.md"
expect_err "$r" "plain file in skills dir" "notes.md: not a skill folder"

r=$(fixture filelink); ln -s ../../.agents/skills/b/SKILL.md "$r/.claude/skills/c"
expect_err "$r" "symlink to a file" "c: not a skill folder"

# Namespaced lock names ("ns::skill") install to "ns-skill".
r=$(fixture namespaced); mkdir -p "$r/.claude/skills/ns-c"; echo "---" > "$r/.claude/skills/ns-c/SKILL.md"
python3 - "$r/skills-lock.json" <<'PY'
import json,sys; p=sys.argv[1]; d=json.load(open(p))
d["skills"]["ns::c"]={"source":"o/c","sourceType":"github","skillPath":"SKILL.md","computedHash":"z"}; json.dump(d,open(p,"w"))
PY
expect_ok "$r" "namespaced skill"

# The real repo must pass.
expect_ok "$ROOT" "this repository"

echo "PASS"
