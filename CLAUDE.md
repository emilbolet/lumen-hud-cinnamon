# Lumen HUD: project notes for Claude

This folder holds **Lumen HUD**, a custom look for the user's Linux Mint (Cinnamon) PC: a dark holographic-HUD style with deep navy surfaces, cyan glowing edges and thin lines. It was inspired by sci-fi interfaces but is entirely original. Don't use any film or comic names, logos or branding in it.

It was first built and preview-tested in a cloud sandbox (Ubuntu 24.04, Cinnamon 6.0, virtual display), then installed and refined on the user's real PC (Linux Mint 22.3, Cinnamon 6.6.9, X11). It's published at https://github.com/emilbolet/lumen-hud-cinnamon (public, GPL-3.0-or-later because it's derived from Mint-Y). See "Current state" at the bottom.

## What's in this folder

```
app/                    the Lumen HUD control app (Python 3 + GTK 3, no extra packages): a window with a
                        switch/status/Update/options per part, plus a CLI (lumen-hud status|on|off|menu-entry).
                        All install/uninstall logic lives here now; see app/README.md. Parts are in
                        app/lumen_hud/parts/*.py; every change goes through core.Ctx (dry run + log).
                        greeter_root.py is the standalone root half of the login screen (pkexec from the
                        window, sudo via install-greeter.sh).
packaging/              the .deb: make_deb.py (Python + dpkg-deb only) keeps the repo layout under
                        /usr/share/lumen-hud (core.PACKAGED), plus .desktop, polkit policy, prerm, copyright.
                        .github/workflows/deb.yml builds + install-tests it on every push/PR and makes a GitHub
                        release on a v* tag that matches __version__. See packaging/README.md.
terminal/claude-code/   the Claude Code theme (lumen-hud.json + preview script), installed by the app
uninstall.sh            thin wrapper around "app/lumen-hud off"; same options as before.
                        removes everything (theme incl. lock screen, live wallpaper, login screen via sudo,
                        Flatpak override, terminal profile, oh-my-posh line, Claude Code theme, VS Code theme,
                        ~/.config/lumen-hud);
                        --dry-run, --only PARTS, --theme NAME, --yes. Refuses to run as root (it asks for sudo itself,
                        only for the greeter part). Restores the settings install.sh saved to ~/.config/lumen-hud/
                        previous.conf (saved once, only while Lumen HUD isn't active). The user's PC has no such file:
                        it was installed before this existed, so it falls back to Mint defaults. Keeps backups and
                        lists them at the end. Tested for real in a sandbox (fake HOME + dconf copy on a private bus,
                        fake sudo doing unshare -rm with scratch /etc/lightdm, /usr/share/themes, /usr/share/backgrounds).
desktop-theme/
  Lumen-HUD/            the built theme (copy to ~/.themes/)
  install-greeter.sh    wrapper: runs app/lumen_hud/greeter_root.py (sudo); --dry-run, --uninstall, --icons
  install.sh            wrapper for "app/lumen-hud on desktop": copies the theme and wallpaper; --apply also
                        switches them on; --live / --desklet add those parts
  uninstall-live.sh     wrapper for "app/lumen-hud off live"
  live-wallpaper/lumen-hud-live@lumen/   Cinnamon extension: animated wallpaper (installed + enabled on the real PC)
  desklet/lumen-hud-monitor@lumen/       Cinnamon desklet: system monitor (clock, gauges, graphs); install.sh --desklet
  uninstall-desklet.sh  wrapper for "app/lumen-hud off desklet"
  desklet/preview.png   rendered offline from the real desklet.js (generic hostname; see below)
  src/make_live_layers.py  cuts the wallpaper SVG into the extension's layers/*.svg
  wallpaper/            original HUD wallpaper (PNG + SVG source)
  src/build.py          rebuilds the theme from Linux Mint's Mint-Y sources (palette at the top)
  src/overrides/*.scss  the HUD styling layered on top of Mint-Y (gtk3, gtk4, cinnamon)
  src/overrides/screensaver_hud.css  lock-screen styling (plain CSS, appended to the GTK3 CSS by build.py)
  src/overrides/greeter_hud.css      login-screen styling (plain CSS, appended likewise)
  src/thumbnails/       theme-picker thumbnails
  README.md             user-facing install and customisation guide
vscode/                 VS Code colour theme extension (also VSCodium / Code - Insiders)
  themes/lumen-hud-color-theme.json  the theme: workbench colours, TextMate rules, semantic tokens
  make_vsix.py          packs the folder into a .vsix without Node/npm/vsce
  install.sh            wrapper for "app/lumen-hud on vscode": builds + installs the .vsix; --apply sets
                        workbench.colorTheme and saves the old value to ~/.config/lumen-hud/vscode-previous-theme
  images/               icon (SVG source + PNG) and preview.png
terminal/
  gnome-terminal.sh     wrapper for "app/lumen-hud on terminal" (--default, --transparency N)
  alacritty-lumen-hud.toml, kitty-lumen-hud.conf
  claude-code-prompt.md prompt for building a matching Claude Code theme
  oh-my-posh/           lumen-hud.omp.json prompt theme + README
```

