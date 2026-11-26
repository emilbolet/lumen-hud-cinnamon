#!/usr/bin/env python3
"""Split the static wallpaper SVG into layers for the live-wallpaper extension.

Usage: python3 src/make_live_layers.py
Reads  wallpaper/lumen-hud-wallpaper.svg
Writes live-wallpaper/lumen-hud-live@lumen/layers/*.svg

Each element of the wallpaper is on its own line, so layers are picked by line
content. Ring layers keep the wallpaper's coordinates and only change the
viewBox to a square around the HUD centre (1720, 640), which the extension
then rotates around its middle.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "wallpaper", "lumen-hud-wallpaper.svg")
OUT = os.path.join(ROOT, "live-wallpaper", "lumen-hud-live@lumen", "layers")

CX, CY = 1720, 640

lines = open(SRC).read().splitlines()
defs = "\n".join(lines[lines.index("<defs>"):lines.index("</defs>") + 1])
g_open = next(l for l in lines if l.startswith("<g "))
body = lines[lines.index(g_open) + 1:lines.index("</g>")]


def pick(pattern):
    return [l for l in body if re.search(pattern, l)]


def square(half):
    return (CX - half, CY - half, 2 * half, 2 * half)


def write(name, view, content, wrap_glow=True):
    x, y, w, h = view
    inner = f"{g_open}\n" + "\n".join(content) + "\n</g>" if wrap_glow else "\n".join(content)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
           f'viewBox="{x} {y} {w} {h}">\n{defs}\n{inner}\n</svg>\n')
    with open(os.path.join(OUT, name + ".svg"), "w") as f:
        f.write(svg)


os.makedirs(OUT, exist_ok=True)

# Static base: background, grid, outer ring, inner ring, ticks, crosshair, bracket.
bg = [l for l in lines if l.startswith("<rect")]
static = (pick(r'r="430"') + pick(r'r="120"') + [l for l in pick(r"^<line ") if not l.startswith("<line x1=\"180\"")]
          + pick(r"^<path d=\"M1160") + pick(r"^<path d=\"M150 270"))
write("base", (0, 0, 2560, 1440), bg + [g_open] + static + ["</g>"], wrap_glow=False)

# Pulsing core glow (no glow filter, it is a soft gradient already).
write("core", square(520), [l for l in lines if 'fill="url(#core)"' in l], wrap_glow=False)

# Rotating rings. Half-size includes room for the glow blur.
write("ring400", square(420), pick(r"A400 400"))
write("ring360", square(380), pick(r"A360 360"))
write("dash300", square(320), pick(r'r="300"'))
write("arc250", square(275), pick(r"A250 250"))
write("arc180", square(200), pick(r"A180 180"))

print("layers written to", OUT)
