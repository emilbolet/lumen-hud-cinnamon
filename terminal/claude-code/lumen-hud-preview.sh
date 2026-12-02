#!/usr/bin/env bash
# Approximate truecolor preview of the Lumen HUD Claude Code theme.
f(){ printf '\e[38;2;%d;%d;%dm' 0x${1:0:2} 0x${1:2:2} 0x${1:4:2}; }
b(){ printf '\e[48;2;%d;%d;%dm' 0x${1:0:2} 0x${1:2:2} 0x${1:4:2}; }
R=$'\e[0m'; BG=$(b 060d14); E=$'\e[K'
l(){ printf '%s%s%s%s\n' "$BG" "$1" "$E" "$R"; }
l ""
l "$(f 00c8f0)✻ Claude$(f 7fa9b8) · Lumen HUD sample"
l "$(f d4f1fb)  Updating $(f 4fe3ff)src/hud/render.ts"
l "$(f 7fa9b8)  12   const glow = theme.accent"
l "$(b 33121a)$(f ff7a86)  13 - const line = $(b 6b1f2b)1.5$(b 33121a)px solid grey$E"
l "$(b 0d2e26)$(f 6ff0b6)  13 + const line = $(b 145a45)0.5$(b 0d2e26)px solid cyan$E"
l "$(f 7fa9b8)  14   return { glow, line }"
l ""
l "$(f 00c8f0)╭──────────────────────────────────────────────╮"
l "$(f 00c8f0)│ $(f d4f1fb)Bash command$(f 00c8f0)                                 │"
l "$(f 00c8f0)│ $(f 7fa9b8)  rm -rf build/$(f 00c8f0)                               │"
l "$(f 00c8f0)│ $(f d4f1fb)Do you want to proceed?$(f 00c8f0)                      │"
l "$(f 00c8f0)│ $(b 0b6a87)$(f ffffff) ❯ 1. Yes                                   $BG$(f 00c8f0) │"
l "$(f 00c8f0)│ $(f d4f1fb)   2. Yes, and don't ask again$(f 00c8f0)               │"
l "$(f 00c8f0)│ $(f ff4d5e)   3. No, and tell Claude what to do (esc)$(f 00c8f0)    │"
l "$(f 00c8f0)╰──────────────────────────────────────────────╯"
l ""
l "$(f ffb020)⚠ Warning: context is 85% full"
l "$(f ff4d5e)✗ Error: build failed$(f 7fa9b8) · $(f 3ddc97)✓ 12 tests passed"
l "$(f 2b5568)────────────────────────────────────────────────"
l "$(f 3ddc97)⏵⏵ auto-accept edits on $(f 7fa9b8)·$(f b98aff) ⏸ plan mode on"
l "$(f 00c8f0)╭──────────────────────────────────────────────╮"
l "$(f 00c8f0)│ $(f d4f1fb)> _$(f 00c8f0)                                          │"
l "$(f 00c8f0)╰──────────────────────────────────────────────╯"
l ""