## Palette

| Role | Colour |
|---|---|
| Deepest background / panel / terminal bg | `#060d14` |
| Window background | `#0b1622` |
| Views / text fields | `#0a141d` |
| Borders | `#163246` (frame lines `#2b5568`) |
| Main text | `#d4f1fb` |
| Dim text | `#7fa9b8` |
| Accent (glow, focus, progress) | `#00c8f0`; bright `#4fe3ff` |
| Selection | `#0b6a87` with white text |
| Checkbox/switch asset fill | `#00a6cc` |
| Success / warning / error | `#3ddc97` / `#ffb020` / `#ff4d5e` |
| Violet (git sync, plan mode) | `#b98aff` |

## Things learned the hard way

- **Control app** (2026-12-02): Python + GTK 3 was chosen over Rust: it's what Mint's own tools use, it's preinstalled,
  and the window gets the Lumen-HUD GTK 3 styling for free. The parts run in a worker thread and use the
  `gsettings` command (not Gio.Settings) so behaviour matches the old scripts exactly.
  - Testing without touching the real session: a fake `HOME` with `env -i HOME=... dbus-run-session -- ...` gives
    a private dconf database (empty = Mint defaults). The new code was checked against the old scripts by
    installing/uninstalling in twin fake homes and diffing `dconf dump /` plus file checksums: identical.
    The login screen was tested with `unshare -rm` bind mounts and `LUMEN_HUD_ALLOW_ROOT=1`.
  - The GUI was tested on Xephyr with `~/.config/gtk-3.0/settings.ini` in the fake home (theme, Mint-Y-Aqua icons,
    Ubuntu 10) and clicks sent with python-xlib XTest.
  - The old `uninstall.sh` deleted all of `~/.config/lumen-hud` in its desktop step, *before* the VS Code step read
    `vscode-previous-theme` there, so a full uninstall lost the saved VS Code theme. The app removes only
    `previous.conf` and `backup-*` there and drops the folder once it's empty.
  - VS Code leaves an uninstalled extension's folder behind until it next starts; `extensions.json` in the
    extensions folder is the real list.
  - GtkHeaderBar cut the theme's letter-spaced title short ("Lumen H…"), so the window uses a custom title label.

- **Debian package** (2026-12-02): tested by extracting it and mounting it as an overlay over `/usr/share` in
  `unshare -rm` (fake HOME, `LUMEN_HUD_ALLOW_ROOT=1`). An overlay can't copy up the real root-owned
  `/usr/share/themes/Lumen-HUD`, so bind-mount scratch dirs over `/usr/share/themes`, `/usr/share/backgrounds` and
  `/etc/lightdm` to test the login-screen helper and `prerm`. When packaged, pkexec runs `greeter_root.py` itself
  (shebang rewritten to `/usr/bin/python3 -I`) so the polkit action's `exec.path` matches it; matching on python3
  would cover every `pkexec python3`. Removing the package can't undo per-user parts (`lumen-hud off all` first);
  `prerm remove` restores the login screen.

