#!/bin/sh
# Install the local opencode kit for the current user (Linux / macOS).
#   agents lean, tdd -> ~/.config/opencode/agent; plugins -> ~/.config/opencode/plugin; oc-run.sh -> ~/.config/opencode/bin
#   provider "local" (llama-server) merged into ~/.config/opencode/opencode.json (backup first; needs python3 to merge)
# Usage: sh install.sh [http://127.0.0.1:8080/v1]
set -e
BASE_URL=${1:-http://127.0.0.1:8080/v1}
SRC=$(cd "$(dirname "$0")" && pwd)/opencode
DST=$HOME/.config/opencode
mkdir -p "$DST/agent" "$DST/plugin" "$DST/bin"
cp "$SRC"/agent/*.md "$DST/agent/"
cp "$SRC"/plugin/*.js "$DST/plugin/"
cp "$SRC/oc-run.sh" "$DST/bin/" && chmod +x "$DST/bin/oc-run.sh"
CFG=$DST/opencode.json
if [ -f "$CFG" ]; then
  cp "$CFG" "$CFG.bak-$(date +%Y%m%d%H%M%S)"
  if command -v python3 >/dev/null; then
    python3 - "$CFG" "$SRC/opencode.local.json" "$BASE_URL" <<'EOF'
import json, sys
cfg_path, ex_path, base = sys.argv[1:4]
cfg, ex = json.load(open(cfg_path)), json.load(open(ex_path))
ex["provider"]["local"]["options"]["baseURL"] = base
prov = cfg.setdefault("provider", {})
if "local" in prov:
    print('provider "local" already exists: left unchanged')
else:
    prov["local"] = ex["provider"]["local"]
json.dump(cfg, open(cfg_path, "w"), indent=2)
EOF
  else
    echo "python3 not found: merge provider.local from $SRC/opencode.local.json into $CFG by hand"
  fi
else
  sed "s#http://127.0.0.1:8080/v1#$BASE_URL#" "$SRC/opencode.local.json" > "$CFG"
fi
echo "Installed to $DST. Start llama-server (see docs/hardware.md), then: opencode --agent lean"
