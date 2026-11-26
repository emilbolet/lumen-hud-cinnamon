#!/bin/bash
# Themes the login screen (LightDM Slick Greeter) with Lumen HUD.
# The login screen runs as the "lightdm" user before anyone logs in, so it can't
# read your home folder: this installs system-wide and needs root.
#
# Usage: sudo ./install-greeter.sh [options]
#   --dry-run      only show what would be done; change nothing
#   --uninstall    put the login screen back the way it was and remove the
#                  system-wide copies of the theme and wallpaper
#   --icons NAME   icon theme for the login screen (default: Mint-Y-Aqua)
#
# Install:
#   - copies Lumen-HUD to /usr/share/themes/Lumen-HUD (replacing an older copy)
#   - copies the wallpaper to /usr/share/backgrounds/lumen-hud/
#   - backs up /etc/lightdm/slick-greeter.conf once, to
#     slick-greeter.conf.lumen-hud-backup (or notes that there was none),
#     then sets theme-name, icon-theme-name, background, background-color,
#     draw-grid=false and draw-user-backgrounds=false in its [Greeter] section.
#     Other settings in that file are kept.
# Mint's "Login Window" settings app edits the same file, so you can still
# change things there afterwards.
#
# Re-run after rebuilding the theme to update the system copy.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"

DRY=0; UNINSTALL=0; ICONS="Mint-Y-Aqua"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --uninstall) UNINSTALL=1 ;;
    --icons) shift; ICONS="${1:-}" ;;
    -h|--help) sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1 (see --help)"; exit 1 ;;
  esac
  shift
done

if (( ! DRY )) && [[ $EUID -ne 0 ]]; then
  echo "This changes system files. Run it with sudo:  sudo $0 $*"
  exit 1
fi

THEME_SRC="$HERE/Lumen-HUD"
WALL_SRC="$HERE/wallpaper/lumen-hud-wallpaper.png"
THEME_DST="/usr/share/themes/Lumen-HUD"
WALL_DIR="/usr/share/backgrounds/lumen-hud"
WALL_DST="$WALL_DIR/lumen-hud-wallpaper.png"
CONF="/etc/lightdm/slick-greeter.conf"
BACKUP="$CONF.lumen-hud-backup"
NONE_MARK="$CONF.lumen-hud-none"   # "there was no slick-greeter.conf before"

run() {
  if (( DRY )); then printf '  [dry-run]'; printf ' %q' "$@"; echo
  else "$@" || { echo "  Failed: $*"; exit 1; }; fi
}
say() { echo "  $*"; }

# set_keys FILE key=value...: set keys in the [Greeter] section, keeping every
# other line (comments, other sections, other keys) as it is.
set_keys() {
  local file="$1"; shift
  if (( DRY )); then say "[dry-run] set in $file [Greeter]: $*"; return; fi
  python3 -I - "$file" "$@" <<'PY' || { echo "  Failed to update $1"; exit 1; }
import os, sys
path, pairs = sys.argv[1], [a.split("=", 1) for a in sys.argv[2:]]
lines = open(path).read().splitlines() if os.path.exists(path) else []
start = next((i for i, l in enumerate(lines) if l.strip() == "[Greeter]"), None)
if start is None:
    if lines and lines[-1].strip():
        lines.append("")
    lines.append("[Greeter]")
    start = len(lines) - 1
end = next((i for i in range(start + 1, len(lines)) if lines[i].strip().startswith("[")), len(lines))
while end > start + 1 and not lines[end - 1].strip():   # add new keys before trailing blank lines
    end -= 1
for key, value in pairs:
    hit = next((i for i in range(start + 1, end)
                if lines[i].split("=", 1)[0].strip() == key and not lines[i].lstrip().startswith("#")), None)
    if hit is None:
        lines.insert(end, f"{key}={value}")
        end += 1
    else:
        lines[hit] = f"{key}={value}"
open(path, "w").write("\n".join(lines) + "\n")
PY
}

if (( UNINSTALL )); then
  echo "Removing the Lumen HUD login screen$( ((DRY)) && echo '  (dry run)')"
  if [[ -f "$BACKUP" ]]; then
    say "Restoring $CONF from $BACKUP"
    run mv -f "$BACKUP" "$CONF"
  elif [[ -f "$NONE_MARK" ]]; then
    say "There was no $CONF before; removing it"
    run rm -f "$CONF" "$NONE_MARK"
  elif [[ -f "$CONF" ]] && grep -q '^theme-name=Lumen-HUD' "$CONF"; then
    say "No backup found; resetting the Lumen HUD keys in $CONF to Mint's defaults"
    set_keys "$CONF" theme-name=Mint-Y-Dark-Aqua icon-theme-name=Mint-Y-Aqua \
      background=/usr/share/backgrounds/linuxmint/default_background.jpg background-color=#000000
  else
    say "$CONF doesn't use Lumen HUD; leaving it alone"
  fi
  if [[ -d "$THEME_DST" ]]; then say "Removing $THEME_DST"; run rm -rf "$THEME_DST"; fi
  if [[ -d "$WALL_DIR" ]]; then say "Removing $WALL_DIR"; run rm -rf "$WALL_DIR"; fi
  if (( DRY )); then echo "Dry run finished; nothing was changed."
  else echo "Done. The change shows the next time the login screen starts (log out, or restart)."; fi
  exit 0
fi

echo "Installing the Lumen HUD login screen$( ((DRY)) && echo '  (dry run)')"
[[ -f "$THEME_SRC/gtk-3.0/gtk.css" ]] || { echo "  Theme not found at $THEME_SRC"; exit 1; }
[[ -f "$WALL_SRC" ]] || { echo "  Wallpaper not found at $WALL_SRC"; exit 1; }
grep -q 'window.background.lightdm box > widget.lightdm' "$THEME_SRC/gtk-3.0/gtk.css" \
  || say "Note: this copy of the theme has no login-screen styling; it will still work, with Mint-Y's look."
[[ -d "/usr/share/icons/$ICONS" ]] || say "Note: icon theme $ICONS isn't installed; the login screen will fall back to another."

say "Copying the theme to $THEME_DST"
run rm -rf "$THEME_DST"
run cp -r "$THEME_SRC" "$THEME_DST"
run chmod -R u=rwX,go=rX "$THEME_DST"

say "Copying the wallpaper to $WALL_DST"
run mkdir -p "$WALL_DIR"
run install -m 644 "$WALL_SRC" "$WALL_DST"

if [[ ! -f "$BACKUP" && ! -f "$NONE_MARK" ]]; then
  if [[ -f "$CONF" ]]; then
    say "Backing up $CONF to $BACKUP"
    run cp -p "$CONF" "$BACKUP"
  else
    say "No $CONF yet; noting that so --uninstall removes it again"
    run touch "$NONE_MARK"
  fi
fi

say "Setting the login screen options in $CONF"
set_keys "$CONF" theme-name=Lumen-HUD "icon-theme-name=$ICONS" "background=$WALL_DST" \
  background-color=#060d14 draw-grid=false draw-user-backgrounds=false
(( DRY )) || chmod 644 "$CONF"

if (( DRY )); then echo "Dry run finished; nothing was changed."
else echo "Done. The new login screen shows the next time it starts (log out, or restart)."; fi
