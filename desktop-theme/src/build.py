#!/usr/bin/env python3
"""Build the Lumen HUD theme on top of Linux Mint's Mint-Y-Dark sources.

Usage: build.py <path-to-mint-themes-checkout> <output-dir>
"""
import os
import re
import shutil
import subprocess
import sys

NAME = "Lumen-HUD"
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- palette
ACCENT = "#00c8f0"        # glow / beams / focus
ACCENT_ASSET = "#00a6cc"  # checkboxes, radios, switches (white glyph on top)
SELECT_BG = "#0b6a87"     # row / text selection (white text on top)

GTK_DARK = {
    "base_color": "#0a141d",
    "text_color": "#d4f1fb",
    "header_bg": "#060d14",
    "bg_color": "#0b1622",
    "borders_color": "#163246",
    "separator_color": "#12283a",
    "header_bg_backdrop": "#08111a",
    "header_border": "#10394c",
    "header_highlight": "#0f2232",
    "osd_bg_color": "#07121c",
    "entry_border": "#1a4257",
    "fg_color": "transparentize(#e6f9ff, 0.08)",
    "header_entry_bg": "transparentize(#00c8f0, 0.94)",
    "header_entry_border": "transparentize(#00c8f0, 0.7)",
    "button_bg": "#0e1d2a",
    "insensitive_bg_color": "#0c1824",
    "header_button_bg": "transparentize(#00c8f0, 0.94)",
    "header_button_border": "transparentize(#00c8f0, 0.72)",
    "trough_color_treeview": "#0a1a26",
    "trough_color": "#0a1a26",
    "wm_title_unfocused": "#5e7f8f",
    "wm_button_hover_bg": "#12303f",
    "wm_button_active_bg": "#1d5d75",
    "wm_icon_bg": "#7fdcf5",
    "wm_icon_unfocused_bg": "#3b5868",
    "wm_icon_hover_bg": "#e6fbff",
}
GTK_GLOBAL = {
    "accent_color": ACCENT,
    "selected_bg_color": SELECT_BG,
    "selected_fg_color": "#FFFFFF",
    "osd_fg_color": "#cdeffa",
    "dim_label_fg_color": "transparentize(#9fd6e8, 0.25)",
    "tooltip_bg_color": "transparentize(#03121b, 0.04)",
    "tooltip_fg_color": "#d4f1fb",
    "link_color": "#4fe3ff",
    "link_visited_color": "#7fb8ff",
    "warning_color": "#ffb020",
    "error_color": "#ff4d5e",
    "success_color": "#3ddc97",
    "destructive_color": "#ff4d5e",
    "suggested_color": ACCENT,
    "question_color": ACCENT,
    "wm_button_close_bg": "#c83a3a",
    "wm_button_close_hover_bg": "#ff4d5e",
    "wm_button_close_active_bg": "#9e2b2b",
    "xfce_panel_bg": "#060d14",
    "panel_bg": "#060d14",
    "panel_fg": "#cdeffa",
    "terminal_bg": "#060d14",
    "menu_selected_bg_color": "transparentize(#00c8f0, 0.84)",
    "dark_sidebar_bg": "#08121b",
    "filechooser_bg": "#08121b",
}

CIN_DARK = {
    "bg_color": "#08121b",
    "bg_color2": "#0f2130",
    "bg_color3": "#163246",
    "bg_color4": "#12293b",
    "panel_bg": "#050c13",
    "panel_active_bg": "transparentize(#00c8f0, 0.85)",
    "borders_color": "#163246",
    "separator_color": "#11283a",
    "panel_fg": "#cdeffa",
    "text_color": "#cdeffa",
    "fg_color": "#d8f5ff",
    "noaccent_selected_fg_color": "#ffffff",
    "dim_color": "#7fa9b8",
    "link_color": "#4fe3ff",
    "osd_destructive_color": "#ff4d5e",
    "entry_border": "#1a4257",
    "button_bg": "#0f2130",
    "corner_bar_highlighted": "#2b6a85",
}
CIN_GLOBAL = {
    "accent_color": ACCENT,
    "radius": "3px",
    "menus_border_color": "transparentize(#00c8f0, 0.6)",
    "shadow_color": "rgba(0, 0, 0, 0.6)",
    "warning_color": "#ffb020",
    "error_color": "#ff4d5e",
    "destructive_color": "#ff4d5e",
    "tooltip_bg_color": "transparentize(#03121b, 0.04)",
    "tooltip_border_color": "transparentize(#00c8f0, 0.55)",
    "osd_fg_color": "#cdeffa",
    "osd_bg_color": "#07121c",
}

