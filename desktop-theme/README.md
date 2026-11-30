# Lumen HUD

A dark holographic-HUD theme for the Linux Mint Cinnamon desktop: deep navy surfaces, cyan glowing edges, outlined controls and thin title bars. It is built on top of Linux Mint's own Mint-Y-Dark sources, so every widget Mint-Y styles is covered.

**Covers:** the Cinnamon desktop (panel, menu, calendar, Alt-Tab, OSDs, notifications), GTK 3 and GTK 4 apps, window borders (Muffin/Metacity) and libAdapta/libadwaita apps where Mint lets them be themed.

## Install

From the `desktop-theme` folder of this repository:

```bash
./install.sh            # copies the theme to ~/.themes and the wallpaper to ~/Pictures
./install.sh --apply    # the same, and switches the themes and wallpaper on for you
```

Without `--apply`, open **System Settings → Themes**. Click **Advanced settings** and set each of these to **Lumen-HUD**:

| Setting | Value |
|---|---|
| Window borders | Lumen-HUD |
| Applications (Controls) | Lumen-HUD |
| Desktop | Lumen-HUD |
| Icons (suggested) | Mint-Y-Aqua or Mint-Y-Cyan |

For the wallpaper, open **System Settings → Backgrounds** and pick `~/Pictures/lumen-hud-wallpaper.png`.

If something looks half-applied, restart Cinnamon (`Ctrl+Alt+Esc`) or log out and back in.

### Flatpak apps

Flatpak apps can't see `~/.themes` by default. To let them:

```bash
flatpak override --user --filesystem=xdg-data/themes:ro --filesystem=~/.themes:ro
flatpak override --user --env=GTK_THEME=Lumen-HUD
```

