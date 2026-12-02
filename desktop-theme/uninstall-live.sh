#!/bin/bash
# Removes the Lumen HUD Live Wallpaper extension and its settings.
# Your normal still wallpaper is never changed by the extension, so it shows
# again as soon as the extension is gone. Shortcut for "app/lumen-hud off live".
# Reinstall any time with:  ./install.sh --live
exec "$(cd "$(dirname "$0")/.." && pwd)/app/lumen-hud" off live --yes "$@"
