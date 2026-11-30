#!/bin/bash
# Removes the Lumen HUD Monitor desklet (every copy on the desktop) and its settings.
#
# Reinstall any time with:  ./install.sh --desklet
UUID="lumen-hud-monitor@lumen"
DESK_DIR="$HOME/.local/share/cinnamon/desklets/$UUID"
SETTINGS_DIR="$HOME/.config/cinnamon/spices/$UUID"

# 1. Take it off the desktop (only works inside a running desktop session).
if command -v gsettings >/dev/null && gsettings get org.cinnamon enabled-desklets >/dev/null 2>&1; then
  CUR="$(gsettings get org.cinnamon enabled-desklets)"
  NEW="$(python3 -c '
import ast, sys
cur = sys.argv[1].removeprefix("@as ")
print(repr([e for e in ast.literal_eval(cur) if e.split(":")[0] != sys.argv[2]]))
' "$CUR" "$UUID")"
  if [ "$CUR" != "$NEW" ]; then
    gsettings set org.cinnamon enabled-desklets "$NEW"
    echo "Took $UUID off the desktop"
  fi
else
  echo "No desktop session found; skipping the take-off-desktop step (removing the files is enough)."
fi

# 2. Delete the desklet and its saved settings.
rm -rf "$DESK_DIR" "$SETTINGS_DIR"
echo "Removed $DESK_DIR"
echo "Removed $SETTINGS_DIR"
