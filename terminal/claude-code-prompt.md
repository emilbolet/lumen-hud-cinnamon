Make me a custom Claude Code theme called "Lumen HUD" that matches my Linux Mint desktop theme: a dark holographic HUD look with deep navy surfaces, cyan glowing accents and thin lines.

First check how custom themes work in the Claude Code version I'm running (file format, where the file goes, which colour slots exist), then build it on top of the built-in dark theme so any slot I don't mention keeps a sensible value.

Palette, by role:
- Terminal background (for reference, it's set by my terminal profile): #060d14
- Main text: #d4f1fb
- Secondary / dimmed text: #7fa9b8
- Subtle borders and dividers: #2b5568 (very faint: #163246)
- Primary accent, replacing the default orange everywhere (spinner, prompt border, the assistant name, highlights): #00c8f0
- Bright accent for emphasis, links and file paths: #4fe3ff
- Text selection / highlighted rows: background #0b6a87 with white text
- Success and "auto-accept" mode: #3ddc97
- Warning: #ffb020
- Error and destructive actions: #ff4d5e
- Plan mode: #b98aff
- Diffs: added lines #6ff0b6 on #0d2e26, removed lines #ff7a86 on #33121a; word-level changes stronger: added #145a45, removed #6b1f2b

Keep every text colour readable on #060d14 (aim for at least 4.5:1 contrast) and adjust a shade slightly if one isn't. When it's done, switch me to it, show me a sample with a diff, a permission prompt and a warning so I can judge it, and tell me how to switch back. If this version of Claude Code can't do custom colours, say so and set me up with the ANSI-only dark theme instead (my terminal already has a matching Lumen HUD colour profile).