- **Terminal transparency:** Mint-Y sets `-TerminalScreen-background-darkness: 1.0` on `vte-terminal`, which forces GNOME Terminal fully opaque no matter what the profile says. `build.py` strips it from the compiled GTK3 CSS. Keep that step if you change the build.
- **Transparent panels extension** (`transparent-panels@germanfr`): when its "Use current theme styles" switch is on, it adds the classes `.panel-transparent`, `.panel-transparent-with-shadow` or `.panel-semi-transparent` to the panel, but only while no window is maximized. HUD versions of all three are at the bottom of `src/overrides/cinnamon_hud.scss`. Tested working on Cinnamon 6.0.
- **Window title bars** (Muffin/Metacity) take their colours from the GTK theme's `@define-color wm_*` values, so `metacity-1/` is just a copy of Mint-Y's.
- The theme is **dark-only**. `defaults-light.css` for libadwaita/libAdapta is a copy of the dark one.
- GNOME's own libadwaita apps (for example from Flathub) ignore GTK themes. Mint's own apps use libAdapta and follow the theme.
- **oh-my-posh:** the config is version 4 and validates against the official schema. It's now installed and in use on the real PC (oh-my-posh 31.4.0, MesloLGM Nerd Font Mono 10 in the Lumen HUD terminal profile). `terminal/oh-my-posh/preview-oh-my-posh.png` is still the hand-drawn mock-up from the sandbox, where downloading oh-my-posh was blocked. Nobody has recorded a comparison between it and the real output. The collapsing "transient" prompt only works in zsh, fish, or bash with ble.sh.
- `build.py` needs a checkout of `https://github.com/linuxmint/mint-themes` plus `inkscape`, `optipng` and `pysassc` (from `python3-libsass`). Run it as `python3 src/build.py <mint-themes-dir> <out-dir>`. It takes about a minute, because it re-renders the bitmap assets with Inkscape.
- **Lock screen** (cinnamon-screensaver 6.6.3, tested in Xephyr on the real PC): it uses the GTK theme's CSS only if that CSS contains `.csstage`, and then skips its own fallback `/usr/share/cinnamon-screensaver/cinnamon-screensaver.css` entirely. So `screensaver_hud.css` must cover every class in that fallback. Its lookup uses the `gtk-theme-name` setting, so `GTK_THEME=` doesn't trigger it in a test. Use a temporary `XDG_CONFIG_HOME` with `gtk-3.0/settings.ini` instead, plus `dbus-run-session` and `cinnamon-screensaver-command -l` on a Xephyr display. The user's PC has a fingerprint reader, so the password field only appears after the fingerprint prompt (about 30 s in the test). Selectors start with `window.csstage` and use `:not(.flat)` chains to beat the general button rules in `gtk3_hud.scss`.
- **Login screen** (slick-greeter 2.2.6): it runs as `lightdm`, and the user's home folder is mode 750, so the theme and wallpaper must be in `/usr/share` (`install-greeter.sh`). Most of it is drawn in Vala/cairo with fixed colours: the top-bar fill (blurred wallpaper + 55% grey), the login box fill and border, and the white name label (`override_color` beats theme CSS). Themeable widgets carry the class `.lightdm`. The top bar is 24px tall inside a 32px GtkEventBox (CSS node `widget`). Inset box-shadows don't paint on that box but borders do, hence the 8px gradient `border-image`. Rows and top-bar items have no hover state. Test without root: `unshare -rm`, bind-mount scratch dirs over `/etc/lightdm` (and `/usr/share/themes`, `/usr/share/backgrounds` to test the script), `GSETTINGS_BACKEND=memory` (it writes conf values into gsettings), then `slick-greeter --test-mode` on Xephyr. That shows fake users on 800x600 + 640x480 monitors. With `--test-mode`, ~/.themes takes precedence over /usr/share/themes, so set a throwaway HOME.
- **Animated wallpaper extension** (tested on the real PC, Cinnamon 6.6.9, X11, Iris Xe, 1080p):
  - Add the scene as a *child of `global.background_actor`*. Siblings in `global.window_group` and children of `global.bottom_window_group` get restacked by Muffin, which pushes them above the windows or above the Nemo desktop-icon window.
  - In this Clutter version, `Clutter.Timeline` has no `actor` property, and the container signal is `actor-added`, not `child-added`. A failed `enable()` leaves actors on screen unless it cleans them up, which it now does.
  - Drive everything from a single `GLib.timeout` at the frame-rate setting. Clutter timelines and `actor.ease()` repaint at the full 60 Hz.
  - Avoid St widgets with `box-shadow`: they made *every* stage repaint about 7% of a core more expensive. Use Clutter actors and textures drawn once with cairo or SVG. Cost now: about 7% of one core at 20 fps.
  - Writing the settings JSON doesn't reload settings. Cinnamon only re-reads them on the DBus call `org.Cinnamon.updateSetting(uuid, instance, key, value)`, the one its Settings dialog uses.
  - `org.Cinnamon.Eval` over DBus works for inspecting the stage.
