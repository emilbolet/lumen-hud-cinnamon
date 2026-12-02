#!/bin/bash
# Installs the Lumen HUD theme for the current user.
# This is a shortcut for "app/lumen-hud on ...". The Lumen HUD window
# (../app/lumen-hud with no arguments) does the same with a switch per part.
#
# Usage: ./install.sh [--apply] [--live] [--desklet]
#   (no option)  copy the theme to ~/.themes and the wallpaper to Pictures
#   --apply      also switch the theme and wallpaper on (your current ones are
#                saved, so ../uninstall.sh can put them back)
#   --live       also install and switch on the animated-wallpaper extension
#   --desklet    also install the system-monitor desklet and put it on the desktop
set -u
APP="$(cd "$(dirname "$0")/.." && pwd)/app/lumen-hud"
PARTS=(desktop); APPLY=(--no-apply)
for a in "$@"; do
  case "$a" in
    --apply) APPLY=() ;;
    --live) PARTS+=(live) ;;
    --desklet) PARTS+=(desklet) ;;
    -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $a (see --help)"; exit 1 ;;
  esac
done
exec "$APP" on "${PARTS[@]}" "${APPLY[@]}" --yes
