"""GTK / window-border / Cinnamon theme (which includes the lock screen) and the wallpaper."""
import subprocess
from datetime import datetime
from pathlib import Path

from ..core import (THEME_SRC, WALLPAPER_SRC, Ctx, State, Status, config_dir, gs_get, gs_quote, gs_reset, gs_set,
                    have_session, home, same_file, same_tree, tidy_config_dir)
from . import Option, Part

# The settings install saves before switching, and uninstall puts back.
KEYS = [("org.cinnamon.desktop.interface", "gtk-theme"),
        ("org.cinnamon.desktop.wm.preferences", "theme"),
        ("org.cinnamon.theme", "name"),
        ("org.cinnamon.desktop.background", "picture-uri")]
# GTK apps outside Cinnamon read the org.gnome.desktop copies of these two.
GNOME_COPIES = [(("org.gnome.desktop.interface", "gtk-theme"), ("org.cinnamon.desktop.interface", "gtk-theme")),
                (("org.gnome.desktop.wm.preferences", "theme"), ("org.cinnamon.desktop.wm.preferences", "theme"))]


def theme_dir() -> Path:
    return home() / ".themes" / "Lumen-HUD"


def prev_conf() -> Path:
    return config_dir() / "previous.conf"


def pictures_dirs() -> list[Path]:
    """The XDG Pictures folder, and ~/Pictures (xdg-user-dir answers $HOME without user-dirs.dirs)."""
    dirs = []
    try:
        out = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True, text=True).stdout.strip()
        if out:
            dirs.append(Path(out))
    except FileNotFoundError:
        pass
    dirs.append(home() / "Pictures")
    return list(dict.fromkeys(dirs))


def is_lumen(value: str | None) -> bool:
    return bool(value) and (value == "'Lumen-HUD'" or "lumen-hud-wallpaper" in value)


class DesktopTheme(Part):
    id = "desktop"
    title = "Desktop theme"
    summary = "Panel, menus, apps, window borders, lock screen and the HUD wallpaper."
    icon = "preferences-desktop-theme-symbolic"

    def status(self) -> Status:
        installed = theme_dir().is_dir()
        active = have_session() and gs_get(*KEYS[0]) == "'Lumen-HUD'"
        if installed and active:
            wall = pictures_dirs()[0] / WALLPAPER_SRC.name
            if not same_tree(THEME_SRC, theme_dir()) or (wall.exists() and not same_file(WALLPAPER_SRC, wall)):
                return Status(State.OUTDATED, "On, but older than this copy of Lumen HUD")
            return Status(State.ON, "On")
        if installed:
            return Status(State.PARTIAL, "Installed in ~/.themes but not selected")
        if active:
            return Status(State.PARTIAL, "Selected, but ~/.themes/Lumen-HUD is missing")
        return Status(State.OFF, "Off")

    def options(self):
        return [Option("apply", "Switch the theme and wallpaper on (not just copy the files)", "bool", True),
                Option("theme", "Theme to go back to (empty: the one you had before)", "text", "", when="off",
                       help="for example Mint-Y-Dark-Aqua")]

    def enable(self, ctx: Ctx, opts: dict):
        ctx.heading("Desktop theme:")
        session = have_session()
        # Remember the current look so switching off can put it back. Saved only once,
        # and only while Lumen HUD isn't active, so a reinstall never saves Lumen HUD's own.
        if session and not prev_conf().exists() and gs_get(*KEYS[0]) != "'Lumen-HUD'":
            lines = [f"# Settings from before Lumen HUD was installed ({datetime.now():%Y-%m-%d %H:%M})."]
            lines += [f"{s} {k} {gs_get(s, k)}" for s, k in KEYS]
            ctx.write_text(prev_conf(), "\n".join(lines) + "\n")
            ctx.did("saved", "save", f"your current theme and wallpaper to {prev_conf()}")
        ctx.copy_tree(THEME_SRC, theme_dir())
        wall = pictures_dirs()[0] / WALLPAPER_SRC.name
        ctx.copy_file(WALLPAPER_SRC, wall)
        if not opts.get("apply", True):
            ctx.say("Pick Lumen-HUD in System Settings > Themes to use it.")
            return
        if not session:
            ctx.say("No desktop session found; pick Lumen-HUD in System Settings > Themes.")
            return
        for s, k in KEYS[:3]:
            gs_set(ctx, s, k, "'Lumen-HUD'")
        gs_set(ctx, *KEYS[3], gs_quote(f"file://{wall}"))
        ctx.did("switched", "switch", "the GTK, window-border and Cinnamon themes and the wallpaper to Lumen HUD")

    def disable(self, ctx: Ctx, opts: dict):
        ctx.heading("Desktop theme:")
        theme = (opts.get("theme") or "").strip()
        if have_session():
            saved = self._saved()
            if saved:
                ctx.did("restoring", "restore", "the settings saved when Lumen HUD was installed")
            for s, k in KEYS:      # only touch settings that still point at Lumen HUD
                if not is_lumen(gs_get(s, k)):
                    continue
                prev = saved.get((s, k))
                if theme and k != "picture-uri":
                    gs_set(ctx, s, k, gs_quote(theme))
                    ctx.say(f"{s} {k} -> {theme}")
                elif prev:
                    gs_set(ctx, s, k, prev)      # already in gsettings' quoted form
                    ctx.say(f"{s} {k} -> {prev} (your previous setting)")
                else:
                    gs_reset(ctx, s, k)
                    ctx.say(f"{s} {k} -> " + ("Mint default" if ctx.dry else f"{gs_get(s, k)} (Mint default)"))
            for (gs, gk), (cs, ck) in GNOME_COPIES:
                if gs_get(gs, gk) != "'Lumen-HUD'":
                    continue
                if ctx.dry:
                    ctx.say(f"[dry-run] {gs} {gk} -> same as {cs} {ck} after the step above")
                    continue
                new = gs_get(cs, ck)
                if new == "'Lumen-HUD'" or new is None:
                    gs_reset(ctx, gs, gk)
                else:
                    gs_set(ctx, gs, gk, new)
                ctx.say(f"{gs} {gk} -> {gs_get(gs, gk)}")
        else:
            ctx.say("No desktop session found; skipping the theme switch (pick a theme in System Settings > Themes).")
        ctx.remove(prev_conf())
        ctx.remove(theme_dir())
        for d in pictures_dirs():
            ctx.remove(d / WALLPAPER_SRC.name)
        # Backups of the theme's own CSS files made while it was being tuned.
        if config_dir().is_dir():
            for b in sorted(config_dir().glob("backup-*")):
                ctx.remove(b)
        tidy_config_dir(ctx)

    @staticmethod
    def _saved() -> dict:
        """previous.conf: one "<schema> <key> <value as gsettings prints it>" per line."""
        out = {}
        if not prev_conf().is_file():
            return out
        for line in prev_conf().read_text().splitlines():
            if line.startswith("#") or line.count(" ") < 2:
                continue
            s, k, v = line.split(" ", 2)
            if not is_lumen(v) and v != "None":
                out[(s, k)] = v
        return out