- **Monitor desklet** (tested on the real PC, Cinnamon 6.6.9):
  - The `Desklet` base class owns `_header`, `_menu`, `_drag*`, `_uuid`, `_meta` and more. Naming a method `_header` silently replaced it and painting failed, so the drawing methods are all `_draw*`.
  - Reload after copying new files: `gdbus call --session --dest org.Cinnamon --object-path /org/Cinnamon --method org.Cinnamon.ReloadXlet lumen-hud-monitor@lumen DESKLET`. Errors land in `~/.xsession-errors`.
  - Everything is one `St.DrawingArea` painted with cairo + PangoCairo. Pango `letter_spacing` is in 1024ths of a *point*, so `_text()` takes px and multiplies by 0.75.
  - It can be rendered without Cinnamon: run `desklet.js` with `cjs` (gjs isn't installed; Cinnamon's fork is `cjs`) after swapping `imports.gi.St` and `imports.ui.*` for small stubs, and call the repaint handler with a context on a `Cairo.ImageSurface`. Set `host` to something generic before rendering a preview for the repo.
  - `enabled-desklets` entries are `uuid:id:x:y`; `install.sh` takes the id from `org.cinnamon next-desklet-id` and bumps it.
- **VS Code theme** (VS Code 1.148, tested in Xephyr on the real PC):
  - Test without touching the real setup: `code --user-data-dir X --extensions-dir Y --install-extension t.vsix`, then launch with the same two flags on a Xephyr display (plus `--disable-gpu`, and a throwaway `HOME`). A theme file copied over the installed one is picked up live; `Developer: Reload Window` re-applies it fully.
  - For the terminal in `images/preview.png`, a terminal profile runs `bash --rcfile` with a script that sets a generic `pilot@lumen-hud` prompt and runs the demo commands. Use `Terminal: Kill All Terminals` and then a new terminal, or VS Code restores the old buffer.
  - Don't judge similar light colours (`#4fe3ff`, `#d4f1fb`, `#d2b3ff`) from a scaled-down screenshot; they look alike. Sample the pixels with ImageMagick, or check which rule wins by running vscode-textmate offline: `ELECTRON_RUN_AS_NODE=1 /usr/share/code/code script.js`, requiring `node_modules.asar/vscode-textmate` and `vscode-oniguruma` (its `onig.wasm` is in `node_modules.asar.unpacked`).
  - `install.sh --apply` and `uninstall.sh` edit `settings.json` as text, because it may contain comments and trailing commas. Tested with a fake HOME: settings with comments, `{}`, no file, and running install twice.
