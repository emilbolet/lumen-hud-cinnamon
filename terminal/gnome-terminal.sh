#!/bin/bash
# Adds (or updates) a "Lumen HUD" profile in GNOME Terminal (Linux Mint's default terminal).
# Usage: ./gnome-terminal.sh [--default] [--transparency N]
#   --default         make Lumen HUD the default profile
#   --transparency N  how see-through the background is, 0-100 (default 22; 0 = solid)
# Re-running updates the existing Lumen HUD profile instead of adding a second one.
set -e
TRANSPARENCY=22
MAKE_DEFAULT=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --default) MAKE_DEFAULT=1 ;;
    --transparency) shift; TRANSPARENCY="$1" ;;
    *) echo "Unknown option: $1"; exit 1 ;;
  esac
  shift
done
if ! [[ "$TRANSPARENCY" =~ ^[0-9]+$ ]] || (( TRANSPARENCY > 100 )); then
  echo "--transparency must be a number from 0 to 100"; exit 1
fi

BASE=/org/gnome/terminal/legacy/profiles:
LIST=$(gsettings get org.gnome.Terminal.ProfilesList list)
UUID=""
for id in $(echo "$LIST" | grep -oE '[0-9a-f-]{36}'); do
  name=$(gsettings get "org.gnome.Terminal.Legacy.Profile:$BASE/:$id/" visible-name 2>/dev/null || true)
  if [[ "$name" == "'Lumen HUD'" ]]; then UUID="$id"; break; fi
done
ACTION="updated"
if [[ -z "$UUID" ]]; then
  UUID=$(cat /proc/sys/kernel/random/uuid)
  if [[ "$LIST" == "@as []" || -z "$LIST" ]]; then NEW="['$UUID']"; else NEW="${LIST%]}, '$UUID']"; fi
  gsettings set org.gnome.Terminal.ProfilesList list "$NEW"
  ACTION="added"
fi
P="org.gnome.Terminal.Legacy.Profile:$BASE/:$UUID/"
gsettings set "$P" visible-name 'Lumen HUD'
gsettings set "$P" use-theme-colors false
gsettings set "$P" background-color '#060d14'
gsettings set "$P" foreground-color '#d4f1fb'
gsettings set "$P" palette "['#0f2130', '#ff4d5e', '#3ddc97', '#ffb020', '#2e8bff', '#b98aff', '#00c8f0', '#b8d8e4', '#2b5568', '#ff7a86', '#6ff0b6', '#ffc95c', '#6fb0ff', '#d2b3ff', '#4fe3ff', '#e6f9ff']"
gsettings set "$P" bold-color-same-as-fg true
gsettings set "$P" bold-is-bright false
gsettings set "$P" cursor-colors-set true
gsettings set "$P" cursor-background-color '#00c8f0'
gsettings set "$P" cursor-foreground-color '#060d14'
gsettings set "$P" highlight-colors-set true
gsettings set "$P" highlight-background-color '#0b6a87'
gsettings set "$P" highlight-foreground-color '#ffffff'
if (( TRANSPARENCY > 0 )); then
  gsettings set "$P" use-transparent-background true
  gsettings set "$P" background-transparency-percent "$TRANSPARENCY"
else
  gsettings set "$P" use-transparent-background false
fi
gsettings set "$P" scrollbar-policy 'never'
if (( MAKE_DEFAULT )); then
  gsettings set org.gnome.Terminal.ProfilesList default "$UUID"
  echo "Lumen HUD profile $ACTION (transparency ${TRANSPARENCY}%) and set as default."
else
  echo "Lumen HUD profile $ACTION (transparency ${TRANSPARENCY}%). Pick it in Terminal > Preferences, or re-run with --default."
fi
