"""The oh-my-posh prompt theme, switched on with a line in ~/.bashrc."""
import re
from datetime import datetime

from ..core import REPO, Ctx, State, Status, home, same_file, tilde, which
from . import Part

SRC = REPO / "terminal" / "oh-my-posh" / "lumen-hud.omp.json"
NAME = SRC.name
INIT = re.compile(r"^[^#]*oh-my-posh init bash")
ANY_INIT = re.compile(r"^[^#]*oh-my-posh init")


def bashrc():
    return home() / ".bashrc"


def config_dirs():
    # oh-my-posh's docs use ~/.config/oh-my-posh; some setups use ~/.config/ohmyposh.
    return [home() / ".config" / "ohmyposh", home() / ".config" / "oh-my-posh"]


def installed_file():
    return next((d / NAME for d in config_dirs() if (d / NAME).is_file()), None)


def lumen_line_present() -> bool:
    try:
        return any(NAME in l and not l.lstrip().startswith("#") for l in bashrc().read_text().splitlines())
    except OSError:
        return False


def stamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


class Prompt(Part):
    id = "prompt"
    title = "Shell prompt"
    summary = "A two-line HUD prompt for bash, drawn by oh-my-posh. Needs a Nerd Font in the terminal."
    icon = "utilities-terminal-symbolic"
    group = "Terminal and editors"
    confirm_on = "This adds an oh-my-posh line to ~/.bashrc (or changes the one there). A backup is made first."
    confirm_off = "This changes the Lumen HUD line in ~/.bashrc back. A backup is made first."

    def available(self):
        if not which("oh-my-posh"):
            return "oh-my-posh isn't installed (see terminal/oh-my-posh/README.md)"
        return None

    def status(self) -> Status:
        line = lumen_line_present()
        f = installed_file()
        if line and f:
            if not same_file(SRC, f):
                return Status(State.OUTDATED, "On, but older than this copy of Lumen HUD")
            return Status(State.ON, "On in bash (open a new terminal to see changes)")
        if line:
            return Status(State.PARTIAL, f"~/.bashrc uses it, but {NAME} is missing")
        if f:
            return Status(State.PARTIAL, f"{tilde(f)} is there, but ~/.bashrc doesn't use it")
        return Status(State.OFF, "Off")

    def enable(self, ctx: Ctx, opts: dict):
        ctx.heading("oh-my-posh prompt:")
        f = installed_file() or next((d for d in config_dirs() if d.is_dir()), config_dirs()[1]) / NAME
        ctx.copy_file(SRC, f)
        if lumen_line_present():
            ctx.say("~/.bashrc already uses it")
            return
        rc = bashrc()
        text = rc.read_text() if rc.exists() else ""
        if rc.exists():
            # Named bak-lumen-<date>: switching off looks in the oldest one for the line to go back to.
            ctx.backup(rc, home() / f".bashrc.bak-lumen-{stamp()}")
        line = f'eval "$(oh-my-posh init bash --config {tilde(f)})"'
        lines = text.split("\n")
        hit = next((i for i, l in enumerate(lines) if INIT.match(l)), None)
        if hit is not None:
            old = lines[hit]
            lines[hit] = line
            ctx.write_text(rc, "\n".join(lines))
            ctx.did("replaced", "replace", f"the oh-my-posh line in ~/.bashrc: {old.strip()} -> {line}")
        else:
            sep = "" if not text or text.endswith("\n") else "\n"
            ctx.write_text(rc, text + sep + "\n# Lumen HUD prompt (oh-my-posh)\n" + line + "\n")
            ctx.did("added", "add", f"to ~/.bashrc: {line}")
        ctx.say("Open a new terminal to see it.")

    def disable(self, ctx: Ctx, opts: dict):
        ctx.heading("oh-my-posh prompt:")
        rc = bashrc()
        if lumen_line_present():
            # The oldest backup made when Lumen HUD was installed holds the line to go back to.
            olds = sorted(home().glob(".bashrc.bak-lumen-2*"))
            prev = ""
            if olds:
                prev = next((l for l in olds[0].read_text().splitlines()
                             if ANY_INIT.match(l) and NAME not in l), "")
            ctx.backup(rc, home() / f".bashrc.bak-lumen-uninstall-{stamp()}")
            out = []
            for l in rc.read_text().split("\n"):
                if NAME in l and not l.lstrip().startswith("#"):
                    out.append(prev if prev else "# " + l + "  # disabled by Lumen HUD uninstall")
                else:
                    out.append(l)
            ctx.write_text(rc, "\n".join(out))
            if prev:
                ctx.did("restored", "restore", f"the ~/.bashrc prompt line from {olds[0].name}: {prev}")
            else:
                ctx.did("commented out", "comment out", "the ~/.bashrc prompt line (no earlier oh-my-posh line found)")
        else:
            ctx.say("no Lumen HUD line in ~/.bashrc")
        for d in config_dirs():
            ctx.remove(d / NAME)