- **Retaking the preview screenshots** (all in Xephyr on the real PC, none touching the real session; never show the user's real name or hostname):
  - Lock screen (1280x720): run a *scratch copy* of `/usr/share/cinnamon-screensaver` with the launcher's `GI_TYPELIB_PATH`/`LD_LIBRARY_PATH`. Patch its `unlock.py` so `set_user_details` sets "HUD Pilot" (AccountsService otherwise supplies the real name) and `on_authentication_info_changed` calls `on_authentication_prompt_changed(..., "Password:")`, because the fingerprint prompt never times out. `GSETTINGS_BACKEND=keyfile` with `$XDG_CONFIG_HOME/glib-2.0/settings/keyfile` sets the wallpaper. Type into it with python-xlib XTest (no xdotool).
  - Login screen (800x600 crop of a 1440x600 Xephyr): `unshare -rmu`, then `hostname lumen-hud` and the bind mounts described above.
  - Transparent panels (1440x300 screen, bottom 208 px of each capture): run `cinnamon` with a throwaway HOME and the keyfile backend. Muffin switches Xephyr to 1600x1200, so set `xrandr --output default --mode 1440x300` afterwards. Start `csd-xsettings` (for the GTK theme in Nemo). `csd-background` doesn't draw here, so set `_XROOTPMAP_ID` to a pixmap yourself (python-xlib). To change the extension's mode, write the spices JSON and *then* call `org.Cinnamon.updateSetting`: `remoteUpdate` ignores the payload and just re-reads the file. Maximize a window with `org.Cinnamon.Eval`. Labels: Noto-Sans-Bold 24 on a dark box (Ubuntu is a variable font and comes out regular in ImageMagick).

## Current state (2026-12-02)

Installed on the user's PC:
- Desktop theme Lumen-HUD for GTK, window borders and Cinnamon, the wallpaper, and Mint-Y-Aqua icons.
- The lock-screen styling, which is part of the GTK3 CSS.
- The animated wallpaper extension.
- The monitor desklet (added 2026-11-30): `lumen-hud-monitor@lumen:1:108:133`, in the space at the left of the wallpaper. The wallpaper's readout bars and bracket that used to sit there were removed (SVG, PNG, live layers and the extension's bar animation with its `animate-bars` setting), and the new PNG is in `~/Pictures`. The login screen's copy in `/usr/share/backgrounds/lumen-hud/` was updated on 2026-12-02 (`app/lumen-hud on greeter`). The lock-screen, login-screen and transparent-panels previews were retaken on 2026-11-30 without the bars. `preview.png` and the thumbnails never showed them (windows cover that area).
- transparent-panels@germanfr set to semi-transparent, with "Use current theme styles" on.
- The Lumen HUD GNOME Terminal profile, as the default at 22% transparency.
- The oh-my-posh prompt (`~/.config/ohmyposh/lumen-hud.omp.json`; the line in `~/.bashrc` was backed up first).
- The Claude Code theme `custom:lumen-hud`.
- The VS Code theme (added 2026-12-02): extension `lumen-hud.lumen-hud-theme`, switched on with `install.sh --apply`. Its `settings.json` was `{}` before, so the saved previous theme is empty and uninstalling removes the setting (VS Code's default theme).
- The login screen (`install-greeter.sh`): `/etc/lightdm/slick-greeter.conf` didn't exist before, so a `.lumen-hud-none` marker records that. Updated from the app on 2026-12-02 (through pkexec), so the system copies of the theme and wallpaper match the repo.

`./uninstall.sh --dry-run` finds all of the above.

The control app (`app/`) was added on 2026-12-02 and is in the application menu
(`~/.local/share/applications/lumen-hud.desktop`, pointing at this folder). On the real PC, `app/lumen-hud status`
shows every part on except Flatpak, and nothing out of date.

Changes to this repo go through a branch and a pull request, not straight to main (the user asked for this on 2026-12-02).

Still to check (the user hadn't logged out yet when this was written):
1. The lock screen on the real desktop. The running screensaver had loaded the theme before the lock-screen CSS was added, so it only shows after a fresh login.
2. The login screen on the real desktop. It has so far only been seen in `slick-greeter --test-mode`.
3. That oh-my-posh renders like the mock-up preview. Replace the mock-up with a real screenshot if they differ.
4. Optional: the panel on all four screen edges (Cinnamon Spices asks for this).

Open questions if it's ever submitted to Cinnamon Spices (nothing has been asked yet):
- The themes repo is labelled GPL-2.0, but this theme is GPL-3.0-or-later because it's derived from Mint-Y.
- Whether `gtk-3.0`, `gtk-4.0` and `metacity-1` folders are allowed in a Spices theme.
- Spices themes may not include wallpapers.
- `index.theme` sets `CursorTheme=Bibata-Modern-Classic`, which isn't installed on a stock Mint.
- The extension ID should become `name@github-user`.
Only the desktop theme and the extension would fit on Spices. The login screen, terminal and prompt pieces stay in this repo.

Always ask before changing system-wide settings or editing shell startup files. Back up `~/.bashrc` before editing it.
