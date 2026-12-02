#!/usr/bin/env python3
"""Themes the login screen (LightDM Slick Greeter) with Lumen HUD. Runs as root.

The login screen runs as the "lightdm" user before anyone logs in, so it can't
read your home folder: this installs system-wide. The Lumen HUD app starts it
with pkexec; desktop-theme/install-greeter.sh starts it under sudo. It imports
nothing from the app, so it can run with "python3 -I".

Usage: greeter_root.py [options]
  --dry-run      only show what would be done; change nothing (no root needed)
  --uninstall    put the login screen back the way it was and remove the
                 system-wide copies of the theme and wallpaper
  --icons NAME   icon theme for the login screen (default: Mint-Y-Aqua)

Install:
  - copies Lumen-HUD to /usr/share/themes/Lumen-HUD (replacing an older copy)
  - copies the wallpaper to /usr/share/backgrounds/lumen-hud/
  - backs up /etc/lightdm/slick-greeter.conf once, to
    slick-greeter.conf.lumen-hud-backup (or notes that there was none),
    then sets theme-name, icon-theme-name, background, background-color,
    draw-grid=false and draw-user-backgrounds=false in its [Greeter] section.
    Other settings in that file are kept.
Mint's "Login Window" settings app edits the same file, so you can still
change things there afterwards. Re-run after rebuilding the theme to update
the system copy.
"""
import os
import shlex
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DESKTOP = HERE.parents[1] / "desktop-theme"
THEME_SRC = DESKTOP / "Lumen-HUD"
WALL_SRC = DESKTOP / "wallpaper" / "lumen-hud-wallpaper.png"
THEME_DST = Path("/usr/share/themes/Lumen-HUD")
WALL_DIR = Path("/usr/share/backgrounds/lumen-hud")
WALL_DST = WALL_DIR / "lumen-hud-wallpaper.png"
CONF = Path("/etc/lightdm/slick-greeter.conf")
BACKUP = Path(str(CONF) + ".lumen-hud-backup")
NONE_MARK = Path(str(CONF) + ".lumen-hud-none")   # "there was no slick-greeter.conf before"

DRY = False


def say(msg):
    print("  " + msg, flush=True)


def act(desc, fn, *args):
    if DRY:
        say("[dry-run] " + desc)
    else:
        fn(*args)


def set_keys(path: Path, pairs: list[tuple[str, str]]):
    """Set keys in the [Greeter] section, keeping every other line as it is."""
    if DRY:
        say(f"[dry-run] set in {path} [Greeter]: " + " ".join(f"{k}={v}" for k, v in pairs))
        return
    lines = path.read_text().splitlines() if path.exists() else []
    start = next((i for i, l in enumerate(lines) if l.strip() == "[Greeter]"), None)
    if start is None:
        if lines and lines[-1].strip():
            lines.append("")
        lines.append("[Greeter]")
        start = len(lines) - 1
    end = next((i for i in range(start + 1, len(lines)) if lines[i].strip().startswith("[")), len(lines))
    while end > start + 1 and not lines[end - 1].strip():   # add new keys before trailing blank lines
        end -= 1
    for key, value in pairs:
        hit = next((i for i in range(start + 1, end)
                    if lines[i].split("=", 1)[0].strip() == key and not lines[i].lstrip().startswith("#")), None)
        if hit is None:
            lines.insert(end, f"{key}={value}")
            end += 1
        else:
            lines[hit] = f"{key}={value}"
    path.write_text("\n".join(lines) + "\n")
    path.chmod(0o644)


def chmod_tree(root: Path):
    """u=rwX,go=rX"""
    for dirpath, dirnames, filenames in os.walk(root):
        os.chmod(dirpath, 0o755)
        for f in filenames:
            p = os.path.join(dirpath, f)
            if not os.path.islink(p):
                mode = os.stat(p).st_mode
                os.chmod(p, 0o755 if mode & 0o111 else 0o644)


def uses_lumen(conf: Path) -> bool:
    return conf.is_file() and any(l.startswith("theme-name=Lumen-HUD") for l in conf.read_text().splitlines())


