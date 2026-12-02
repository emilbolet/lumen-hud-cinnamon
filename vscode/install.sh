#!/bin/bash
# Installs the Lumen HUD colour theme into VS Code (or VSCodium / Code - Insiders).
#
# Usage: ./install.sh [--apply] [--code CMD]
#   --apply      also switch VS Code to Lumen HUD ("workbench.colorTheme" in your
#                user settings). The theme you had before is saved so
#                ../uninstall.sh --only vscode can put it back.
#   --code CMD   which editor to install into: code, codium or code-insiders
#                (default: the first of those that's installed)
#
# Without --apply, pick it yourself: Ctrl+K Ctrl+T, then "Lumen HUD".
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
APPLY=0; CODE=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply) APPLY=1 ;;
    --code) shift; CODE="${1:-}" ;;
    -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1 (see --help)"; exit 1 ;;
  esac
  shift
done
if [[ -z "$CODE" ]]; then
  for c in code codium code-insiders; do command -v "$c" >/dev/null && { CODE="$c"; break; }; done
fi
[[ -n "$CODE" ]] && command -v "$CODE" >/dev/null || { echo "VS Code not found (tried code, codium, code-insiders)."; exit 1; }
case "$CODE" in
  codium)        SETTINGS="$HOME/.config/VSCodium/User/settings.json" ;;
  code-insiders) SETTINGS="$HOME/.config/Code - Insiders/User/settings.json" ;;
  *)             SETTINGS="$HOME/.config/Code/User/settings.json" ;;
esac

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
VSIX="$(python3 "$HERE/make_vsix.py" "$TMP/lumen-hud-theme.vsix")"
"$CODE" --install-extension "$VSIX" --force
echo "Installed the Lumen HUD theme into $CODE."

if (( APPLY )); then
  mkdir -p "$(dirname "$SETTINGS")" "$HOME/.config/lumen-hud"
  [[ -s "$SETTINGS" ]] || echo '{}' > "$SETTINGS"
  cp -p "$SETTINGS" "$SETTINGS.bak-lumen-$(date +%Y%m%d-%H%M%S)"
  # settings.json may contain comments, so edit the text instead of re-writing it as JSON.
  python3 - "$SETTINGS" "$HOME/.config/lumen-hud/vscode-previous-theme" <<'EOF'
import re, sys, os
path, saved = sys.argv[1], sys.argv[2]
s = open(path).read()
key = re.compile(r'("workbench\.colorTheme"\s*:\s*)"((?:[^"\\]|\\.)*)"')
m = key.search(s)
prev = m.group(2) if m else ""
if prev != "Lumen HUD" and not os.path.exists(saved):
    # An empty file means "there was no colorTheme setting" (VS Code's default theme).
    open(saved, "w").write(prev + ("\n" if prev else ""))
if m:
    s = s[:m.start()] + m.group(1) + '"Lumen HUD"' + s[m.end():]
else:
    i = s.index("{") + 1
    line = '\n    "workbench.colorTheme": "Lumen HUD"'
    if s[i:].lstrip().startswith("}"):   # empty object
        s = s[:i] + line + "\n" + s[i:].lstrip()
    else:
        s = s[:i] + line + "," + s[i:]
open(path, "w").write(s)
EOF
  echo "Switched $CODE to Lumen HUD ($SETTINGS; a backup is next to it)."
else
  echo "Pick it with Ctrl+K Ctrl+T -> Lumen HUD, or re-run with --apply."
fi
