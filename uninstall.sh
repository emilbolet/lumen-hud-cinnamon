#!/bin/bash
# Removes everything Lumen HUD installed and puts your previous look back.
# Run it as yourself, not with sudo: it asks for your password only for the
# login screen, which is system-wide.
#
# This is a shortcut for "app/lumen-hud off ...". The Lumen HUD window
# (app/lumen-hud with no arguments) does the same with a switch per part.
#
# Usage: ./uninstall.sh [options]
#   --dry-run        only show what would be done; change nothing
#   --yes            don't ask for confirmation
#   --only LIST      run only some parts, comma-separated:
#                      desktop, live, desklet, greeter, flatpak, terminal, prompt, claude,
#                      vscode
#   --theme NAME     switch to this theme instead of the one used before
#                    (for example Mint-Y-Dark-Aqua)
#   --claude-theme T Claude Code theme to switch back to (default: the one saved
#                    in ~/.claude/backups/settings.json.before-lumen-hud, else dark)
#
# Left alone on purpose: oh-my-posh itself, Nerd Fonts, the icon theme, and the
# transparent-panels extension. Backups made along the way are kept and listed
# at the end. See app/README.md for what each part changes.
set -u
APP="$(cd "$(dirname "$0")" && pwd)/app/lumen-hud"
PARTS=(all); ARGS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run|--yes|-y) ARGS+=("$1") ;;
    --only) shift; IFS=',' read -r -a PARTS <<< "${1:-}" ;;
    --theme|--claude-theme) ARGS+=("$1" "${2:-}"); shift ;;
    -h|--help) sed -n '2,23p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1 (see --help)"; exit 1 ;;
  esac
  shift
done
exec "$APP" off "${PARTS[@]}" "${ARGS[@]}"
