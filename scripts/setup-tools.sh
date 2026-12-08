#!/usr/bin/env bash
# Clone and build the tools from the GitHub top-10 posts into ./tools (gitignored).
# Usage: scripts/setup-tools.sh [name ...]   (no names = all)
# Needs: git, node+corepack, bun, uv, cargo, go (GOTOOLCHAIN=auto fetches the needed Go).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
T="$ROOT/tools"; V="$T/.venvs"; mkdir -p "$T" "$V"

declare -A REPO=(
  [orca]=stablyai/orca [autoclip]=zhouxiaoka/autoclip [CLI-Anything]=HKUDS/CLI-Anything
  [AFFiNE]=toeverything/AFFiNE [forma]=wrong-nebula/forma [t3code]=pingdotgg/t3code
  [magpie]=yetone/magpie [DeepTutor]=HKUDS/DeepTutor [hyperframes]=heygen-com/hyperframes
  [kiri]=libracoder/kiri [claude-mem]=thedotmack/claude-mem [plugins]=cursor/plugins
  [awesome-design-md]=VoltAgent/awesome-design-md
)
names=("$@"); [ ${#names[@]} -eq 0 ] && names=("${!REPO[@]}")

clone() { [ -d "$T/$1" ] || git clone --depth 1 "https://github.com/${REPO[$1]}.git" "$T/$1"; }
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
            if ! curl -sfI -m 10 https://codeload.github.com >/dev/null; then
              sed -i '/"oxlint-plugin-anti-slop": "github:/d' package.json
              sed -i '/oxlint-plugin-anti-slop@0.1.2: config\/patches/d' pnpm-workspace.yaml
              corepack pnpm install --no-frozen-lockfile
            else corepack pnpm install --frozen-lockfile; fi
            corepack pnpm run build:cli && corepack pnpm run build:electron-vite ;;
    AFFiNE|plugins|awesome-design-md) : ;;  # AFFiNE: run .docker/selfhost/compose.yml; others are files only
  esac
}

for n in "${names[@]}"; do echo "==> $n"; clone "$n"; build "$n"; done
