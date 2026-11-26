#!/bin/bash
# Removes the Lumen HUD Live Wallpaper extension and its settings.
# Your normal still wallpaper (System Settings > Backgrounds) is never changed
# by the extension, so it shows again as soon as the extension is gone.
#
# Reinstall any time with:  ./install.sh --live
UUID="lumen-hud-live@lumen"
EXT_DIR="$HOME/.local/share/cinnamon/extensions/$UUID"
SETTINGS_DIR="$HOME/.config/cinnamon/spices/$UUID"

# 1. Switch it off (only works inside a running desktop session).
if command -v gsettings >/dev/null && gsettings get org.cinnamon enabled-extensions >/dev/null 2>&1; then
  CUR="$(gsettings get org.cinnamon enabled-extensions)"
  NEW="$(python3 -c '
import ast, sys
cur = sys.argv[1].removeprefix("@as ")
print(repr([e for e in ast.literal_eval(cur) if e != sys.argv[2]]))
' "$CUR" "$UUID")"
  if [ "$CUR" != "$NEW" ]; then
    gsettings set org.cinnamon enabled-extensions "$NEW"
    echo "Switched off $UUID"
  fi
else
  echo "No desktop session found; skipping the switch-off step (removing the files is enough)."
fi

# 2. Delete the extension and its saved settings.
rm -rf "$EXT_DIR" "$SETTINGS_DIR"
echo "Removed $EXT_DIR"
echo "Removed $SETTINGS_DIR"
echo "Done. Your still wallpaper is back."