To undo this, run `../uninstall.sh --only flatpak`, or see [Uninstall](#uninstall).

GNOME's own libadwaita apps (for example most "GNOME Circle" apps from Flathub) ignore GTK themes entirely and will keep their stock look. Mint's own apps use libAdapta and do follow the theme.

## Animated wallpaper

Cinnamon can't play animated wallpapers by itself, so Lumen HUD comes with a small Cinnamon extension, **Lumen HUD Live Wallpaper** (`live-wallpaper/lumen-hud-live@lumen`). It draws the HUD wallpaper with moving parts: the rings turn at different speeds and in different directions, the core glow pulses, a faint radar sweep goes round, and a dot orbits the outer ring. It sits under your desktop icons and windows, like a normal wallpaper.

```bash
./install.sh --live      # copies the extension to ~/.local/share/cinnamon/extensions and switches it on
```

Or copy the `lumen-hud-live@lumen` folder there yourself and switch it on in **System Settings → Extensions**. Its settings (the gear icon) let you change:

- **Animation speed**
- **Maximum frame rate**: 20 fps by default. Each frame makes Cinnamon redraw the screen. On a laptop with Intel Iris Xe graphics at 1080p, 20 fps costs about 7% of one CPU core. Use 10 fps to halve that.
- **Pause while a maximized or fullscreen window covers the screen** (on by default): the animation stops when you can't see it.
- **Radar sweep**: switch it off for a calmer background.

### Undoing it

The extension never changes your wallpaper setting, so removing it brings the still wallpaper straight back. Choose one:

- **Just pause it:** switch it off in **System Settings → Extensions**. It stays installed, so you can switch it back on later.
- **Remove it completely:** run `./uninstall-live.sh`. This switches it off and deletes the extension and its saved settings. Your other extensions are left alone. Run `./install.sh --live` to get it back. To remove the whole theme, not just the animated wallpaper, see [Uninstall](#uninstall).
- **Emergency (desktop won't start properly):** press **Ctrl+Alt+F2**, log in, and run `rm -rf ~/.local/share/cinnamon/extensions/lumen-hud-live@lumen`. Cinnamon skips extensions whose folder is missing. Press **Ctrl+Alt+F7** (or F1) to go back, then log out and in again. The animation is built from SVG layers cut from `wallpaper/lumen-hud-wallpaper.svg`. If you change the wallpaper SVG, run `python3 src/make_live_layers.py` to recreate them.

## System monitor desklet

![Lumen HUD Monitor on the wallpaper](desklet/preview.png)

**Lumen HUD Monitor** (`desklet/lumen-hud-monitor@lumen`) is a desklet: a small panel that sits on the desktop, under your windows. It shows:

- the time and date (12- or 24-hour, following your clock setting)
- ring gauges for CPU, memory and disk use, with the CPU temperature, memory in GB and free disk space under them
- graphs of the last 60 updates of CPU load and network speed (download in cyan, upload in violet)
- the battery level with a charging mark, or the system load on a PC without a battery, and the uptime

The gauges turn amber at 75% and red at 90%.

```bash
./install.sh --desklet   # copies it to ~/.local/share/cinnamon/desklets and puts it in the empty space at the left of the wallpaper
```

Or copy the `lumen-hud-monitor@lumen` folder there yourself and add it in **System Settings → Desklets**. Drag it to move it. Right-click it and choose **Configure** to change the size, background opacity, accent colour and font, switch sections off, set how often it updates (every 2 seconds by default) and which disk it shows. You can add more than one, for example one per screen.

It is drawn once per update and costs nothing in between. The network graph counts only real network cards, so Docker bridges, VPNs and the loopback device don't inflate it.

To remove it, right-click it and choose **Remove from desktop**, or run `./uninstall-desklet.sh` to remove every copy along with the desklet itself and its settings.

## Transparent panels extension

Lumen HUD has its own styles for the **Transparent panels** extension (`transparent-panels@germanfr`). That extension makes the panel see-through whenever no window is maximized, and turns it back to the solid HUD panel when one is.

1. Open **System Settings → Extensions → Download**, search for **Transparent panels**, install it, and switch it on.
2. Open its settings (the gear icon) and turn on **Use current theme styles**. Without this switch, the extension uses its own plain grey-and-black styles instead of the HUD ones.
3. Pick a **Type of transparency**:
   - **Fully transparent**: no panel background, just a faint cyan line where the panel edge is.
   - **Transparent with shadow**: a navy fade toward the screen edge, with the lit line. This is the best choice if your wallpaper is bright.
   - **Semi-transparent**: tinted navy glass that keeps the full glow.

In every mode, the panel's clock and other text get a soft cyan glow so they stay readable over the wallpaper. `preview-transparent-panels.png` shows all three modes.

Leave **Remove theme transparency** switched off. Lumen HUD's panel is already slightly see-through, which is intentional.

## Lock screen

The lock screen (cinnamon-screensaver) is styled by the GTK theme itself, so it comes with `Lumen-HUD` and needs no extra install step. You get a glowing cyan clock, a dark password field with a lit edge on focus, round outlined unlock and switch-user buttons, red and amber glows for wrong-password and Caps Lock messages, and HUD-framed info and media panels in the top corners. `preview-lockscreen.png` shows it.

- **Background:** the lock screen always shows your desktop wallpaper under a 70% black shade, which the screensaver draws itself. The animated wallpaper doesn't run there; you see the still image set in **System Settings → Backgrounds**.
- **Clock and date fonts** are not part of the theme. Set them under **System Settings → Screensaver → Customize** (or the `font-time`, `font-date` and `font-message` keys in `org.cinnamon.desktop.screensaver`).
- **Seeing a change:** the screensaver reads the theme when it starts. After reinstalling the theme, run `cinnamon-screensaver-command --exit` (it restarts on its own the next time you lock), or log out and back in.

## Login screen

The login screen (LightDM's Slick Greeter) runs before anyone logs in, as its own system user, so it can't read your home folder. Installing it is a separate, system-wide step that needs your password:

```
sudo ./install-greeter.sh
```

This copies the theme to `/usr/share/themes/Lumen-HUD` and the wallpaper to `/usr/share/backgrounds/lumen-hud/`. It then sets the theme, Mint-Y-Aqua icons, the HUD wallpaper and a navy fallback colour in `/etc/lightdm/slick-greeter.conf`, and switches off the dot grid and per-user backgrounds. Any other settings in that file are kept, and the file is backed up once first. Add `--dry-run` to see what it would do, or `--icons NAME` for a different icon theme. You'll see the result the next time the login screen appears (log out, or restart). `preview-loginscreen.png` shows it.

You get a cyan line with a soft glow under the top bar, a dark password field with a lit edge, a cyan-tinted highlight with a targeting bar for selected items, and HUD-framed drop-down menus. Slick Greeter draws some parts itself in fixed colours, so they stay as they are: the grey see-through fill of the top bar and the login box, the login box's thin grey border, and the white user name.

- **Undo it:** `sudo ./install-greeter.sh --uninstall` restores the file it backed up (or deletes the one it created) and removes the system-wide theme and wallpaper copies.
- **After rebuilding the theme**, run `sudo ./install-greeter.sh` again to update the system copy.
- Mint's **Login Window** settings app edits the same file, so you can still adjust things there, for example the clock format or showing the hostname.

## Optional finishing touches

- **Font.** A squared technical sans fits the HUD style well. Install a font such as *Rajdhani*, *Exo 2* or *Orbitron* (all free on Google Fonts). Set it under **System Settings → Fonts** for the *Desktop* and *Window title* fonts only, and keep a regular font for documents.
- **Panel.** Under **Panel settings**, set panel height 36–40 px. The lit edge is drawn on whichever side the panel sits.
- **Effects.** Under **System Settings → Effects**, use the *Fade* style for menus and dialogs, which fits the look better than sliding.

## Changing the colours

Everything is generated from the `src/` folder, so you can retune the palette and rebuild:

1. Get Mint's theme sources: `git clone --depth 1 https://github.com/linuxmint/mint-themes.git`
2. Install the build tools: `sudo apt install inkscape optipng python3-libsass` (or `pip install libsass`)
3. Edit the colours at the top of `src/build.py` (`ACCENT`, `SELECT_BG`, `GTK_DARK`, `CIN_DARK`). The glow and outline details are in `src/overrides/*.scss`.
4. Build and reinstall:
   ```bash
   python3 src/build.py /path/to/mint-themes ./build
   rm -rf ~/.themes/Lumen-HUD && cp -r build/Lumen-HUD ~/.themes/
   ```

To try other accents, an amber variant (`ACCENT = "#ffb020"`) or a red/gold variant works with the same palette structure.

To debug live: run `GTK_DEBUG=interactive nemo` to inspect GTK widgets, and use **Alt+F2 → `lg`** (Looking Glass) to reload or inspect the Cinnamon part.

## Uninstall

`uninstall.sh` in the main project folder (one level up from this one) removes everything Lumen HUD installed: the desktop theme (including the lock screen), the animated wallpaper, the monitor desklet, the login screen, the Flatpak theme override, the terminal profile, the oh-my-posh prompt and the Claude Code theme. Run it as yourself, not with `sudo`. It asks for your password (or fingerprint) only when it gets to the login screen. Try it with `--dry-run` first. That lists every change without making any:

```bash
cd ..                      # the main project folder
./uninstall.sh --dry-run   # show what would change
./uninstall.sh             # do it (asks once to confirm)
```

What it does:

| Part | What happens |
|---|---|
| `desktop` | The GTK, window-border and Cinnamon themes and the wallpaper go back to what you had before (see below). The GNOME copies of the theme settings, which some non-Cinnamon apps read, follow. Only settings still set to Lumen HUD are changed. `~/.themes/Lumen-HUD` (which also holds the lock-screen styling), `~/Pictures/lumen-hud-wallpaper.png` and `~/.config/lumen-hud/` are deleted. |
| `live` | The animated-wallpaper extension is switched off and removed, the same as `./uninstall-live.sh`. |
| `desklet` | The monitor desklet is taken off the desktop (every copy) and removed with its settings, the same as `./uninstall-desklet.sh`. |
| `greeter` | The login screen goes back to how it was: `sudo ./install-greeter.sh --uninstall` restores `/etc/lightdm/slick-greeter.conf` and removes the system-wide theme and wallpaper copies. If you cancel the password prompt, the rest still runs, and it tells you the command to finish later. |
| `flatpak` | The `GTK_THEME=Lumen-HUD` Flatpak override from [Flatpak apps](#flatpak-apps) is removed, along with the `~/.themes` access added for it. Other overrides are kept. The override file is backed up first, to `~/.local/share/flatpak/overrides/lumen-hud-backup/`. |
| `terminal` | The "Lumen HUD" GNOME Terminal profile is deleted, and your other profile becomes the default. If Lumen HUD is your only profile, it is kept, because GNOME Terminal needs one. |
| `prompt` | `~/.bashrc` is backed up first. Then its oh-my-posh line goes back to the theme you used before, or is commented out if there wasn't one. `lumen-hud.omp.json` is deleted. |
| `claude` | Claude Code's theme in `~/.claude/settings.json` is set back to the theme saved in `~/.claude/backups/settings.json.before-lumen-hud`, or `dark` if there's no saved one (the file is backed up first), and the Lumen HUD theme files are deleted. |

**Getting your old look back.** The first time `install.sh` runs, it saves your current theme, window borders, desktop theme and wallpaper to `~/.config/lumen-hud/previous.conf`. The uninstall puts exactly those back, then deletes the file. If there is no saved file, for example because Lumen HUD was installed before this was added, it uses Mint's defaults instead.

Options:

- `--only desktop,terminal` runs just the parts you name.
- `--theme Mint-Y-Dark-Aqua` switches to that theme instead of the saved one or Mint's default.
- `--claude-theme light` picks a different Claude Code theme than the saved one.
- `--yes` skips the confirmation question.

It leaves oh-my-posh itself, your Nerd Fonts, the icon theme and the transparent-panels extension in place. Remove those yourself if you don't want them. Backups it or the installers made (`~/.bashrc.bak-lumen-*`, Claude Code settings backups, the Flatpak override backup) are kept and listed at the end, so you can delete them once you're happy. Afterwards, log out and back in: the lock screen, the panel and open apps keep the old theme until then. To bring everything back, run `./install.sh --apply` again.

## Notes

- Transparent terminals work: Mint-Y normally forces GNOME Terminal to be fully opaque, and this theme removes that setting.
- This theme is dark-only. Apps that ask for a light style still get the HUD look.
- It was built from the current Mint-Y sources and preview-tested on Cinnamon 6.0 in a virtual display. Check it on your own Mint install (22.3, or 27 when it ships). If a Cinnamon element looks off after an upgrade, rebuilding from fresh Mint sources usually fixes it.
- Based on Mint-Y by the Linux Mint team (GPL-3.0). Lumen HUD is a derivative and keeps the same license.
