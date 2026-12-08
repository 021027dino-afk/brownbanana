#!/usr/bin/env bash
# Clone and build the tools from the GitHub top-10 posts into ./tools (gitignored).
# Usage: scripts/setup-tools.sh [name ...]   (no names = all)
# Needs: git, node+corepack, bun, uv, cargo, go (GOTOOLCHAIN=auto fetches the needed Go).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
T="${TOOLS_DIR:-$ROOT/tools}"; V="$T/.venvs"; mkdir -p "$T" "$V"

# Pinned to the commits that were built and smoke-tested on 2026-12-08.
# To update one: check the new commit, then change its SHA here.
declare -A REPO=(
  [orca]="stablyai/orca@6474340e6b604697e91abeeb3081a14fbdf08115"
  [autoclip]="zhouxiaoka/autoclip@964975799f5decb8594bc75ba7770a4cfd91ea8a"
  [CLI-Anything]="HKUDS/CLI-Anything@34f519533bc175d2fe287ab8316b0dd99bb9cc43"
  [AFFiNE]="toeverything/AFFiNE@7974a1d1fbdf84209501709129d215d89060f74b"
  [forma]="wrong-nebula/forma@afcc929145b9e225f439472562b7a4cecd4c4e9e"
  [t3code]="pingdotgg/t3code@05d9838e9d5ca8616bd6a4f385cd1832f965fc18"
  [magpie]="yetone/magpie@9aff4f13b6a27c89059ca32632cfd6507635e134"
  [DeepTutor]="HKUDS/DeepTutor@2f3eada2f7e756d8ff1efa0045722357b6ecd3a6"
  [hyperframes]="heygen-com/hyperframes@ca7744fd14c3d2ac246f9ddfa6e3e2c6af0df9ef"
  [kiri]="libracoder/kiri@c5d1349f3fd6ad56810bca302d7f3c8d4031bb12"
  [claude-mem]="thedotmack/claude-mem@2169963d0d5ce7064ba278e8ead8aaf89b8d4b27"
  [plugins]="cursor/plugins@ecaecf2a4bcdf75d2e0ebfcd3a20dcdbcb2320a8"
  [awesome-design-md]="VoltAgent/awesome-design-md@7bbe41f49bf73c902d5825b4374976c3be3f3f62"
)
names=("$@"); [ ${#names[@]} -eq 0 ] && names=("${!REPO[@]}")
for n in "${names[@]}"; do
  [[ -v REPO[$n] ]] || { echo "unknown tool: $n (known: ${!REPO[*]})" >&2; exit 2; }
done

# Fetch exactly the pinned commit; refuse an existing checkout at any other commit.
clone() {
  local repo=${REPO[$1]%@*} sha=${REPO[$1]#*@} dir="$T/$1"
  # No HEAD means an earlier clone stopped after git init: fetch again.
  if [ ! -d "$dir" ] || ! git -C "$dir" rev-parse -q --verify HEAD >/dev/null; then
    git init -q "$dir"
    git -C "$dir" fetch -q --depth 1 "https://github.com/$repo.git" "$sha"
    git -C "$dir" checkout -q --detach FETCH_HEAD
  fi
  local head; head=$(git -C "$dir" rev-parse HEAD)
  if [ "$head" != "$sha" ]; then
    echo "$1: $dir is at $head, pinned $sha; remove it or update the pin" >&2
    return 1
  fi
}
venv() { [ -d "$V/$1" ] || uv venv -q -p 3.13 "$V/$1"; }

build() {
  local n=$1; cd "$T/$n"
  case $n in
    forma)  cargo build --release -p sculta-cli ;;                       # target/release/sculta
    kiri)   cargo build --release -p kiri -p kiri-init ;;               # target/release/kiri
    magpie) # make cli fails on Linux (darwin-only overlay); build directly
            GOTOOLCHAIN=auto CGO_ENABLED=0 go build -tags "nogui grpcnotrace" -trimpath -ldflags="-s -w" -o magpie . ;;
    DeepTutor) venv deeptutor; VIRTUAL_ENV="$V/deeptutor" uv pip install -q ".[full]" ;;
    autoclip)  venv autoclip;  VIRTUAL_ENV="$V/autoclip"  uv pip install -q -r requirements.txt . ;;
    CLI-Anything) venv clihub; VIRTUAL_ENV="$V/clihub" uv pip install -q pip pillow ./cli-hub ;;
    hyperframes) bun install && bun run build ;;                        # packages/cli/bin/hyperframes.mjs
    claude-mem)  bun install && bun run build ;;
    t3code) corepack pnpm install --frozen-lockfile
            corepack pnpm --filter "$(node -p "require('./apps/web/package.json').name")" run build
            (cd apps/server && corepack pnpm run build:bundle) ;;       # node apps/server/dist/bin.mjs
    orca)   # oxlint-plugin-anti-slop is a lint-only dep fetched from codeload.github.com; drop it if that host is blocked
            dep=$(sed -nE 's/.*"oxlint-plugin-anti-slop": "github:([^#"]+)#([0-9a-f]+)".*/\1\/tar.gz\/\2/p' package.json)
            if [ -n "$dep" ] && ! curl -sfI -m 10 "https://codeload.github.com/$dep" >/dev/null; then
              sed -i '/"oxlint-plugin-anti-slop": "github:/d' package.json
              sed -i '/oxlint-plugin-anti-slop@0.1.2: config\/patches/d' pnpm-workspace.yaml
              corepack pnpm install --no-frozen-lockfile
            else corepack pnpm install --frozen-lockfile; fi
            corepack pnpm run build:cli && corepack pnpm run build:electron-vite ;;
    AFFiNE|plugins|awesome-design-md) : ;;  # AFFiNE: run .docker/selfhost/compose.yml; others are files only
  esac
}

for n in "${names[@]}"; do echo "==> $n"; clone "$n"; build "$n"; done