# Dark greys baked into the SVG assets -> navy equivalents
ASSET_COLORS = {
    "#35a854": ACCENT_ASSET,
    "#1a1a1a": "#050c13",
    "#2d2d2d": "#0c1824",
    "#2b303b": "#0b1622",
    "#2d323f": "#0c1825",
    "#353535": "#10202e",
    "#353a47": "#10202e",
    "#3b3c3e": "#12263a",
    "#434343": "#163246",
    "#454545": "#17344a",
    "#5b5b5b": "#2b5568",
}

# libadwaita / libAdapta named colours
ADW_COLORS = {
    "#35A854": ACCENT_ASSET,
    "#35a854": ACCENT_ASSET,
    "#222226": "#060d14",
    "#1d1d20": "#0a141d",
    "#383838": "#0c1a26",
    "#2a2a2a": "#0b1722",
    "#272727": "#0a1520",
    "#454545": "#12303f",
    "#616166": "#3b5868",
}


def sh(cmd, cwd=None):
    r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        raise SystemExit("failed: %s" % cmd)
    return r.stdout + r.stderr


def set_vars(text, mapping, block=None):
    """Replace `$name: value;` assignments. block='dark' limits to the @else branch."""
    if block == "dark":
        start = text.index("} @else {")
        end = text.index("\n}", start + 9)
        head, body, tail = text[:start], text[start:end], text[end:]
        return head + set_vars(body, mapping) + tail
    for key, val in mapping.items():
        pat = re.compile(r"(\$%s:\s*)([^;]+)(;)" % re.escape(key))
        if not pat.search(text):
            continue
        text = pat.sub(lambda m: m.group(1) + val + m.group(3), text)
    return text


def edit(path, fn):
    with open(path) as f:
        t = f.read()
    t = fn(t)
    with open(path, "w") as f:
        f.write(t)


def recolor(path, mapping):
    def fn(t):
        for a, b in mapping.items():
            t = re.sub(re.escape(a), b, t, flags=re.I)
        return t
    edit(path, fn)


