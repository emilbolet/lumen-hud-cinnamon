# Lumen HUD

A dark holographic-HUD look for the **Linux Mint Cinnamon** desktop: deep navy surfaces, cyan glowing edges, outlined controls and thin lines. It's built on Linux Mint's own Mint-Y sources, so everything Mint-Y styles is covered. The design is original and isn't based on any film or franchise.

![Lumen HUD desktop](desktop-theme/preview.png)

## What's included

| Part | Where | What it does |
|---|---|---|
| Desktop theme | [`desktop-theme/`](desktop-theme/README.md) | Cinnamon (panel, menu, calendar, Alt-Tab, OSDs, notifications), GTK 3 and GTK 4 apps, window borders, and libAdapta apps. Also styles the **lock screen**. |
| Wallpaper | `desktop-theme/wallpaper/` | Original HUD wallpaper (PNG plus SVG source). |
| Animated wallpaper | `desktop-theme/live-wallpaper/` | Cinnamon extension: rotating rings, a pulsing core and a radar sweep under your windows and desktop icons. About 7% of one CPU core at 20 fps. |
| System monitor | `desktop-theme/desklet/` | Cinnamon desklet: clock, CPU/memory/disk gauges, CPU and network graphs, battery and uptime, drawn in the HUD style. |
| Login screen | `desktop-theme/install-greeter.sh` | Themes LightDM's Slick Greeter (system-wide, needs sudo). |
| Terminal | [`terminal/`](terminal/README.md) | GNOME Terminal profile, Alacritty and kitty colour schemes, and an [oh-my-posh prompt](terminal/oh-my-posh/README.md). |
| VS Code | [`vscode/`](vscode/README.md) | Colour theme for VS Code (also VSCodium): workbench, syntax, diffs and the integrated terminal. |
| Control app | [`app/`](app/README.md) | A window (and command line) with a switch for each part above: on, off, or update. |
| Uninstaller | `uninstall.sh` | Removes all of the above and puts your previous look back. |

| Lock screen | Login screen |
|---|---|
| ![Lock screen](desktop-theme/preview-lockscreen.png) | ![Login screen](desktop-theme/preview-loginscreen.png) |

## Quick start

**From a package:** download `lumen-hud_<version>_all.deb` from the [latest release](https://github.com/emilbolet/lumen-hud-cinnamon/releases/latest) and install it:

```bash
sudo apt install ./lumen-hud_*_all.deb
```

Then open **Lumen HUD** from the application menu (or run `lumen-hud`) and switch on the parts you want. Before removing the package, run `lumen-hud off all` as yourself: the parts live in your home folder, which the package can't clean up. See [packaging/](packaging/README.md).

**From this repository:** clone or download it, then open the Lumen HUD window and switch on the parts you want:

```bash
app/lumen-hud
```

![Lumen HUD app](app/preview.png)

Or do it from a terminal, with `app/lumen-hud on desktop live` and so on (see the [app README](app/README.md)), or with the original scripts:

```bash
cd desktop-theme
./install.sh --apply           # theme + wallpaper, switched on
./install.sh --live            # optional: animated wallpaper
./install.sh --desklet         # optional: system monitor on the desktop
sudo ./install-greeter.sh      # optional: login screen
../terminal/gnome-terminal.sh --default   # optional: terminal profile
../vscode/install.sh --apply              # optional: VS Code colour theme
```

Suggested icon theme: **Mint-Y-Aqua**. Log out and back in once so everything, including the lock screen, picks up the theme. The [desktop-theme README](desktop-theme/README.md) covers each step, the Flatpak and transparent-panel options, and how to change the colours.

To remove everything, use **Remove everything…** in the app's menu, or:

```bash
./uninstall.sh --dry-run   # see what it would change
./uninstall.sh             # run it as yourself; it asks for sudo only for the login screen
```

## Requirements

- Linux Mint 22.x with Cinnamon 6.x. It has been tested on Cinnamon 6.6 (X11) and 6.0.
- Rebuilding the theme from source (`desktop-theme/src/build.py`) needs a checkout of [linuxmint/mint-themes](https://github.com/linuxmint/mint-themes), plus `inkscape`, `optipng` and `pysassc`. The built theme is already included, so you only need this to change the theme.

## Licence

GPL-3.0-or-later (see [LICENSE](LICENSE)). Lumen HUD is a derivative of **Mint-Y** by the Linux Mint team, which is GPL-3.0-or-later. Its copyright notice is kept in [`desktop-theme/COPYING.mint-themes`](desktop-theme/COPYING.mint-themes).
