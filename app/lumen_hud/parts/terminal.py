"""A "Lumen HUD" GNOME Terminal profile."""
import re
import uuid

from ..core import Ctx, PartError, State, Status, gs_get, gs_quote, gs_set, strv_format, strv_parse
from . import Option, Part

BASE = "/org/gnome/terminal/legacy/profiles:"
LIST = "org.gnome.Terminal.ProfilesList"
NAME = "Lumen HUD"
COLOURS = {
    "use-theme-colors": "false",
    "background-color": "'#060d14'",
    "foreground-color": "'#d4f1fb'",
    "palette": "['#0f2130', '#ff4d5e', '#3ddc97', '#ffb020', '#2e8bff', '#b98aff', '#00c8f0', '#b8d8e4', "
               "'#2b5568', '#ff7a86', '#6ff0b6', '#ffc95c', '#6fb0ff', '#d2b3ff', '#4fe3ff', '#e6f9ff']",
    "bold-color-same-as-fg": "true",
    "bold-is-bright": "false",
    "cursor-colors-set": "true",
    "cursor-background-color": "'#00c8f0'",
    "cursor-foreground-color": "'#060d14'",
    "highlight-colors-set": "true",
    "highlight-background-color": "'#0b6a87'",
    "highlight-foreground-color": "'#ffffff'",
    "scrollbar-policy": "'never'",
}


def profile_schema(pid: str) -> str:
    return f"org.gnome.Terminal.Legacy.Profile:{BASE}/:{pid}/"


def profiles() -> list[str]:
    return [p for p in strv_parse(gs_get(LIST, "list")) if re.fullmatch(r"[0-9a-f-]{36}", p)]


def lumen_profiles() -> list[str]:
    return [p for p in profiles() if gs_get(profile_schema(p), "visible-name") == gs_quote(NAME)]


class TerminalProfile(Part):
    id = "terminal"
    title = "Terminal profile"
    summary = "A Lumen HUD colour profile for GNOME Terminal, with a see-through background."
    icon = "utilities-terminal-symbolic"
    group = "Terminal and editors"

    def available(self):
        return None if gs_get(LIST, "list") is not None else "GNOME Terminal isn't installed"

    def status(self) -> Status:
        mine = lumen_profiles()
        if not mine:
            return Status(State.OFF, "Off")
        p = profile_schema(mine[0])
        bits = []
        if gs_get(LIST, "default") == gs_quote(mine[0]):
            bits.append("default profile")
        if gs_get(p, "use-transparent-background") == "true":
            bits.append(f"{gs_get(p, 'background-transparency-percent')}% see-through")
        else:
            bits.append("solid background")
        if any(gs_get(p, k) != v for k, v in COLOURS.items()):
            return Status(State.OUTDATED, "On, but its colours differ from this copy of Lumen HUD")
        return Status(State.ON, "On: " + ", ".join(bits))

    def options(self):
        cur = 22
        mine = lumen_profiles() if self.available() is None else []
        if mine:
            p = profile_schema(mine[0])
            if gs_get(p, "use-transparent-background") == "true":
                try:
                    cur = int(gs_get(p, "background-transparency-percent"))
                except (TypeError, ValueError):
                    pass
            else:
                cur = 0
        return [Option("transparency", "Background transparency (%)", "int", cur, minimum=0, maximum=100),
                Option("default", "Make it the default profile", "bool", True)]

    def enable(self, ctx: Ctx, opts: dict):
        ctx.heading("Terminal profile:")
        t = int(opts.get("transparency", 22))
        if not 0 <= t <= 100:
            raise PartError("transparency must be a number from 0 to 100")
        mine = lumen_profiles()
        if mine:
            pid, action = mine[0], ("updated", "update")
        else:
            pid, action = str(uuid.uuid4()), ("added", "add")
            gs_set(ctx, LIST, "list", strv_format(profiles() + [pid]))
        p = profile_schema(pid)
        gs_set(ctx, p, "visible-name", gs_quote(NAME))
        for k, v in COLOURS.items():
            gs_set(ctx, p, k, v)
        if t > 0:
            gs_set(ctx, p, "use-transparent-background", "true")
            gs_set(ctx, p, "background-transparency-percent", str(t))
        else:
            gs_set(ctx, p, "use-transparent-background", "false")
        ctx.did(*action, f"the Lumen HUD profile ({t}% transparency)")
        if opts.get("default", True):
            gs_set(ctx, LIST, "default", gs_quote(pid))
            ctx.did("made", "make", "it the default profile")

    def disable(self, ctx: Ctx, opts: dict):
        ctx.heading("Terminal profile:")
        mine = lumen_profiles()
        others = [p for p in profiles() if p not in mine]
        if not mine:
            ctx.say("no Lumen HUD profile found")
            return
        if not others:
            raise PartError("Lumen HUD is your only terminal profile, so it was kept (GNOME Terminal needs one). "
                            "Add another profile in Terminal > Preferences, then try again.")
        default = gs_str_default()
        if default in mine:
            gs_set(ctx, LIST, "default", gs_quote(others[0]))
            ctx.say(f"default profile -> {others[0]}")
        gs_set(ctx, LIST, "list", strv_format(others))
        for pid in mine:
            ctx.run("dconf", "reset", "-f", f"{BASE}/:{pid}/")
            ctx.did("removed", "remove", f"Lumen HUD profile {pid}")


def gs_str_default() -> str:
    return (gs_get(LIST, "default") or "").strip("'")
