#!/bin/bash
# Removes everything Lumen HUD installed and puts your previous look back.
# Run it as yourself, not with sudo. It asks for your password only for the
# login screen, which is system-wide.
#
# Usage: ./uninstall.sh [options]
#   --dry-run        only show what would be done; change nothing
#   --yes            don't ask for confirmation
#   --only LIST      run only some parts, comma-separated:
#                      desktop, live, desklet, greeter, flatpak, terminal, prompt, claude,
#                      vscode
#   --theme NAME     switch to this theme instead of the one used before
#                    (for example Mint-Y-Dark-Aqua)
#   --claude-theme T Claude Code theme to switch back to (default: the one saved
#                    in ~/.claude/backups/settings.json.before-lumen-hud, else dark)
#
# What each part does:
#   desktop   switch the GTK / window-border / Cinnamon themes and the wallpaper
#             back to what install.sh saved in ~/.config/lumen-hud/previous.conf
#             (Mint's defaults if nothing was saved, or --theme), and the matching
#             org.gnome.desktop keys; delete ~/.themes/Lumen-HUD (which also holds
#             the lock-screen styling), the copied wallpaper and ~/.config/lumen-hud
#   flatpak   remove the GTK_THEME=Lumen-HUD Flatpak override and the theme-folder
#             access added for it (backs up the override file first)
#   live      switch off and remove the animated-wallpaper extension (uninstall-live.sh)
#   desklet   take the system-monitor desklet off the desktop and remove it
#             (uninstall-desklet.sh)
#   greeter   login screen: runs "sudo desktop-theme/install-greeter.sh --uninstall",
#             which restores /etc/lightdm/slick-greeter.conf and removes
#             /usr/share/themes/Lumen-HUD and /usr/share/backgrounds/lumen-hud.
#             Asks for your password (or fingerprint) at that point.
#   terminal  remove the "Lumen HUD" GNOME Terminal profile (the default moves to
#             another profile)
#   prompt    point the oh-my-posh line in ~/.bashrc back at the theme it used before
#             (or comment it out), after backing up ~/.bashrc; delete lumen-hud.omp.json
#   claude    switch Claude Code back to --claude-theme and delete its Lumen HUD theme
#   vscode    switch VS Code (and VSCodium / Code - Insiders) back to the colour theme
#             saved by vscode/install.sh --apply (VS Code's default if there was none),
#             after backing up settings.json; uninstall the Lumen HUD theme extension
#
# Left alone on purpose: oh-my-posh itself, Nerd Fonts, the icon theme, and the
# transparent-panels extension. They were either there before or are useful anyway.
# Backups made along the way (~/.bashrc.bak-lumen-*, Claude Code settings backups,
# the Flatpak override backup) are kept and listed at the end.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"

DRY=0; YES=0; ONLY="desktop,live,desklet,greeter,flatpak,terminal,prompt,claude,vscode"; THEME=""; CLAUDE_THEME=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --yes|-y) YES=1 ;;
    --only) shift; ONLY="${1:-}" ;;
    --theme) shift; THEME="${1:-}" ;;
    --claude-theme) shift; CLAUDE_THEME="${1:-}" ;;
    -h|--help) sed -n '2,42p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1 (see --help)"; exit 1 ;;
  esac
  shift
done
for p in ${ONLY//,/ }; do
  case "$p" in desktop|live|desklet|greeter|flatpak|terminal|prompt|claude|vscode) ;; *) echo "Unknown part in --only: $p"; exit 1 ;; esac
done
if [[ $EUID -eq 0 ]]; then
  echo "Run this as yourself, not with sudo: it changes your own settings and asks for"
  echo "the password itself when it gets to the login screen."
  exit 1
fi
want() { [[ ",$ONLY," == *",$1,"* ]]; }

# run CMD...: print it, and run it unless --dry-run.
run() {
  if (( DRY )); then printf '  [dry-run]'; printf ' %q' "$@"; echo
  else "$@"; fi
}
say() { echo "  $*"; }
# did PAST FUTURE TEXT: report a change, as "would FUTURE TEXT" in a dry run.
did() { if (( DRY )); then say "would $2 $3"; else say "$1 $3"; fi; }

HAVE_GS=0
if command -v gsettings >/dev/null && gsettings get org.cinnamon.theme name >/dev/null 2>&1; then HAVE_GS=1; fi

