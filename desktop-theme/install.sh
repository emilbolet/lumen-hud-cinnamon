#!/bin/bash
# Installs the Lumen HUD theme for the current user.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"

# Remember the current theme and wallpaper so ../uninstall.sh can put them back.
# Saved only once, and only while Lumen HUD isn't active yet, so a reinstall never
# overwrites your real previous settings with Lumen HUD's own.
PREV_CONF="$HOME/.config/lumen-hud/previous.conf"
if [ ! -f "$PREV_CONF" ] && command -v gsettings >/dev/null \
   && CUR_GTK="$(gsettings get org.cinnamon.desktop.interface gtk-theme 2>/dev/null)" \
   && [ "$CUR_GTK" != "'Lumen-HUD'" ]; then
  mkdir -p "$(dirname "$PREV_CONF")"
  {
    echo "# Settings from before Lumen HUD was installed ($(date '+%Y-%m-%d %H:%M')). Used by uninstall.sh."
    for key in "org.cinnamon.desktop.interface gtk-theme" \
               "org.cinnamon.desktop.wm.preferences theme" \
               "org.cinnamon.theme name" \
               "org.cinnamon.desktop.background picture-uri"; do
      echo "$key $(gsettings get $key)"
    done
  } > "$PREV_CONF"
  echo "Saved your current theme and wallpaper to $PREV_CONF"
fi

mkdir -p "$HOME/.themes"
rm -rf "$HOME/.themes/Lumen-HUD"
cp -r "$HERE/Lumen-HUD" "$HOME/.themes/"
echo "Theme installed to ~/.themes/Lumen-HUD"

PICS="$(xdg-user-dir PICTURES 2>/dev/null || echo "$HOME/Pictures")"
mkdir -p "$PICS"
cp "$HERE/wallpaper/lumen-hud-wallpaper.png" "$PICS/"
echo "Wallpaper copied to $PICS/lumen-hud-wallpaper.png"

if command -v gsettings >/dev/null && { [ "${1:-}" = "--apply" ] || [ "${2:-}" = "--apply" ]; }; then
  gsettings set org.cinnamon.desktop.interface gtk-theme 'Lumen-HUD'
  gsettings set org.cinnamon.desktop.wm.preferences theme 'Lumen-HUD'
  gsettings set org.cinnamon.theme name 'Lumen-HUD'
  gsettings set org.cinnamon.desktop.background picture-uri "file://$PICS/lumen-hud-wallpaper.png"
  echo "Applied. (Run without --apply to only copy files.)"
elif [ "${1:-}" != "--live" ]; then
  echo "Now pick Lumen-HUD in System Settings > Themes, or re-run with --apply."
fi

# --live: install and switch on the animated-wallpaper extension.
if [ "${1:-}" = "--live" ] || [ "${2:-}" = "--live" ]; then
  EXT="$HOME/.local/share/cinnamon/extensions"
  mkdir -p "$EXT"
  rm -rf "$EXT/lumen-hud-live@lumen"
  cp -r "$HERE/live-wallpaper/lumen-hud-live@lumen" "$EXT/"
  echo "Live wallpaper extension installed to $EXT/lumen-hud-live@lumen"
  if command -v gsettings >/dev/null; then
    CUR="$(gsettings get org.cinnamon enabled-extensions)"
    case "$CUR" in
      *lumen-hud-live@lumen*) ;;
      "@as []"|"[]") gsettings set org.cinnamon enabled-extensions "['lumen-hud-live@lumen']" ;;
      *) gsettings set org.cinnamon enabled-extensions "${CUR%]}, 'lumen-hud-live@lumen']" ;;
    esac
    echo "Live wallpaper switched on. Settings: System Settings > Extensions > Lumen HUD Live Wallpaper."
  fi
fi
