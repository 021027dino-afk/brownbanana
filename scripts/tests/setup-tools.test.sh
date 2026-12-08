#!/usr/bin/env bash
# Checks that scripts/setup-tools.sh checks out each tool at its pinned commit.
# Uses awesome-design-md (small, no build step). Needs network access to GitHub.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SCRIPT="$ROOT/scripts/setup-tools.sh"
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
fail() { echo "FAIL: $*"; exit 1; }

pin=$(grep -oE '\[awesome-design-md\]="[^"]+"' "$SCRIPT" | sed -nE 's/.*@([0-9a-f]{40})"/\1/p' || true)
[[ $pin =~ ^[0-9a-f]{40}$ ]] || fail "awesome-design-md has no 40-char commit pin"

# Every tool is pinned to a full commit.
unpinned=$(grep -oE '\[[A-Za-z0-9-]+\]="[^"]+"' "$SCRIPT" | grep -vE '@[0-9a-f]{40}"$' || true)
[ -z "$unpinned" ] || fail "unpinned entries: $unpinned"

# An unknown name is refused with the list of known names, before anything is fetched.
if out=$(TOOLS_DIR="$WORK/tools" "$SCRIPT" no-such-tool 2>&1); then fail "unknown tool name accepted"; fi
grep -q "unknown tool: no-such-tool" <<<"$out" || fail "unknown name message: $out"
grep -q "awesome-design-md" <<<"$out" || fail "unknown name message lacks the known names: $out"

# A clone interrupted after git init (no HEAD yet) is retried, not reported as a broken repo.
mkdir -p "$WORK/tools"; git init -q "$WORK/tools/awesome-design-md"

# Fresh checkout lands on the pinned commit.
TOOLS_DIR="$WORK/tools" "$SCRIPT" awesome-design-md >/dev/null
got=$(git -C "$WORK/tools/awesome-design-md" rev-parse HEAD)
[ "$got" = "$pin" ] || fail "fresh checkout at $got, want $pin"

# An existing checkout at another commit is refused, not silently reused.
git -C "$WORK/tools/awesome-design-md" -c user.name=t -c user.email=t@t commit -q --allow-empty -m drift
if TOOLS_DIR="$WORK/tools" "$SCRIPT" awesome-design-md >/dev/null 2>&1; then
  fail "existing checkout at a different commit was accepted"
fi

echo "PASS"
