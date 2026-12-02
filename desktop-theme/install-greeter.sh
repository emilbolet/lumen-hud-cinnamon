#!/bin/bash
# Themes the login screen (LightDM Slick Greeter) with Lumen HUD.
# The login screen runs as the "lightdm" user before anyone logs in, so it can't
# read your home folder: this installs system-wide and needs root.
#
# Usage: sudo ./install-greeter.sh [options]
#   --dry-run      only show what would be done; change nothing (no sudo needed)
#   --uninstall    put the login screen back the way it was and remove the
#                  system-wide copies of the theme and wallpaper
#   --icons NAME   icon theme for the login screen (default: Mint-Y-Aqua)
#
# The work is done by app/lumen_hud/greeter_root.py, which the Lumen HUD window
# also uses (it asks for your password itself). See that file for details.
HERE="$(cd "$(dirname "$0")" && pwd)"
export LUMEN_HUD_SCRIPT_NAME="$0"
exec python3 -I "$HERE/../app/lumen_hud/greeter_root.py" "$@"
