# Lumen HUD: project notes for Claude

This folder holds **Lumen HUD**, a custom look for the user's Linux Mint (Cinnamon) PC: a dark holographic-HUD style with deep navy surfaces, cyan glowing edges and thin lines. It was inspired by sci-fi interfaces but is entirely original. Don't use any film or comic names, logos or branding in it.

Everything here was built and preview-tested in a cloud sandbox (Ubuntu 24.04, Cinnamon 6.0, virtual display). **None of it has been installed on the user's real PC yet.** That is the next job.

## What's in this folder

```
uninstall.sh            removes everything (theme incl. lock screen, live wallpaper, login screen via sudo,
                        Flatpak override, terminal profile, oh-my-posh line, Claude Code theme, ~/.config/lumen-hud);
                        --dry-run, --only PARTS, --theme NAME, --yes. Refuses to run as root (it asks for sudo itself,
                        only for the greeter part). Restores the settings install.sh saved to ~/.config/lumen-hud/
                        previous.conf (saved once, only while Lumen HUD isn't active). The user's PC has no such file:
                        it was installed before this existed, so it falls back to Mint defaults. Keeps backups and
                        lists them at the end. Tested for real in a sandbox (fake HOME + dconf copy on a private bus,
                        fake sudo doing unshare -rm with scratch /etc/lightdm, /usr/share/themes, /usr/share/backgrounds).
desktop-theme/
  Lumen-HUD/            the built theme (copy to ~/.themes/)
  install-greeter.sh    login screen (Slick Greeter), system-wide, run with sudo; --dry-run, --uninstall, --icons
  install.sh            copies the theme and wallpaper; --apply also switches them on via gsettings;
                        --live installs + enables the animated-wallpaper extension
  uninstall-live.sh     removes that extension and its settings (tested)
  live-wallpaper/lumen-hud-live@lumen/   Cinnamon extension: animated wallpaper (installed + enabled on the real PC)
  src/make_live_layers.py  cuts the wallpaper SVG into the extension's layers/*.svg
  wallpaper/            original HUD wallpaper (PNG + SVG source)
  src/build.py          rebuilds the theme from Linux Mint's Mint-Y sources (palette at the top)
  src/overrides/*.scss  the HUD styling layered on top of Mint-Y (gtk3, gtk4, cinnamon)
  src/overrides/screensaver_hud.css  lock-screen styling (plain CSS, appended to the GTK3 CSS by build.py)
  src/overrides/greeter_hud.css      login-screen styling (plain CSS, appended likewise)
  src/thumbnails/       theme-picker thumbnails
  README.md             user-facing install and customisation guide
terminal/
  gnome-terminal.sh     adds/updates a "Lumen HUD" GNOME Terminal profile (--default, --transparency N)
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

- **Terminal transparency:** Mint-Y sets `-TerminalScreen-background-darkness: 1.0` on `vte-terminal`, which forces GNOME Terminal fully opaque no matter what the profile says. `build.py` strips it from the compiled GTK3 CSS. Keep that step if you change the build.
- **Transparent panels extension** (`transparent-panels@germanfr`): when its "Use current theme styles" switch is on, it adds the classes `.panel-transparent`, `.panel-transparent-with-shadow` or `.panel-semi-transparent` to the panel, but only while no window is maximized. HUD versions of all three are at the bottom of `src/overrides/cinnamon_hud.scss`. Tested working on Cinnamon 6.0.
- **Window title bars** (Muffin/Metacity) take their colours from the GTK theme's `@define-color wm_*` values, so `metacity-1/` is just a copy of Mint-Y's.
- The theme is **dark-only**. `defaults-light.css` for libadwaita/libAdapta is a copy of the dark one.
- GNOME's own libadwaita apps (for example from Flathub) ignore GTK themes. Mint's own apps use libAdapta and follow the theme.
- **oh-my-posh:** the config is version 4 and validates against the official schema, but it was **never actually run**. Downloading oh-my-posh was blocked in the sandbox, so its preview image is a hand-drawn mock-up. Run it for real here and fix anything that renders differently. It needs a Nerd Font (the mock-up used JetBrainsMono Nerd Font Mono). The collapsing "transient" prompt only works in zsh, fish, or bash with ble.sh.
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

## Next steps (in order)

1. **Install the desktop theme:** run `desktop-theme/install.sh --apply` (copies to `~/.themes/Lumen-HUD`, wallpaper to `~/Pictures`, sets the Cinnamon/GTK/window-border themes). Suggest the icon theme Mint-Y-Aqua.
2. **Terminal:** run `terminal/gnome-terminal.sh --default` (22% transparency by default).
3. **Transparent panels:** if the user wants it, install the extension from System Settings → Extensions, then turn on "Use current theme styles".
4. **oh-my-posh:** install it (`curl -s https://ohmyposh.dev/install.sh | bash -s`), install a Nerd Font (`oh-my-posh font install JetBrainsMono`), set that font in the Lumen HUD terminal profile, copy the theme to `~/.config/oh-my-posh/`, and add the init line to `~/.bashrc`. Then check that it renders like `terminal/oh-my-posh/preview-oh-my-posh.png`.
5. **Claude Code theme:** follow `terminal/claude-code-prompt.md`.
6. Check everything on the real desktop. The user's Mint (likely 22.3, Cinnamon 6.6) is newer than the test environment. If a Cinnamon element looks off, check the selectors in `cinnamon_hud.scss` against the current Mint-Y source.

Always ask before changing system-wide settings or editing shell startup files. Back up `~/.bashrc` before adding the oh-my-posh line.
