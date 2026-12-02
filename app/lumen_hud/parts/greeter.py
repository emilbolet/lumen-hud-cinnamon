"""Login screen (LightDM Slick Greeter). System-wide, so the work is done by
greeter_root.py, started through pkexec (which shows the password/fingerprint dialog)."""
import os
import sys
from pathlib import Path

from ..core import PACKAGED, THEME_SRC, WALLPAPER_SRC, Ctx, PartError, State, Status, same_file, same_tree, which
from . import Option, Part

HELPER = Path(__file__).resolve().parents[1] / "greeter_root.py"
CONF = Path("/etc/lightdm/slick-greeter.conf")
THEME_DST = Path("/usr/share/themes/Lumen-HUD")
WALL_DST = Path("/usr/share/backgrounds/lumen-hud/lumen-hud-wallpaper.png")


def _uses_lumen() -> bool:
    try:
        return any(l.startswith("theme-name=Lumen-HUD") for l in CONF.read_text().splitlines())
    except OSError:
        return False


class LoginScreen(Part):
    id = "greeter"
    title = "Login screen"
    summary = "Themes the Slick Greeter login screen. System-wide, so it asks for your password."
    icon = "system-users-symbolic"
    confirm_on = ("This copies the theme and wallpaper to /usr/share and changes "
                  "/etc/lightdm/slick-greeter.conf (backed up first). You'll be asked for your password.")
    confirm_off = ("This restores /etc/lightdm/slick-greeter.conf and removes the system-wide copies "
                   "of the theme and wallpaper. You'll be asked for your password.")

    def available(self):
        if not (Path("/usr/sbin/slick-greeter").exists() or which("slick-greeter")):
            return "Slick Greeter isn't installed"
        if os.geteuid() != 0 and not which("pkexec"):
            if PACKAGED:
                return "pkexec isn't installed"
            return "pkexec isn't installed (run desktop-theme/install-greeter.sh with sudo instead)"
        return None

    def status(self) -> Status:
        on = _uses_lumen()
        files = THEME_DST.is_dir()
        if on and files:
            if not same_tree(THEME_SRC, THEME_DST) or not same_file(WALLPAPER_SRC, WALL_DST):
                return Status(State.OUTDATED, "On, but the system copy is older than this one")
            return Status(State.ON, "On (shows the next time the login screen starts)")
        if on or files:
            return Status(State.PARTIAL, "Partly installed")
        return Status(State.OFF, "Off")

    def options(self):
        return [Option("icons", "Icon theme on the login screen", "text", "Mint-Y-Aqua")]

    def _run(self, ctx: Ctx, args: list[str]):
        cmd = [sys.executable, "-I", str(HELPER)] + args
        if ctx.dry:
            # The helper's own dry run needs no root, and lists exactly what it would change.
            Ctx(dry=False, log=ctx._log).run(*cmd, "--dry-run")
            return
        if os.geteuid() != 0:
            # Installed from the .deb, the helper is root-owned and has its own polkit action
            # (matched on its path), so pkexec runs it directly and explains what it's for.
            cmd = ["pkexec"] + ([str(HELPER)] + args if PACKAGED else cmd)
        try:
            ctx.run(*cmd)
        except PartError as e:
            if "exit 126" in str(e) or "exit 127" in str(e):
                raise PartError("Not changed: the password prompt was cancelled or failed.") from None
            raise

    def enable(self, ctx: Ctx, opts: dict):
        ctx.heading("Login screen:")
        icons = (opts.get("icons") or "Mint-Y-Aqua").strip()
        self._run(ctx, ["--icons", icons])

    def disable(self, ctx: Ctx, opts: dict):
        ctx.heading("Login screen:")
        if not (_uses_lumen() or THEME_DST.exists() or WALL_DST.parent.exists()
                or Path(str(CONF) + ".lumen-hud-backup").exists() or Path(str(CONF) + ".lumen-hud-none").exists()):
            ctx.say("not installed")
            return
        self._run(ctx, ["--uninstall"])