def uninstall():
    print("Removing the Lumen HUD login screen" + ("  (dry run)" if DRY else ""), flush=True)
    if BACKUP.is_file():
        say(f"Restoring {CONF} from {BACKUP}")
        act(f"mv -f {BACKUP} {CONF}", os.replace, BACKUP, CONF)
    elif NONE_MARK.is_file():
        say(f"There was no {CONF} before; removing it")
        act(f"rm -f {CONF} {NONE_MARK}", lambda: [p.unlink(missing_ok=True) for p in (CONF, NONE_MARK)])
    elif uses_lumen(CONF):
        say(f"No backup found; resetting the Lumen HUD keys in {CONF} to Mint's defaults")
        set_keys(CONF, [("theme-name", "Mint-Y-Dark-Aqua"), ("icon-theme-name", "Mint-Y-Aqua"),
                        ("background", "/usr/share/backgrounds/linuxmint/default_background.jpg"),
                        ("background-color", "#000000")])
    else:
        say(f"{CONF} doesn't use Lumen HUD; leaving it alone")
    for d in (THEME_DST, WALL_DIR):
        if d.is_dir():
            say(f"Removing {d}")
            act(f"rm -rf {d}", shutil.rmtree, d)
    print("Dry run finished; nothing was changed." if DRY else
          "Done. The change shows the next time the login screen starts (log out, or restart).")


def install(icons: str):
    print("Installing the Lumen HUD login screen" + ("  (dry run)" if DRY else ""), flush=True)
    if not (THEME_SRC / "gtk-3.0" / "gtk.css").is_file():
        sys.exit(f"  Theme not found at {THEME_SRC}")
    if not WALL_SRC.is_file():
        sys.exit(f"  Wallpaper not found at {WALL_SRC}")
    if "window.background.lightdm box > widget.lightdm" not in (THEME_SRC / "gtk-3.0" / "gtk.css").read_text():
        say("Note: this copy of the theme has no login-screen styling; it will still work, with Mint-Y's look.")
    if not Path("/usr/share/icons", icons).is_dir():
        say(f"Note: icon theme {icons} isn't installed; the login screen will fall back to another.")

    say(f"Copying the theme to {THEME_DST}")

    def copy_theme():
        if THEME_DST.exists():
            shutil.rmtree(THEME_DST)
        shutil.copytree(THEME_SRC, THEME_DST, symlinks=True)
        chmod_tree(THEME_DST)
    act(f"cp -r {THEME_SRC} {THEME_DST}", copy_theme)

    say(f"Copying the wallpaper to {WALL_DST}")

    def copy_wall():
        WALL_DIR.mkdir(parents=True, exist_ok=True)
        WALL_DIR.chmod(0o755)
        shutil.copyfile(WALL_SRC, WALL_DST)
        WALL_DST.chmod(0o644)
    act(f"install -m 644 {WALL_SRC} {WALL_DST}", copy_wall)

    if not BACKUP.exists() and not NONE_MARK.exists():
        if CONF.is_file():
            say(f"Backing up {CONF} to {BACKUP}")
            act(f"cp -p {CONF} {BACKUP}", shutil.copy2, CONF, BACKUP)
        else:
            say(f"No {CONF} yet; noting that so --uninstall removes it again")
            act(f"touch {NONE_MARK}", NONE_MARK.touch)

    say(f"Setting the login screen options in {CONF}")
    set_keys(CONF, [("theme-name", "Lumen-HUD"), ("icon-theme-name", icons), ("background", str(WALL_DST)),
                    ("background-color", "#060d14"), ("draw-grid", "false"), ("draw-user-backgrounds", "false")])
    print("Dry run finished; nothing was changed." if DRY else
          "Done. The new login screen shows the next time it starts (log out, or restart).")


def main(argv):
    global DRY
    uninstall_mode, icons = False, "Mint-Y-Aqua"
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--dry-run":
            DRY = True
        elif a == "--uninstall":
            uninstall_mode = True
        elif a == "--icons":
            icons = args.pop(0) if args else ""
        elif a in ("-h", "--help"):
            print(__doc__.split("Usage:", 1)[1].split("\n", 1)[1])
            return 0
        else:
            print(f"Unknown option: {a} (see --help)")
            return 1
    if not icons or "/" in icons or icons.startswith("."):
        print("--icons needs an icon theme name")
        return 1
    if not DRY and os.geteuid() != 0:
        name = os.environ.get("LUMEN_HUD_SCRIPT_NAME") or sys.argv[0]
        print("This changes system files. Run it with sudo:  sudo " + shlex.join([name] + argv))
        return 1
    os.umask(0o022)
    try:
        uninstall() if uninstall_mode else install(icons)
    except OSError as e:
        print(f"  Failed: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
