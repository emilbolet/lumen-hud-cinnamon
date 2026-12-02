"""Lets Flatpak apps use the theme: a GTK_THEME=Lumen-HUD override plus read access to the theme folders."""
from ..core import Ctx, State, Status, data_home, which
from . import Part

THEME_LINE = "GTK_THEME=Lumen-HUD"
FILESYSTEMS = {"xdg-data/themes:ro", "~/.themes:ro"}


def overrides_dir():
    return data_home() / "flatpak" / "overrides"


def _has_lumen(path) -> bool:
    try:
        return THEME_LINE in path.read_text().splitlines()
    except OSError:
        return False


class FlatpakApps(Part):
    id = "flatpak"
    title = "Flatpak apps"
    summary = "Makes Flatpak apps use the theme too (GNOME's own libadwaita apps ignore it). Needs the desktop theme."
    icon = "system-software-install-symbolic"

    def available(self):
        return None if which("flatpak") else "Flatpak isn't installed"

    def status(self) -> Status:
        if _has_lumen(overrides_dir() / "global"):
            return Status(State.ON, "On for all Flatpak apps")
        if any(_has_lumen(f) for f in overrides_dir().glob("*") if f.is_file()):
            return Status(State.PARTIAL, "On for some Flatpak apps")
        return Status(State.OFF, "Off")

    def enable(self, ctx: Ctx, opts: dict):
        ctx.heading("Flatpak apps:")
        ctx.run("flatpak", "override", "--user", *[f"--filesystem={f}" for f in sorted(FILESYSTEMS)],
                f"--env={THEME_LINE}")
        ctx.did("set", "set", "GTK_THEME=Lumen-HUD for all Flatpak apps, with read access to the theme folders")

    def disable(self, ctx: Ctx, opts: dict):
        ctx.heading("Flatpak apps:")
        found = False
        for f in sorted(overrides_dir().glob("*")):     # "global" and per-app overrides
            if not f.is_file() or not _has_lumen(f):
                continue
            found = True
            # Back up into a subfolder: Flatpak reads every file at the top of overrides/.
            bk = overrides_dir() / "lumen-hud-backup"
            ctx.backup(f, bk / f.name)
            # Edit the file directly: "flatpak override --unset-env" would leave an
            # "unset GTK_THEME" entry behind instead of removing the setting.
            text = strip_override(f.read_text())
            if text:
                ctx.write_text(f, text)
            elif not ctx.dry:
                f.unlink()
            ctx.did("removed", "remove", f"the Lumen HUD override from {f}")
        if not found:
            ctx.say("no Lumen HUD Flatpak override found")


def strip_override(content: str) -> str:
    sections = []                                      # [header, [key lines]]
    for line in content.splitlines():
        if line.startswith("["):
            sections.append([line, []])
            continue
        if not line.strip() or not sections or line.strip() == THEME_LINE:
            continue
        if line.startswith("filesystems="):
            keep = [x for x in line[len("filesystems="):].split(";") if x and x not in FILESYSTEMS]
            if not keep:
                continue
            line = "filesystems=" + ";".join(keep) + ";"
        sections[-1][1].append(line)
    text = "\n\n".join("\n".join([h] + body) for h, body in sections if body)
    return text + "\n" if text else ""
