"""Shared plumbing for the parts: paths, the action context, gsettings and file helpers.

Every change to the system goes through a Ctx, so a dry run only reports what it
would do, and the GUI and the command line show the same messages.
"""
import enum
import filecmp
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
# The .deb (packaging/make_deb.py) puts the same folder layout here; the package then
# provides the menu entry and the polkit action for the login screen.
PACKAGED = REPO == Path("/usr/share/lumen-hud")
DESKTOP_SRC = REPO / "desktop-theme"
THEME_SRC = DESKTOP_SRC / "Lumen-HUD"
WALLPAPER_SRC = DESKTOP_SRC / "wallpaper" / "lumen-hud-wallpaper.png"


def home() -> Path:
    return Path(os.environ.get("HOME") or Path.home())


def config_dir() -> Path:
    """~/.config/lumen-hud: previous settings and backups."""
    return home() / ".config" / "lumen-hud"


def data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or home() / ".local" / "share")


class PartError(Exception):
    """A part couldn't do what was asked; the message is shown to the user."""


class State(enum.Enum):
    ON = "on"                # installed and switched on
    OUTDATED = "outdated"    # switched on, but older than the copy in this repo
    PARTIAL = "partial"      # files are there but it isn't switched on (or the reverse)
    OFF = "off"
    UNAVAILABLE = "unavailable"   # can't be used on this PC (program missing, ...)


@dataclass
class Status:
    state: State
    detail: str = ""

    @property
    def is_on(self) -> bool:
        return self.state in (State.ON, State.OUTDATED)


class Ctx:
    """Carries out (or, in a dry run, only describes) the changes a part makes."""

    def __init__(self, dry=False, log=print):
        self.dry = dry
        self._log = log

    def say(self, msg: str):
        self._log("  " + msg)

    def heading(self, msg: str):
        self._log(msg)

    def did(self, past: str, future: str, text: str):
        """Report a change, as "would <future> <text>" in a dry run."""
        self.say(f"would {future} {text}" if self.dry else f"{past} {text}")

    def run(self, *cmd, check=True, quiet=False, env=None, input=None) -> subprocess.CompletedProcess | None:
        """Run a command that changes something. Returns None in a dry run."""
        if self.dry:
            self.say("[dry-run] " + " ".join(_quote(c) for c in cmd))
            return None
        p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=env, input=input)
        out = (p.stdout + p.stderr).strip()
        if out and not quiet:
            for line in out.splitlines():
                self.say(line)
        if check and p.returncode != 0:
            raise PartError(f"{cmd[0]} failed (exit {p.returncode})" + (f": {out.splitlines()[-1]}" if out else ""))
        return p

    # --- files -----------------------------------------------------------------
    def remove(self, path: Path, label: str | None = None):
        path = Path(path)
        if not (path.exists() or path.is_symlink()):
            return
        if not self.dry:
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink()
        self.did("removed", "remove", label or tilde(path))

    def copy_tree(self, src: Path, dst: Path):
        """Replace dst with a fresh copy of src."""
        if not self.dry:
            if dst.exists():
                shutil.rmtree(dst)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dst, symlinks=True)
        self.did("copied", "copy", f"{src.name} to {tilde(dst)}")

    def copy_file(self, src: Path, dst: Path, label: str | None = None):
        if not self.dry:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        self.did("copied", "copy", label or f"{src.name} to {tilde(dst)}")

    def backup(self, path: Path, dst: Path):
        """Copy path to dst, keeping its timestamps and mode."""
        if not self.dry:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dst)
        self.did("backed up", "back up", f"{tilde(path)} to {tilde(dst)}")

    def write_text(self, path: Path, text: str, label: str | None = None):
        if not self.dry:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        if label:
            self.did("updated", "update", label)


def _quote(s) -> str:
    """Shell quoting that stays readable for GVariant values such as ['a', 'b']."""
    import re
    import shlex
    s = str(s)
    if s and re.fullmatch(r"[^\"$`\\!]*", s) and "'" in s:
        return '"' + s + '"'
    return shlex.quote(s)


