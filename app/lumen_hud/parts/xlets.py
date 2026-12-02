"""The Cinnamon extension (animated wallpaper) and desklet (system monitor)."""
import re
import subprocess
from pathlib import Path

from ..core import (DESKTOP_SRC, Ctx, PartError, State, Status, gs_get, gs_set, have_session, home,
                    reload_xlet, same_tree, strv_format, strv_parse)
from . import Part


class _Xlet(Part):
    uuid = ""
    kind = ""          # "extension" or "desklet"
    src: Path

    @property
    def folder(self) -> Path:
        return home() / ".local" / "share" / "cinnamon" / f"{self.kind}s" / self.uuid

    @property
    def settings_folder(self) -> Path:
        return home() / ".config" / "cinnamon" / "spices" / self.uuid

    @property
    def key(self) -> str:
        return f"enabled-{self.kind}s"

    def _entries(self) -> list[str]:
        return strv_parse(gs_get("org.cinnamon", self.key)) if have_session() else []

    def _mine(self, entry: str) -> bool:
        return entry.split(":")[0] == self.uuid

    def available(self):
        return None

    def status(self) -> Status:
        installed = self.folder.is_dir()
        on = any(self._mine(e) for e in self._entries())
        if installed and on:
            if not same_tree(self.src, self.folder):
                return Status(State.OUTDATED, "On, but older than this copy of Lumen HUD")
            return Status(State.ON, "On")
        if installed:
            return Status(State.PARTIAL, f"Installed but not switched on")
        if on:
            return Status(State.PARTIAL, f"Switched on, but its files are missing")
        return Status(State.OFF, "Off")

    def enable(self, ctx: Ctx, opts: dict):
        ctx.heading(self.title + ":")
        was_running = self.folder.is_dir() and any(self._mine(e) for e in self._entries())
        ctx.copy_tree(self.src, self.folder)
        if not have_session():
            ctx.say(f"No desktop session found; switch it on in System Settings > {self.kind.title()}s.")
            return
        entries = self._entries()
        if any(self._mine(e) for e in entries):
            if was_running:
                reload_xlet(ctx, self.uuid, self.kind.upper())
                ctx.did("reloaded", "reload", "it in Cinnamon")
            return
        self._add(ctx, entries)

    def _add(self, ctx: Ctx, entries: list[str]):
        gs_set(ctx, "org.cinnamon", self.key, strv_format(entries + [self.uuid]))
        ctx.did("switched on", "switch on", self.uuid)

    def disable(self, ctx: Ctx, opts: dict):
        ctx.heading(self.title + ":")
        if have_session():
            entries = self._entries()
            keep = [e for e in entries if not self._mine(e)]
            if keep != entries:
                gs_set(ctx, "org.cinnamon", self.key, strv_format(keep))
                ctx.did("switched off", "switch off", self.uuid)
        else:
            ctx.say("No desktop session found; skipping the switch-off step (removing the files is enough).")
        ctx.remove(self.folder)
        ctx.remove(self.settings_folder)


class LiveWallpaper(_Xlet):
    id = "live"
    title = "Animated wallpaper"
    summary = "Rotating rings, a pulsing core and a radar sweep under your windows (about 7% of one CPU core)."
    icon = "preferences-desktop-wallpaper-symbolic"
    uuid = "lumen-hud-live@lumen"
    kind = "extension"
    src = DESKTOP_SRC / "live-wallpaper" / uuid


class MonitorDesklet(_Xlet):
    id = "desklet"
    title = "System monitor"
    summary = "Desklet with a clock, CPU/memory/disk gauges and network graphs, in the empty space left of the HUD."
    icon = "utilities-system-monitor-symbolic"
    uuid = "lumen-hud-monitor@lumen"
    kind = "desklet"
    src = DESKTOP_SRC / "desklet" / uuid

    def _add(self, ctx: Ctx, entries: list[str]):
        x, y = desklet_position()
        try:
            next_id = int(gs_get("org.cinnamon", "next-desklet-id").split()[-1])
        except (AttributeError, ValueError):
            raise PartError("couldn't read org.cinnamon next-desklet-id")
        gs_set(ctx, "org.cinnamon", self.key, strv_format(entries + [f"{self.uuid}:{next_id}:{x}:{y}"]))
        gs_set(ctx, "org.cinnamon", "next-desklet-id", str(next_id + 1))
        ctx.did("put", "put", f"it on the desktop at {x},{y}. Drag it to move it; right-click > Configure for its settings.")


def desklet_position() -> tuple[int, int]:
    """The empty space at the left of the wallpaper, where the HUD centre isn't.

    x = 145, y centred on 445 in the 2560x1440 wallpaper, which Cinnamon zooms to
    cover the primary screen. The desklet is about 400 px tall.
    """
    w, h, ox, oy = 1920, 1080, 0, 0
    try:
        out = subprocess.run(["xrandr"], capture_output=True, text=True).stdout
        for line in out.splitlines():
            if " primary " in line:
                m = re.search(r"(\d+)x(\d+)\+(\d+)\+(\d+)", line)
                if m:
                    w, h, ox, oy = map(int, m.groups())
    except FileNotFoundError:
        pass
    s = max(w / 2560, h / 1440)
    x = ox + (w - 2560 * s) / 2 + 145 * s
    y = oy + (h - 1440 * s) / 2 + 445 * s - 200
    return int(x), int(max(y, 30))