def main():
    mint, out = sys.argv[1], sys.argv[2]
    work = os.path.join(out, "_work")
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(os.path.join(mint, "src", "Mint-Y"), work)

    # ---- GTK 3 & 4 colours + overrides
    for ver, ovr in (("gtk-3.0", "gtk3_hud.scss"), ("gtk-4.0", "gtk4_hud.scss")):
        sass = os.path.join(work, ver, "sass")
        edit(os.path.join(sass, "_colors.scss"),
             lambda t: set_vars(set_vars(t, GTK_DARK, "dark"), GTK_GLOBAL))
        shutil.copy(os.path.join(HERE, "overrides", ovr), os.path.join(sass, "_hud.scss"))
        edit(os.path.join(sass, "gtk-dark.scss"), lambda t: t.rstrip() + "\n@import 'hud';\n")

        # Patch the button mixin so hover glows everywhere it is used
        def glow(t):
            return t.replace(
                "    background-color: lighten($button_bg, 5%);\n",
                "    background-color: lighten($button_bg, 4%);\n"
                "    border-color: transparentize($accent_color, 0.3);\n", 1)
        edit(os.path.join(sass, "_drawing.scss"), glow)

        # Recolour and re-render the bitmap assets
        recolor(os.path.join(work, ver, "assets.svg"), ASSET_COLORS)
        sh("rm -f assets/*.png", cwd=os.path.join(work, ver))
        sh("./render-assets.sh", cwd=os.path.join(work, ver))
        sh("pysassc ./sass/gtk-dark.scss gtk-dark.css", cwd=os.path.join(work, ver))
        # Mint-Y forces GNOME Terminal fully opaque with this style property,
        # which blocks the terminal profile's transparency setting.
        edit(os.path.join(work, ver, "gtk-dark.css"),
             lambda t: re.sub(r"\s*-TerminalScreen-background-darkness:[^;]*;", "", t))
        # Lock screen: cinnamon-screensaver (a GTK 3 app) uses the theme's
        # rules only if the CSS contains ".csstage"; otherwise it loads its own.
        if ver == "gtk-3.0":
            # Login screen: Slick Greeter widgets carry the class "lightdm".
            extra = ""
            for fn in ("screensaver_hud.css", "greeter_hud.css"):
                with open(os.path.join(HERE, "overrides", fn)) as f:
                    extra += "\n\n" + f.read()
            edit(os.path.join(work, ver, "gtk-dark.css"), lambda t: t.rstrip() + extra)

    # ---- Cinnamon
    csass = os.path.join(work, "cinnamon", "sass")
    edit(os.path.join(csass, "_colors.scss"),
         lambda t: set_vars(set_vars(t, CIN_DARK, "dark"), CIN_GLOBAL))
    shutil.copy(os.path.join(HERE, "overrides", "cinnamon_hud.scss"), os.path.join(csass, "_hud.scss"))
    edit(os.path.join(csass, "cinnamon-dark.scss"), lambda t: t.rstrip() + "\n@import \"_hud\";\n")
    sh("pysassc ./sass/cinnamon-dark.scss cinnamon-dark.css", cwd=os.path.join(work, "cinnamon"))
    for d in ("common-assets", "dark-assets"):
        for root, _, files in os.walk(os.path.join(work, "cinnamon", d)):
            for f in files:
                if f.endswith(".svg"):
                    recolor(os.path.join(root, f), ASSET_COLORS)

    # ---- libadwaita / libAdapta
    for d in os.listdir(work):
        if d.startswith(("libadwaita-", "libadapta-")):
            for root, _, files in os.walk(os.path.join(work, d)):
                for f in files:
                    if f.endswith((".css", ".svg")):
                        recolor(os.path.join(root, f), ADW_COLORS)
            dark = os.path.join(work, d, "defaults-dark.css")
            if os.path.exists(dark):  # dark-only theme: light requests get the HUD too
                shutil.copy(dark, os.path.join(work, d, "defaults-light.css"))

    # ---- Assemble
    dest = os.path.join(out, NAME)
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    for ver in ("gtk-3.0", "gtk-4.0"):
        os.makedirs(os.path.join(dest, ver))
        shutil.copytree(os.path.join(work, ver, "assets"), os.path.join(dest, ver, "assets"))
        for fn in ("gtk.css", "gtk-dark.css"):
            shutil.copy(os.path.join(work, ver, "gtk-dark.css"), os.path.join(dest, ver, fn))
    c = os.path.join(dest, "cinnamon")
    os.makedirs(c)
    shutil.copytree(os.path.join(work, "cinnamon", "common-assets"), os.path.join(c, "common-assets"))
    shutil.copytree(os.path.join(work, "cinnamon", "dark-assets"), os.path.join(c, "dark-assets"))
    shutil.copy(os.path.join(work, "cinnamon", "cinnamon-dark.css"), os.path.join(c, "cinnamon.css"))
    shutil.copytree(os.path.join(work, "metacity-1"), os.path.join(dest, "metacity-1"))
    for d in os.listdir(work):
        if d.startswith(("libadwaita-", "libadapta-")):
            shutil.copytree(os.path.join(work, d), os.path.join(dest, d))
    th = os.path.join(HERE, "thumbnails")
    if os.path.isdir(th):
        shutil.copy(os.path.join(th, "cinnamon.png"), os.path.join(dest, "cinnamon", "thumbnail.png"))
        shutil.copy(os.path.join(th, "gtk.png"), os.path.join(dest, "gtk-3.0", "thumbnail.png"))
        shutil.copy(os.path.join(th, "metacity.png"), os.path.join(dest, "metacity-1", "thumbnail.png"))
    with open(os.path.join(dest, "index.theme"), "w") as f:
        f.write("""[Desktop Entry]
Type=X-GNOME-Metatheme
Name=%s
Comment=Dark holographic HUD theme for Cinnamon, built on Mint-Y
Encoding=UTF-8

[X-GNOME-Metatheme]
GtkTheme=%s
MetacityTheme=%s
IconTheme=Mint-Y-Aqua
CursorTheme=Bibata-Modern-Classic
ButtonLayout=:minimize,maximize,close
""" % (NAME, NAME, NAME))
    print("built", dest)


if __name__ == "__main__":
    main()