def tilde(p) -> str:
    s, h = str(p), str(home())
    return "~" + s[len(h):] if s == h or s.startswith(h + "/") else s


def same_tree(a: Path, b: Path) -> bool:
    """True if directory b holds the same files, with the same contents, as a."""
    if not (a.is_dir() and b.is_dir()):
        return False
    cmp = filecmp.dircmp(a, b)
    return _same(cmp)


def _same(cmp: filecmp.dircmp) -> bool:
    if cmp.left_only or cmp.right_only or cmp.funny_files:
        return False
    _, mismatch, errors = filecmp.cmpfiles(cmp.left, cmp.right, cmp.common_files, shallow=False)
    if mismatch or errors:
        return False
    return all(_same(sub) for sub in cmp.subdirs.values())


def same_file(a: Path, b: Path) -> bool:
    return a.is_file() and b.is_file() and filecmp.cmp(a, b, shallow=False)


def which(cmd: str) -> str | None:
    """shutil.which, also looking in ~/.local/bin and ~/bin (not always on a GUI's PATH)."""
    extra = os.pathsep.join(str(home() / d) for d in (".local/bin", "bin"))
    return shutil.which(cmd, path=os.environ.get("PATH", "") + os.pathsep + extra)


# --- gsettings -------------------------------------------------------------------
# The command-line tool is used rather than Gio.Settings: the parts run in a
# worker thread, and it keeps the exact behaviour of the original shell scripts.

def gs_get(schema: str, key: str) -> str | None:
    """The value as gsettings prints it (GVariant text), or None if unavailable."""
    try:
        p = subprocess.run(["gsettings", "get", schema, key], capture_output=True, text=True)
    except FileNotFoundError:
        return None
    return p.stdout.strip() if p.returncode == 0 else None


def gs_set(ctx: Ctx, schema: str, key: str, value: str):
    """value is GVariant text, for example "'Lumen-HUD'" or "['a', 'b']"."""
    ctx.run("gsettings", "set", schema, key, value)


def gs_reset(ctx: Ctx, schema: str, key: str):
    ctx.run("gsettings", "reset", schema, key)


_have_session = None


def have_session() -> bool:
    """True when Cinnamon's settings can be read (a desktop session is running)."""
    global _have_session
    if _have_session is None:
        _have_session = gs_get("org.cinnamon.theme", "name") is not None
    return _have_session


def strv_parse(text: str | None) -> list[str]:
    if not text:
        return []
    from gi.repository import GLib
    return list(GLib.Variant.parse(GLib.VariantType.new("as"), text, None, None).unpack())


def strv_format(items: list[str]) -> str:
    from gi.repository import GLib
    return GLib.Variant("as", items).print_(False)


def gs_str(text: str | None) -> str | None:
    """Unquote a GVariant string as gsettings prints it."""
    if text is None:
        return None
    from gi.repository import GLib
    try:
        return GLib.Variant.parse(GLib.VariantType.new("s"), text, None, None).unpack()
    except Exception:
        return text.strip("'")


def gs_quote(s: str) -> str:
    from gi.repository import GLib
    return GLib.Variant("s", s).print_(False)


def reload_xlet(ctx: Ctx, uuid: str, kind: str):
    """Ask Cinnamon to reload an extension/desklet whose files were replaced."""
    if ctx.dry or not have_session():
        return
    subprocess.run(["gdbus", "call", "--session", "--dest", "org.Cinnamon", "--object-path", "/org/Cinnamon",
                    "--method", "org.Cinnamon.ReloadXlet", uuid, kind], capture_output=True)


def tidy_config_dir(ctx: Ctx):
    """Remove ~/.config/lumen-hud once nothing is left in it."""
    d = config_dir()
    if d.is_dir() and not ctx.dry and not any(d.iterdir()):
        d.rmdir()
