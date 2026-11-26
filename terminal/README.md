# Lumen HUD terminal colours

Matching colour schemes for the Lumen HUD desktop theme: navy background, pale cyan text, a cyan cursor, and a 16-colour palette tuned so `git`, `ls`, compilers and CLI tools stay readable.

## GNOME Terminal (Linux Mint's default terminal)

```bash
./gnome-terminal.sh --default
```

This adds a **Lumen HUD** profile and makes it the default. Leave off `--default` to only add it, then pick it under **Terminal → Preferences**. Already-open windows keep their old profile, so open a new window.

**Transparency.** The background is 22% see-through by default. To change it, re-run with `--transparency N`, where N runs from 0 (solid) to 100 (invisible). For example, `./gnome-terminal.sh --transparency 35`. Re-running updates the existing profile instead of adding a second one. Around 15–35 works best: above that, text gets hard to read over a busy wallpaper. You can also adjust it with the slider under **Preferences → Lumen HUD → Colors → Use transparent background**.

Transparency needs the Lumen HUD desktop theme from this repository to be installed. The original Mint-Y theme forces GNOME Terminal to be fully opaque, and Lumen HUD removes that setting.

## Alacritty

Copy `alacritty-lumen-hud.toml` to `~/.config/alacritty/lumen-hud.toml` and add this to `~/.config/alacritty/alacritty.toml`:

```toml
[general]
import = ["~/.config/alacritty/lumen-hud.toml"]
```

## Kitty

Copy `kitty-lumen-hud.conf` to `~/.config/kitty/lumen-hud.conf` and add `include lumen-hud.conf` to `~/.config/kitty/kitty.conf`.

## oh-my-posh prompt

A matching two-line HUD prompt is in the `oh-my-posh/` folder. See the README there.

## Claude Code

Two options:

1. **Quick:** in Claude Code, run `/theme` and choose the dark theme that uses ANSI colours only. Claude Code then draws with this terminal palette, so it matches automatically.
2. **Custom:** paste the prompt in `claude-code-prompt.md` into Claude Code, and it will build a dedicated Lumen HUD theme for itself.

## Uninstall

`uninstall.sh` in the main project folder, one level up from this one, removes the terminal parts of Lumen HUD. Try it with `--dry-run` first. That lists every change without making any:

```bash
cd ..                                                   # the main project folder
./uninstall.sh --dry-run --only terminal,prompt,claude  # show what would change
./uninstall.sh --only terminal,prompt,claude            # do it (asks once to confirm)
```

- **GNOME Terminal (`terminal`):** the "Lumen HUD" profile is deleted, and your other profile becomes the default. If Lumen HUD is your only profile, it is kept, because GNOME Terminal needs one. In that case, add another profile under **Terminal → Preferences** and run the command again.
- **oh-my-posh (`prompt`):** `~/.bashrc` is backed up first. Then its oh-my-posh line goes back to the theme you used before, or is commented out if there wasn't one. `lumen-hud.omp.json` is deleted. oh-my-posh itself and your Nerd Fonts stay installed. Open a new terminal to see the change. For zsh or fish, see "Uninstall" in `oh-my-posh/README.md`.
- **Claude Code (`claude`):** the theme in `~/.claude/settings.json` is set back to `dark` (the file is backed up first), and the Lumen HUD theme files are deleted. Use `--claude-theme NAME` to pick a different theme. If you used the quick ANSI-colour option instead, switch back with `/theme`.
- **Alacritty and Kitty** aren't handled by the script. Delete the `import` line from `alacritty.toml` or the `include` line from `kitty.conf`, then delete the copied `lumen-hud` file.

Leave off `--only` to remove the desktop theme, the animated wallpaper and the Flatpak theme override as well. See "Uninstall" in `../desktop-theme/README.md` for the full list.

## Palette

| Slot | Normal | Bright |
|---|---|---|
| Black | `#0f2130` | `#2b5568` |
| Red | `#ff4d5e` | `#ff7a86` |
| Green | `#3ddc97` | `#6ff0b6` |
| Yellow | `#ffb020` | `#ffc95c` |
| Blue | `#2e8bff` | `#6fb0ff` |
| Magenta | `#b98aff` | `#d2b3ff` |
| Cyan | `#00c8f0` | `#4fe3ff` |
| White | `#b8d8e4` | `#e6f9ff` |

Background `#060d14` · Text `#d4f1fb` · Cursor `#00c8f0` · Selection `#0b6a87` with white text
