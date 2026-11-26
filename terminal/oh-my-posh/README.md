# Lumen HUD for oh-my-posh

A two-line HUD prompt that matches the Lumen HUD desktop and terminal colours.

```
╭─[ demo]─[ ~/projects/lumen-hud]─[  main ↑1  ~1]──────[ 3.4s]─[ 2]─[19:52:41]─╮
╰─❯
```

**Top line, left:** Mint logo and user name, then the current folder (up to three levels deep), then git status. The git part turns violet when you're ahead of or behind the remote, and amber when you have uncommitted changes. The Python and Node versions appear only inside those projects.

**Top line, right:** how long the last command took (shown only if it took more than 2 seconds), a ✔ or the error code, and the clock.

**Second line:** the input arrow, which turns red after a failed command. A faint line fills the gap between the left and right sides.

## Install

1. **Install oh-my-posh** (the official script installs to `~/bin` or `~/.local/bin`):
   ```bash
   curl -s https://ohmyposh.dev/install.sh | bash -s
   ```
2. **Install a Nerd Font**, which is needed for the icons, then select it in your terminal profile. For example, in GNOME Terminal: Preferences → Lumen HUD → Text → Custom font. *JetBrainsMono Nerd Font Mono* matches the preview.
   ```bash
   oh-my-posh font install JetBrainsMono
   ```
3. **Copy the theme:**
   ```bash
   mkdir -p ~/.config/oh-my-posh
   cp lumen-hud.omp.json ~/.config/oh-my-posh/
   ```
4. **Switch it on** by adding one line to your shell's startup file, then opening a new terminal:

   | Shell | File | Line |
   |---|---|---|
   | bash | `~/.bashrc` | `eval "$(oh-my-posh init bash --config ~/.config/oh-my-posh/lumen-hud.omp.json)"` |
   | zsh | `~/.zshrc` | `eval "$(oh-my-posh init zsh --config ~/.config/oh-my-posh/lumen-hud.omp.json)"` |
   | fish | `~/.config/fish/config.fish` | `oh-my-posh init fish --config ~/.config/oh-my-posh/lumen-hud.omp.json \| source` |

## Uninstall

**bash:** the project's `uninstall.sh` does it for you. Run it from the main project folder, two levels up from this one:

```bash
./uninstall.sh --dry-run --only prompt   # show what would change
./uninstall.sh --only prompt             # do it
```

It backs up `~/.bashrc` first. Then it points the oh-my-posh line back at the theme you used before, which it finds in the backup made when Lumen HUD was installed. If there was no earlier theme, it comments the line out. It also deletes `lumen-hud.omp.json`.

**zsh or fish:** the script only edits `~/.bashrc`, so do these by hand:

1. Back up the startup file, for example `cp ~/.zshrc ~/.zshrc.bak`.
2. Open `~/.zshrc` (zsh) or `~/.config/fish/config.fish` (fish). Find the line that mentions `lumen-hud.omp.json`. Delete it, or change it to point at another theme. For example, `oh-my-posh init zsh --config ~/.config/oh-my-posh/<other-theme>.omp.json` uses your own theme file, and `oh-my-posh init zsh` with no `--config` uses oh-my-posh's default.
3. Delete the theme file: `rm ~/.config/oh-my-posh/lumen-hud.omp.json`.
4. Open a new terminal.

oh-my-posh itself and the Nerd Font stay installed. To remove them as well, delete the `oh-my-posh` program from `~/.local/bin` (or `~/bin`) and its font folder from `~/.local/share/fonts`. Then switch the terminal profile back to a normal font, or the icons will show as boxes.

## Compact history (transient prompt)

After each command runs, the big two-line prompt collapses to `folder ❯ command`, so your scroll-back stays clean, as in the preview. This works in **zsh** and **fish**. In **bash** (Mint's default shell) it only works with the [ble.sh](https://github.com/akinomyoga/ble.sh) add-on. Without it, bash simply keeps the full prompt on every line.

## Tweaks

- **Colours:** the `palette` at the top of the file holds the role colours (`accent`, `warn`, `error`, and so on). The thin frame lines are `#2b5568` inside the templates.
- **12-hour clock:** set `"time_format": "3:04 PM"`.
- **Always show the command time:** lower `"threshold"` (in milliseconds) on the `executiontime` segment.
- **Hide the user name:** delete the `session` segment. The Mint logo stays.

The theme validates against oh-my-posh's official schema (config version 4).
