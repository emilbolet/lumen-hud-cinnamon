# Lumen HUD app

A small window for switching each part of Lumen HUD on and off, with a matching command-line tool. It's written in Python with GTK 3, the same stack as Linux Mint's own settings tools, so it needs nothing beyond a stock Mint install. It also wears the Lumen HUD theme itself once that's switched on.

![The Lumen HUD window](preview.png)

## Starting it

```bash
app/lumen-hud
```

To put it in the application menu, open the menu (☰) in the window and choose **Add to the application menu**, or run `app/lumen-hud menu-entry`. The menu entry points at this folder, so keep the folder where it is, or add the entry again after moving it.

Installed from the `.deb` ([packaging/](../packaging/README.md)), it's `lumen-hud`, and the package adds the menu entry itself.

## The window

Every part has a switch. Next to the switch:

- **Status line:** green when on; amber when it's on but older than the copy in this folder, or only partly installed. Greyed out with a reason when it can't be used on this PC, for example when oh-my-posh or VS Code isn't installed.
- **Update:** shown when the installed copy is older than this folder (after a `git pull` or a theme rebuild). It installs the new files and keeps your settings.
- **⚙ Options:** for example the terminal's transparency, or the theme to go back to when switching the desktop theme off. **Apply these options** re-applies a part that's already on.

The menu (☰) also has **Preview only (dry run)**, which lists what would change without changing anything, and **Remove everything…**. The **Log** button at the bottom shows every step.

Switching the login screen on or off asks for your password (or fingerprint), because it changes system files. Switching the shell prompt asks first, because it edits `~/.bashrc` (after backing it up).

## Command line

```bash
app/lumen-hud status                     # what's on, off or out of date
app/lumen-hud on desktop live desklet    # switch on, or update
app/lumen-hud on terminal --transparency 0 --no-default
app/lumen-hud off all --dry-run          # show what removing everything would do
app/lumen-hud off prompt claude
app/lumen-hud --help                     # and: on --help, off --help
```

Run it as yourself, not with sudo. The old scripts (`desktop-theme/install.sh`, `install-greeter.sh`, `terminal/gnome-terminal.sh`, `vscode/install.sh`, `uninstall.sh` and so on) still work with the same options. They now just call this app.

## Parts

| Part | Switching on | Switching off |
|---|---|---|
| `desktop` | Saves your current theme and wallpaper to `~/.config/lumen-hud/previous.conf` (once), copies the theme to `~/.themes` and the wallpaper to Pictures, and selects them. `--no-apply` only copies. | Puts the saved settings back (Mint's defaults if none were saved, or `--theme NAME`), including the `org.gnome.desktop` copies, and deletes the files. |
| `live` | Copies the extension to `~/.local/share/cinnamon/extensions` and switches it on. When updating, it reloads it in Cinnamon. | Switches it off and deletes it and its settings. |
| `desklet` | Copies the desklet and places it in the empty space left of the HUD. When updating, it reloads it. | Takes every copy off the desktop and deletes it and its settings. |
| `greeter` | Through `pkexec`: copies the theme and wallpaper to `/usr/share`, backs up `/etc/lightdm/slick-greeter.conf` once, then sets the Lumen HUD keys in it. | Restores the conf from that backup and removes the system copies. |
| `flatpak` | `flatpak override --user` with `GTK_THEME=Lumen-HUD` and read access to the theme folders. | Removes just those entries (backup in `overrides/lumen-hud-backup`). |
| `terminal` | Adds or updates the "Lumen HUD" GNOME Terminal profile (`--transparency N`, `--no-default`). | Removes it and moves the default to another profile. It refuses if it's your only profile. |
| `prompt` | Copies `lumen-hud.omp.json` and points the oh-my-posh line in `~/.bashrc` at it (or adds one), after a backup. bash only. | Restores the earlier oh-my-posh line from the first backup, or comments the line out. |
| `claude` | Copies the theme to `~/.claude/themes` and sets `"theme": "custom:lumen-hud"` (first backup in `~/.claude/backups`). | Switches back to the earlier theme (or `--claude-theme T`, else `dark`). |
| `vscode` | Builds the `.vsix`, installs it into `--editor` (code, codium or code-insiders) and selects it, saving the previous theme. `--no-apply` only installs. | Puts the previous theme back and uninstalls the extension from every editor. |

Left alone on purpose: oh-my-posh itself, Nerd Fonts, the icon theme and the transparent-panels extension. Backups are never deleted. `off` lists them at the end.

## Code layout

```
lumen-hud                 launcher (adds this folder to the Python path)
lumen-hud.svg             icon
lumen_hud/cli.py          command line; with no command it opens the window
lumen_hud/gui.py          the GTK 3 window
lumen_hud/core.py         paths, the action context (dry run + log), gsettings and file helpers
lumen_hud/parts/*.py      one module per part: available(), status(), enable(), disable(), options()
lumen_hud/greeter_root.py the root-side login-screen work; standalone, run with python3 -I
lumen_hud/launcher.py     the application-menu entry
```

Every change goes through `Ctx` in `core.py`, so a new part gets dry-run support and logging for free. Add the new part to `all_parts()` in `parts/__init__.py`.
