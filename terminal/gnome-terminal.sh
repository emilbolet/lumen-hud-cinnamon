#!/bin/bash
# Adds (or updates) a "Lumen HUD" profile in GNOME Terminal (Linux Mint's default terminal).
# Usage: ./gnome-terminal.sh [--default] [--transparency N]
#   --default         make Lumen HUD the default profile
#   --transparency N  how see-through the background is, 0-100 (default 22; 0 = solid)
# Re-running updates the existing Lumen HUD profile instead of adding a second one.
# Shortcut for "app/lumen-hud on terminal".
set -u
APP="$(cd "$(dirname "$0")/.." && pwd)/app/lumen-hud"
DEFAULT=(--no-default); ARGS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --default) DEFAULT=() ;;
    --transparency) shift; ARGS+=(--transparency "${1:-}") ;;
    -h|--help) sed -n '2,7p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1"; exit 1 ;;
  esac
  shift
done
exec "$APP" on terminal "${DEFAULT[@]}" "${ARGS[@]}" --yes
