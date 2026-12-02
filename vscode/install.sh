#!/bin/bash
# Installs the Lumen HUD colour theme into VS Code (or VSCodium / Code - Insiders).
#
# Usage: ./install.sh [--apply] [--code CMD]
#   --apply      also switch VS Code to Lumen HUD ("workbench.colorTheme" in your
#                user settings). The theme you had before is saved so
#                ../uninstall.sh --only vscode can put it back.
#   --code CMD   which editor to install into: code, codium or code-insiders
#                (default: the first of those that's installed)
#
# Without --apply, pick it yourself: Ctrl+K Ctrl+T, then "Lumen HUD".
# Shortcut for "app/lumen-hud on vscode".
set -u
APP="$(cd "$(dirname "$0")/.." && pwd)/app/lumen-hud"
ARGS=(--no-apply)
while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply) ARGS=() ;;
    --code) shift; EDITOR_CMD="${1:-}" ;;
    -h|--help) sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1 (see --help)"; exit 1 ;;
  esac
  shift
done
exec "$APP" on vscode "${ARGS[@]}" ${EDITOR_CMD:+--editor "$EDITOR_CMD"} --yes