echo "Lumen HUD uninstall. Parts: $ONLY$( ((DRY)) && echo '  (dry run)')"
if (( ! DRY && ! YES )); then
  echo "This changes your desktop settings and (for 'prompt') edits ~/.bashrc after backing it up."
  want greeter && echo "For the login screen it will ask for your password (or fingerprint)."
  read -r -p "Continue? [y/N] " a
  [[ "$a" =~ ^[Yy] ]] || { echo "Cancelled."; exit 0; }
fi

# --- desktop -----------------------------------------------------------------
if want desktop; then
  echo "Desktop theme:"
  if (( HAVE_GS )); then
    # install.sh saves the settings it found in previous.conf, one per line:
    #   <schema> <key> <value as gsettings prints it>
    PREV_CONF="${LUMEN_HUD_PREV_CONF:-$HOME/.config/lumen-hud/previous.conf}"
    saved() {  # saved SCHEMA KEY: print the saved value, unless it is a Lumen HUD one
      [[ -f "$PREV_CONF" ]] || return 0
      local v; v="$(awk -v s="$1" -v k="$2" '$1==s && $2==k {sub(/^[^ ]+ [^ ]+ /,""); print; exit}' "$PREV_CONF")"
      [[ "$v" == *Lumen-HUD* || "$v" == *lumen-hud-wallpaper* ]] || echo "$v"
    }
    [[ -f "$PREV_CONF" ]] && did "restoring" "restore" "the settings saved by install.sh"
    # Only touch settings that still point at Lumen HUD.
    for key in "org.cinnamon.desktop.interface gtk-theme" \
               "org.cinnamon.desktop.wm.preferences theme" \
               "org.cinnamon.theme name" \
               "org.cinnamon.desktop.background picture-uri"; do
      cur="$(gsettings get $key)"
      [[ "$cur" == "'Lumen-HUD'" || "$cur" == *lumen-hud-wallpaper* ]] || continue
      prev="$(saved $key)"
      if [[ -n "$THEME" && "$key" != *picture-uri ]]; then
        run gsettings set $key "$THEME"; say "$key -> $THEME"
      elif [[ -n "$prev" ]]; then
        # The saved value is in gsettings' own quoted form, so pass it as-is.
        run gsettings set $key "$prev"; say "$key -> $prev (your previous setting)"
      else
        run gsettings reset $key
        if (( DRY )); then say "$key -> Mint default"; else say "$key -> $(gsettings get $key) (Mint default)"; fi
      fi
    done
    if [[ -f "$PREV_CONF" ]]; then run rm -f "$PREV_CONF"; did removed remove "$PREV_CONF"; fi
    # GTK apps outside Cinnamon read the org.gnome.desktop copies of these two keys.
    for pair in "org.gnome.desktop.interface gtk-theme|org.cinnamon.desktop.interface gtk-theme" \
                "org.gnome.desktop.wm.preferences theme|org.cinnamon.desktop.wm.preferences theme"; do
      gkey="${pair%%|*}"; ckey="${pair##*|}"
      [[ "$(gsettings get $gkey 2>/dev/null)" == "'Lumen-HUD'" ]] || continue
      if (( DRY )); then say "[dry-run] $gkey -> same as $ckey after the step above"; continue; fi
      new="$(gsettings get $ckey)"
      if [[ "$new" == "'Lumen-HUD'" ]]; then gsettings reset $gkey; else gsettings set $gkey "$new"; fi
      say "$gkey -> $(gsettings get $gkey)"
    done
  else
    say "No desktop session found; skipping the theme switch (pick a theme in System Settings > Themes)."
  fi
  if [[ -d "$HOME/.themes/Lumen-HUD" ]]; then run rm -rf "$HOME/.themes/Lumen-HUD"; did removed remove "~/.themes/Lumen-HUD"; fi
  # install.sh copies it to the XDG Pictures folder. Without a user-dirs.dirs,
  # xdg-user-dir answers $HOME instead, so check ~/Pictures as well.
  seen=""
  for d in "$(xdg-user-dir PICTURES 2>/dev/null)" "$HOME/Pictures"; do
    w="${d:-$HOME/Pictures}/lumen-hud-wallpaper.png"
    [[ "$w" == "$seen" ]] && continue; seen="$w"
    if [[ -f "$w" ]]; then run rm -f "$w"; did removed remove "$w"; fi
  done
  # Holds previous.conf (read above) and backups of the theme's own CSS files.
  if [[ -d "$HOME/.config/lumen-hud" ]]; then run rm -rf "$HOME/.config/lumen-hud"; did removed remove "~/.config/lumen-hud"; fi
