#!/bin/bash
# Removes the Lumen HUD Monitor desklet (every copy on the desktop) and its settings.
# Shortcut for "app/lumen-hud off desklet".
# Reinstall any time with:  ./install.sh --desklet
exec "$(cd "$(dirname "$0")/.." && pwd)/app/lumen-hud" off desklet --yes "$@"
