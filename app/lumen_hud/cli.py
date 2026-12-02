"""Command-line interface. With no command, the window opens."""
import argparse
import os
import sys

from . import __version__
from .core import Ctx, PartError, State, data_home, home
from .parts import all_parts

STATE_WORDS = {State.ON: "on", State.OUTDATED: "update", State.PARTIAL: "partly",
               State.OFF: "off", State.UNAVAILABLE: "n/a"}

EPILOG = """parts: desktop, live, desklet, greeter, flatpak, terminal, prompt, claude, vscode, or all

examples:
  lumen-hud                          open the window
  lumen-hud status                   what's on, off or out of date
  lumen-hud on desktop live          switch on (or update) the theme and the animated wallpaper
  lumen-hud on terminal --transparency 0
  lumen-hud off all --dry-run        show what removing everything would change
"""


def parse(argv):
    ap = argparse.ArgumentParser(prog="lumen-hud", description="Switch the parts of Lumen HUD on and off.",
                                 epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("gui", help="open the window (the default)")
    sub.add_parser("status", help="show the state of every part")

    on = sub.add_parser("on", help="switch parts on, or update them", epilog=EPILOG,
                        formatter_class=argparse.RawDescriptionHelpFormatter)
    on.add_argument("parts", nargs="+")
    on.add_argument("--dry-run", action="store_true", help="only show what would be done")
    on.add_argument("--yes", "-y", action="store_true", help="don't ask for confirmation")
    on.add_argument("--no-apply", dest="apply", action="store_false",
                    help="desktop, vscode: only install the files, don't switch to the theme")
    on.add_argument("--transparency", type=int, default=22, help="terminal: 0-100 (default 22, 0 = solid)")
    on.add_argument("--no-default", dest="default", action="store_false",
                    help="terminal: don't make Lumen HUD the default profile")
    on.add_argument("--icons", default="Mint-Y-Aqua", help="greeter: icon theme (default Mint-Y-Aqua)")
    on.add_argument("--editor", help="vscode: code, codium or code-insiders (default: the first installed)")

    off = sub.add_parser("off", help="switch parts off and remove them", epilog=EPILOG,
                         formatter_class=argparse.RawDescriptionHelpFormatter)
    off.add_argument("parts", nargs="+")
    off.add_argument("--dry-run", action="store_true", help="only show what would be done")
    off.add_argument("--yes", "-y", action="store_true", help="don't ask for confirmation")
    off.add_argument("--theme", default="", help="desktop: switch to this theme instead of the one used before")
    off.add_argument("--claude-theme", default="", help="claude: theme to go back to (default: the one before, else dark)")

    menu = sub.add_parser("menu-entry", help="add Lumen HUD to the application menu")
    menu.add_argument("--remove", action="store_true", help="take it out of the menu again")
    return ap.parse_args(argv)


def pick(names: list[str]):
    parts = all_parts()
    known = {p.id: p for p in parts}
    if "all" in names:
        return parts
    bad = [n for n in names if n not in known]
    if bad:
        sys.exit(f"Unknown part: {', '.join(bad)} (known: {', '.join(known)}, all)")
    return [p for p in parts if p.id in names]     # always in the standard order


def cmd_status():
    parts = all_parts()
    width = max(len(p.title) for p in parts)
    for p in parts:
        why = p.available()
        if why:
            word, detail = STATE_WORDS[State.UNAVAILABLE], why
        else:
            st = p.status()
            word, detail = STATE_WORDS[st.state], st.detail
        print(f"  {p.id:<9} {p.title:<{width}}  {word:<7} {detail}")
    return 0


def confirm(question: str) -> bool:
    if not sys.stdin.isatty():
        return True
    try:
        return input(question + " [y/N] ").strip().lower().startswith("y")
    except EOFError:
        return False


def cmd_switch(args, turn_on: bool):
    parts = pick(args.parts)
    opts = vars(args)
    ctx = Ctx(dry=args.dry_run)
    mode = "(dry run)" if args.dry_run else ""
    print(f"Lumen HUD: switching {'on' if turn_on else 'off'} {', '.join(p.id for p in parts)} {mode}".rstrip())
    if not args.dry_run and not args.yes:
        notes = [p.confirm_on if turn_on else p.confirm_off for p in parts]
        notes = [n for n in notes if n]
        if not turn_on and not notes:
            notes = ["This switches those parts off and removes them; your previous settings are put back."]
        if notes:
            for n in notes:
                print("  " + n)
            if not confirm("Continue?"):
                print("Cancelled.")
                return 0
    failed = []
    for p in parts:
        why = p.available()
        if why:
            print(f"{p.title}:\n  skipped: {why}")
            continue
        try:
            (p.enable if turn_on else p.disable)(ctx, opts)
        except PartError as e:
            print(f"  {e}")
            failed.append(p.id)
    if not turn_on:
        list_backups()
    print()
    if args.dry_run:
        print("Dry run finished; nothing was changed.")
    elif failed:
        print(f"Finished, but these parts didn't work: {', '.join(failed)}")
    elif not turn_on and len(parts) > 1:
        print("Done. Log out and back in to finish: the lock screen, the panel and open apps keep "
              "the old theme until then.")
    else:
        print("Done.")
    return 1 if failed else 0


def backups() -> list[str]:
    h = home()
    pats = [(h, ".bashrc.bak-lumen*"), (h / ".claude", "settings.json.bak-lumen*"),
            (h / ".claude" / "backups", "*lumen*"),
            (h / ".config" / "Code" / "User", "settings.json.bak-lumen*"),
            (h / ".config" / "VSCodium" / "User", "settings.json.bak-lumen*"),
            (data_home() / "flatpak" / "overrides", "lumen-hud-backup")]
    return [str(f) for d, pat in pats if d.is_dir() for f in sorted(d.glob(pat))]


def list_backups():
    b = backups()
    if b:
        print("\nBackups kept (delete them once you're happy):")
        for f in b:
            print("  " + f)


def main(argv=None):
    args = parse(sys.argv[1:] if argv is None else argv)
    if os.geteuid() == 0 and not os.environ.get("LUMEN_HUD_ALLOW_ROOT"):
        sys.exit("Run Lumen HUD as yourself, not with sudo: it changes your own settings, and asks for\n"
                 "the password itself for the login screen.")
    if args.cmd in (None, "gui"):
        from .gui import run
        return run()
    if args.cmd == "status":
        return cmd_status()
    if args.cmd == "menu-entry":
        from .launcher import install_menu_entry, remove_menu_entry
        print(remove_menu_entry() if args.remove else install_menu_entry())
        return 0
    return cmd_switch(args, args.cmd == "on")