fi

# --- live wallpaper ----------------------------------------------------------
if want live; then
  echo "Live wallpaper:"
  if [[ -d "$HOME/.local/share/cinnamon/extensions/lumen-hud-live@lumen" ]] || \
     { (( HAVE_GS )) && [[ "$(gsettings get org.cinnamon enabled-extensions)" == *lumen-hud-live@lumen* ]]; }; then
    if (( DRY )); then say "[dry-run] would run desktop-theme/uninstall-live.sh"
    else bash "$HERE/desktop-theme/uninstall-live.sh" | sed 's/^/  /'; fi
  else
    say "not installed"
  fi
fi

# --- monitor desklet ---------------------------------------------------------
if want desklet; then
  echo "Monitor desklet:"
  if [[ -d "$HOME/.local/share/cinnamon/desklets/lumen-hud-monitor@lumen" ]] || \
     { (( HAVE_GS )) && [[ "$(gsettings get org.cinnamon enabled-desklets)" == *lumen-hud-monitor@lumen* ]]; }; then
    if (( DRY )); then say "[dry-run] would run desktop-theme/uninstall-desklet.sh"
    else bash "$HERE/desktop-theme/uninstall-desklet.sh" | sed 's/^/  /'; fi
  else
    say "not installed"
  fi
fi

# --- login screen (system-wide) ------------------------------------------------
if want greeter; then
  echo "Login screen:"
  G="$HERE/desktop-theme/install-greeter.sh"
  C=/etc/lightdm/slick-greeter.conf
  if grep -qs '^theme-name=Lumen-HUD' "$C" || [[ -e /usr/share/themes/Lumen-HUD || -e /usr/share/backgrounds/lumen-hud \
       || -e "$C.lumen-hud-backup" || -e "$C.lumen-hud-none" ]]; then
    if (( DRY )); then
      bash "$G" --uninstall --dry-run | sed 's/^/  /'
    elif sudo bash "$G" --uninstall; then
      :
    else
      say "Not removed (sudo was cancelled or failed). Run it later with:"
      say "  sudo $G --uninstall"
    fi
  else
    say "not installed"
  fi
fi

