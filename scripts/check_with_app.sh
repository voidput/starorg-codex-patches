#!/usr/bin/env bash
# Parse every patch with the app's own parser (the `starorg-codex` command-line tool).
#
#   scripts/check_with_app.sh [path/to/starorg-codex]
#
# The tool reads own patches from <data>/patches. This script points it at an empty,
# temporary data folder holding a copy of patches/, so it needs no game install and never
# touches your real settings. It fails when the tool reports an error for any file.
# Note: the tool does not know the extra repository rules (text only, guard required);
# scripts/validate.py checks those.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
bin="${1:-starorg-codex}"
command -v "$bin" >/dev/null || { echo "starorg-codex not found: $bin" >&2; exit 2; }

# A tool that has `patches check` (the app's own rules for downloaded repositories) checks the
# repository folder directly. Older tools fall back to reading patches/ as own patches below.
# *.patch2.toml files (options) need a 1.9.0 or later tool: older ones do not read them.
if "$bin" patches check --help >/dev/null 2>&1; then
  exec "$bin" patches check "$root"
fi

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/data/starorg-codex/patches" "$tmp/config" "$tmp/cache"
cp "$root"/patches/*.patch.toml "$tmp/data/starorg-codex/patches/"

XDG_DATA_HOME="$tmp/data" XDG_CONFIG_HOME="$tmp/config" XDG_CACHE_HOME="$tmp/cache" \
  "$bin" patches --json 2>/dev/null >"$tmp/out.json"

python3 - "$tmp/out.json" "$root/patches" <<'PY'
import json, sys
from pathlib import Path

report = json.load(open(sys.argv[1]))
ours = {p.name for p in Path(sys.argv[2]).glob("*.patch.toml")}
errors = [e for e in report.get("errors", []) if e.get("name") in ours]
loaded = {p["id"] for p in report.get("patches", []) if p.get("origin", {}).get("kind") == "user"}
missing = sorted(n for n in ours if n.removesuffix(".patch.toml") not in loaded
                 and n not in {e["name"] for e in errors})
for e in errors:
    print(f"patches/{e['name']}: {e['error']}")
for n in missing:
    print(f"patches/{n}: the app did not load it")
if errors or missing:
    sys.exit(1)
print(f"ok: the app reads all {len(ours)} patch file(s)")
PY
