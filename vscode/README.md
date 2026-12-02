# Lumen HUD for VS Code

A dark holographic-HUD colour theme for Visual Studio Code: deep navy surfaces, cyan glowing accents and thin lines. It matches the [Lumen HUD](https://github.com/emilbolet/lumen-hud-cinnamon) desktop theme for Linux Mint Cinnamon and its terminal colours.

![Lumen HUD in VS Code](images/preview.png)

## Install

```bash
./install.sh            # install the theme
./install.sh --apply    # install it and switch to it
```

`install.sh` packs this folder into a `.vsix` (no Node or npm needed) and installs it with `code --install-extension`. It works the same with VSCodium or Code - Insiders. It picks whichever is installed, or you can choose with `--code codium`.

Without `--apply`, switch to it yourself: press **Ctrl+K Ctrl+T** and choose **Lumen HUD**.

To build the `.vsix` only, for example to install it on another machine, run `python3 make_vsix.py`.

## Remove

```bash
../uninstall.sh --only vscode
```

This puts back the colour theme you used before `--apply` (VS Code's default if you had none) and uninstalls the extension. Or switch theme with Ctrl+K Ctrl+T and remove **Lumen HUD** from the Extensions view.

## What it covers

- **Workbench:** title bar, activity bar, side bar, tabs (the active tab gets a cyan top edge), status bar, panels, menus, the command palette, notifications, settings, hovers and suggestion lists. Pop-ups get a faint cyan glow instead of a black shadow. Buttons are outlined in cyan, like the desktop theme's.
- **Editor:** cyan cursor, cyan-tinted selection and word highlights, amber search matches, six-colour bracket pairs, and diff and merge colours matching the Claude Code theme.
- **Integrated terminal:** the same 16 ANSI colours as the GNOME Terminal, Alacritty and kitty schemes in `../terminal/`.
- **Syntax:** TextMate scopes plus semantic highlighting for the common languages, with extra rules for HTML/CSS, JSON/YAML/TOML, shell scripts, Markdown and diffs.

| Role | Colour |
|---|---|
| Keywords, tags | `#00c8f0` |
| Functions, headings, links | `#4fe3ff` |
| Properties, object keys | `#8fd6ec` |
| Types, classes, attributes | `#d2b3ff` |
| Strings | `#6ff0b6` |
| Numbers, constants, decorators | `#ffc95c` |
| Namespaces, modules | `#6fb0ff` |
| Regex, escapes, macros | `#ff7a86` |
| Operators, punctuation | `#7fa9b8` |
| Comments (italic) | `#6a90a0` |

Every text colour has a contrast ratio of at least 4.5:1 against the editor background (`#0a141d`). Comments are 5.4:1.

## Changing colours

Edit `themes/lumen-hud-color-theme.json` and run `./install.sh` again. To try a change first, put it in your user settings under `workbench.colorCustomizations` or `editor.tokenColorCustomizations` inside a `"[Lumen HUD]"` block. That changes it for this theme only.

## Licence

GPL-3.0-or-later, like the rest of the repository.