# --- Flatpak override --------------------------------------------------------
if want flatpak; then
  echo "Flatpak apps:"
  OVR="${XDG_DATA_HOME:-$HOME/.local/share}/flatpak/overrides"
  FOUND=0
  # Global (global) or per-app overrides that set GTK_THEME=Lumen-HUD.
  for f in "$OVR"/*; do
    [[ -f "$f" ]] && grep -qx 'GTK_THEME=Lumen-HUD' "$f" || continue
    FOUND=1
    # Back up into a subfolder: Flatpak reads every file at the top of overrides/.
    BK="$OVR/lumen-hud-backup"; run mkdir -p "$BK"; run cp -p "$f" "$BK/$(basename "$f")"
    if (( ! DRY )); then
      # Edit the file directly: "flatpak override --unset-env" would leave an
      # "unset GTK_THEME" entry behind instead of removing the setting.
      python3 - "$f" <<'PY'
import sys
path = sys.argv[1]
drop_fs = {"xdg-data/themes:ro", "~/.themes:ro"}   # added by the README's Flatpak step
sections = []                                      # [header, [key lines]]
for line in open(path).read().splitlines():
    if line.startswith("["):
        sections.append([line, []]); continue
    if not line.strip() or not sections or line.strip() == "GTK_THEME=Lumen-HUD":
        continue
    if line.startswith("filesystems="):
        keep = [x for x in line[len("filesystems="):].split(";") if x and x not in drop_fs]
        if not keep:
            continue
        line = "filesystems=" + ";".join(keep) + ";"
    sections[-1][1].append(line)
text = "\n\n".join("\n".join([h] + body) for h, body in sections if body)
open(path, "w").write(text + "\n" if text else "")
PY
      [[ -s "$f" ]] || rm -f "$f"
    fi
    did removed remove "the Lumen HUD override from $f (backup in $BK)"
  done
  (( FOUND )) || say "no Lumen HUD Flatpak override found"
fi

# --- GNOME Terminal profile --------------------------------------------------
if want terminal; then
  echo "Terminal profile:"
  BASE=/org/gnome/terminal/legacy/profiles:
  if (( HAVE_GS )) && LIST="$(gsettings get org.gnome.Terminal.ProfilesList list 2>/dev/null)"; then
    IDS=($(echo "$LIST" | grep -oE '[0-9a-f-]{36}'))
    LUMEN=(); OTHERS=()
    for id in "${IDS[@]}"; do
      name="$(gsettings get "org.gnome.Terminal.Legacy.Profile:$BASE/:$id/" visible-name 2>/dev/null)"
      if [[ "$name" == "'Lumen HUD'" ]]; then LUMEN+=("$id"); else OTHERS+=("$id"); fi
    done
    if (( ${#LUMEN[@]} == 0 )); then
      say "no Lumen HUD profile found"
    elif (( ${#OTHERS[@]} == 0 )); then
      say "Lumen HUD is your only profile, so it is kept (GNOME Terminal needs one)."
      say "Add another profile in Terminal > Preferences, then re-run with --only terminal."
    else
      DEF="$(gsettings get org.gnome.Terminal.ProfilesList default | tr -d "'")"
      for id in "${LUMEN[@]}"; do
        if [[ "$DEF" == "$id" ]]; then
          run gsettings set org.gnome.Terminal.ProfilesList default "${OTHERS[0]}"
          say "default profile -> ${OTHERS[0]}"
        fi
      done
      NEW="[$(printf "'%s', " "${OTHERS[@]}")"; NEW="${NEW%, }]"
      run gsettings set org.gnome.Terminal.ProfilesList list "$NEW"
      for id in "${LUMEN[@]}"; do
        run dconf reset -f "$BASE/:$id/"
        did removed remove "Lumen HUD profile $id"
      done
    fi
  else
    say "GNOME Terminal settings not found; skipping"
  fi
fi

# --- oh-my-posh prompt -------------------------------------------------------
if want prompt; then
  echo "oh-my-posh prompt:"
  RC="$HOME/.bashrc"
  if [[ -f "$RC" ]] && grep -q 'lumen-hud\.omp\.json' "$RC"; then
    # The oldest backup made when Lumen HUD was installed holds the line to go back to.
    OLD="$(ls -1 "$HOME"/.bashrc.bak-lumen-2* 2>/dev/null | sort | head -n1)"
    PREV=""
    [[ -n "$OLD" ]] && PREV="$(grep -E '^[^#]*oh-my-posh init' "$OLD" | grep -v 'lumen-hud\.omp\.json' | head -n1)"
    BAK="$HOME/.bashrc.bak-lumen-uninstall-$(date +%Y%m%d-%H%M%S)"
    run cp -p "$RC" "$BAK"; did "backed up" "back up" "~/.bashrc to $BAK"
    if (( ! DRY )); then
      python3 - "$RC" "$PREV" <<'PY'
import sys
path, prev = sys.argv[1], sys.argv[2]
lines = open(path).read().split("\n")
out = []
for l in lines:
    if "lumen-hud.omp.json" in l and not l.lstrip().startswith("#"):
        out.append(prev if prev else "# " + l + "  # disabled by Lumen HUD uninstall")
    else:
        out.append(l)
open(path, "w").write("\n".join(out))
PY
    fi
    if [[ -n "$PREV" ]]; then did "restored" "restore" "the ~/.bashrc prompt line from $(basename "$OLD"): $PREV"
    else did "commented out" "comment out" "the ~/.bashrc prompt line (no earlier oh-my-posh line found)"; fi
  else
    say "no Lumen HUD line in ~/.bashrc"
  fi
  for f in "$HOME/.config/ohmyposh/lumen-hud.omp.json" "$HOME/.config/oh-my-posh/lumen-hud.omp.json"; do
    if [[ -f "$f" ]]; then run rm -f "$f"; did removed remove "$f"; fi
  done
fi

# --- Claude Code theme -------------------------------------------------------
if want claude; then
  echo "Claude Code theme:"
  CS="$HOME/.claude/settings.json"
  if [[ -z "$CLAUDE_THEME" ]]; then
    CLAUDE_THEME="$(grep -oE '"theme"[[:space:]]*:[[:space:]]*"[^"]*"' "$HOME/.claude/backups/settings.json.before-lumen-hud" 2>/dev/null \
                    | head -n1 | sed -E 's/.*"([^"]*)"$/\1/')"
    [[ -z "$CLAUDE_THEME" || "$CLAUDE_THEME" == custom:lumen-hud ]] && CLAUDE_THEME="dark"
  fi
  if [[ -f "$CS" ]] && grep -qE '"theme"[[:space:]]*:[[:space:]]*"custom:lumen-hud"' "$CS"; then
    run cp -p "$CS" "$CS.bak-lumen-uninstall"
    # Edit just that one value so the rest of the file keeps its formatting.
    run sed -i -E "s/(\"theme\"[[:space:]]*:[[:space:]]*)\"custom:lumen-hud\"/\1\"$CLAUDE_THEME\"/" "$CS"
    say "theme -> $CLAUDE_THEME (backup: $CS.bak-lumen-uninstall)"
  else
    say "Claude Code isn't using the Lumen HUD theme"
  fi
  for f in "$HOME/.claude/themes/lumen-hud.json" "$HOME/.claude/themes/lumen-hud-preview.sh"; do
    if [[ -f "$f" ]]; then run rm -f "$f"; did removed remove "$f"; fi
  done
fi

# --- VS Code theme -------------------------------------------------------------
if want vscode; then
  echo "VS Code theme:"
  VS_PREV_FILE="$HOME/.config/lumen-hud/vscode-previous-theme"
  VS_PREV="$(head -n1 "$VS_PREV_FILE" 2>/dev/null || true)"
  FOUND=0
  for pair in "code:$HOME/.config/Code/User/settings.json" \
              "codium:$HOME/.config/VSCodium/User/settings.json" \
              "code-insiders:$HOME/.config/Code - Insiders/User/settings.json"; do
    CMD="${pair%%:*}"; VS="${pair#*:}"
    if [[ -f "$VS" ]] && grep -qE '"workbench\.colorTheme"[[:space:]]*:[[:space:]]*"Lumen HUD"' "$VS"; then
      FOUND=1
      run cp -p "$VS" "$VS.bak-lumen-uninstall"
      if (( ! DRY )); then
        # Text edit, not a JSON rewrite: settings.json may contain comments.
        python3 - "$VS" "$VS_PREV" <<'PYEOF'
import re, sys
path, prev = sys.argv[1], sys.argv[2]
s = open(path).read()
if prev:
    s = re.sub(r'("workbench\.colorTheme"\s*:\s*)"Lumen HUD"', lambda m: m.group(1) + '"' + prev.replace('\\', '\\\\').replace('"', '\\"') + '"', s, count=1)
else:
    # No theme was set before: drop the line, and a trailing comma it leaves dangling.
    s = re.sub(r'\n?[ \t]*"workbench\.colorTheme"\s*:\s*"Lumen HUD"\s*,?', '', s, count=1)
    s = re.sub(r',(\s*})', r'\1', s)
open(path, "w").write(s)
PYEOF
      fi
      did "switched" "switch" "$CMD back to ${VS_PREV:-its default theme} (backup: $VS.bak-lumen-uninstall)"
    fi
    if command -v "$CMD" >/dev/null && "$CMD" --list-extensions 2>/dev/null | grep -qx 'lumen-hud.lumen-hud-theme'; then
      FOUND=1
      run "$CMD" --uninstall-extension lumen-hud.lumen-hud-theme >/dev/null 2>&1
      did "uninstalled" "uninstall" "the Lumen HUD extension from $CMD"
    fi
  done
  (( FOUND )) || say "Lumen HUD isn't installed in VS Code"
  if [[ -f "$VS_PREV_FILE" ]]; then run rm -f "$VS_PREV_FILE"; fi
fi

# --- what's left ---------------------------------------------------------------
BACKUPS=()
for f in "$HOME"/.bashrc.bak-lumen* "$HOME"/.claude/settings.json.bak-lumen* "$HOME"/.claude/backups/*lumen* \
         "$HOME"/.config/Code/User/settings.json.bak-lumen* "$HOME"/.config/VSCodium/User/settings.json.bak-lumen* \
         "${XDG_DATA_HOME:-$HOME/.local/share}/flatpak/overrides/lumen-hud-backup"; do
  [[ -e "$f" ]] && BACKUPS+=("$f")
done
if (( ${#BACKUPS[@]} )); then
  echo
  echo "Backups kept (delete them once you're happy):"
  printf '  %s\n' "${BACKUPS[@]}"
fi

echo
if (( DRY )); then echo "Dry run finished; nothing was changed."
else
  echo "Done. Log out and back in to finish: the lock screen, the panel and open apps keep"
  echo "the old theme until then. Reinstall any time with desktop-theme/install.sh --apply."
fi
