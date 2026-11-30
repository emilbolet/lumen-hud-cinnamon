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
elif [ "${1:-}" != "--live" ] && [ "${1:-}" != "--desklet" ]; then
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

# --desklet: install the system-monitor desklet and put one on the desktop.
if [ "${1:-}" = "--desklet" ] || [ "${2:-}" = "--desklet" ]; then
  UUID="lumen-hud-monitor@lumen"
  DESK="$HOME/.local/share/cinnamon/desklets"
  mkdir -p "$DESK"
  rm -rf "$DESK/$UUID"
  cp -r "$HERE/desklet/$UUID" "$DESK/"
  echo "Monitor desklet installed to $DESK/$UUID"
  if command -v gsettings >/dev/null && gsettings get org.cinnamon enabled-desklets >/dev/null 2>&1; then
    CUR="$(gsettings get org.cinnamon enabled-desklets)"
    case "$CUR" in
      *"$UUID"*) echo "It's already on the desktop." ;;
      *)
        # The empty space at the left of the wallpaper, where the HUD centre
        # isn't: x = 150, y centred on 445 in the 2560x1440 wallpaper, which
        # Cinnamon zooms to cover the primary screen. The desklet is ~400 px tall.
        read -r X Y < <(xrandr 2>/dev/null | awk '/ primary /{for(i=1;i<=NF;i++) if ($i ~ /^[0-9]+x[0-9]+\+/) {split($i,a,/[x+]/); w=a[1]; h=a[2]; ox=a[3]; oy=a[4]}}
          END { if (!w) { w=1920; h=1080; ox=0; oy=0 }
                s = (w/2560 > h/1440) ? w/2560 : h/1440
                x = ox + (w - 2560*s)/2 + 145*s; y = oy + (h - 1440*s)/2 + 445*s - 200
                printf "%d %d\n", x, (y < 30 ? 30 : y) }')
        ID="$(gsettings get org.cinnamon next-desklet-id | awk '{print $NF}')"
        ENTRY="'$UUID:$ID:$X:$Y'"
        case "$CUR" in
          "@as []"|"[]") gsettings set org.cinnamon enabled-desklets "[$ENTRY]" ;;
          *) gsettings set org.cinnamon enabled-desklets "${CUR%]}, $ENTRY]" ;;
        esac
        gsettings set org.cinnamon next-desklet-id $(( ID + 1 ))
        echo "Added it to the desktop. Drag it to move it; right-click > Configure for its settings."
        ;;
    esac
  fi
fi
