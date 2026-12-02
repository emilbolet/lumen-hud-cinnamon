"""The VS Code colour theme extension (also VSCodium and Code - Insiders)."""
import json
import re
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

from ..core import REPO, Ctx, PartError, State, Status, config_dir, home, tidy_config_dir, which
from . import Option, Part

SRC = REPO / "vscode"
EXT_ID = "lumen-hud.lumen-hud-theme"
THEME = "Lumen HUD"
KEY = re.compile(r'("workbench\.colorTheme"\s*:\s*)"((?:[^"\\]|\\.)*)"')
# command: (label, settings folder under ~/.config, extensions folder under ~)
EDITORS = {
    "code": ("VS Code", "Code", ".vscode"),
    "codium": ("VSCodium", "VSCodium", ".vscode-oss"),
    "code-insiders": ("Code - Insiders", "Code - Insiders", ".vscode-insiders"),
}


def settings_file(cmd) -> Path:
    return home() / ".config" / EDITORS[cmd][1] / "User" / "settings.json"


def prev_file() -> Path:
    return config_dir() / "vscode-previous-theme"


def installed_editors() -> list[str]:
    return [c for c in EDITORS if which(c)]


def ext_versions(cmd) -> list[str]:
    """Installed versions of the extension. extensions.json is the editor's own list:
    uninstalling leaves the folder behind until the editor next starts."""
    d = home() / EDITORS[cmd][2] / "extensions"
    try:
        entries = json.loads((d / "extensions.json").read_text())
        return sorted(e.get("version", "0") for e in entries
                      if e.get("identifier", {}).get("id", "").lower() == EXT_ID)
    except (OSError, ValueError, AttributeError):
        pass
    return sorted(p.name[len(EXT_ID) + 1:] for p in d.glob(EXT_ID + "-*") if p.is_dir()) if d.is_dir() else []


def color_theme(cmd) -> str | None:
    try:
        m = KEY.search(settings_file(cmd).read_text())
    except OSError:
        return None
    return m.group(2) if m else None


def _ver(v: str):
    return tuple(int(x) if x.isdigit() else 0 for x in re.split(r"[.-]", v)[:3])


class VSCode(Part):
    id = "vscode"
    title = "VS Code"
    summary = "Colour theme for the editor, syntax, diffs and the built-in terminal."
    icon = "text-editor-symbolic"
    group = "Terminal and editors"

    def available(self):
        return None if installed_editors() else "VS Code, VSCodium or Code - Insiders isn't installed"

    def status(self) -> Status:
        repo_ver = json.loads((SRC / "package.json").read_text())["version"]
        on, partial, old = [], [], False
        for cmd in installed_editors():
            vers = ext_versions(cmd)
            if vers and color_theme(cmd) == THEME:
                on.append(EDITORS[cmd][0])
                old |= max(_ver(v) for v in vers) < _ver(repo_ver)
            elif vers or color_theme(cmd) == THEME:
                partial.append(EDITORS[cmd][0])
        if on:
            if old:
                return Status(State.OUTDATED, f"On in {', '.join(on)}, but older than this copy of Lumen HUD")
            return Status(State.ON, f"On in {', '.join(on)}")
        if partial:
            return Status(State.PARTIAL, f"Installed in {', '.join(partial)} but not selected")
        return Status(State.OFF, "Off")

    def options(self):
        eds = installed_editors() or ["code"]
        return [Option("editor", "Editor", "choice", eds[0], choices=[(c, EDITORS[c][0]) for c in eds]),
                Option("apply", "Switch the editor to Lumen HUD (not just install it)", "bool", True)]

    def enable(self, ctx: Ctx, opts: dict):
        ctx.heading("VS Code theme:")
        cmd = opts.get("editor") or (installed_editors() or ["code"])[0]
        if cmd not in EDITORS or not which(cmd):
            raise PartError(f"{cmd} isn't installed")
        with tempfile.TemporaryDirectory() as tmp:
            vsix = Path(tmp) / "lumen-hud-theme.vsix"
            # make_vsix.py only reads the repo and writes the .vsix, so it runs even in a dry run.
            p = subprocess.run(["python3", "-I", str(SRC / "make_vsix.py"), str(vsix)], capture_output=True, text=True)
            if p.returncode != 0:
                raise PartError("couldn't build the .vsix: " + (p.stderr.strip().splitlines() or ["?"])[-1])
            ctx.run(which(cmd), "--install-extension", vsix, "--force", quiet=True)
        ctx.did("installed", "install", f"the Lumen HUD extension into {EDITORS[cmd][0]}")
        if not opts.get("apply", True):
            ctx.say("Pick it with Ctrl+K Ctrl+T -> Lumen HUD.")
            return
        s = settings_file(cmd)
        text = s.read_text() if s.exists() and s.read_text().strip() else "{}"
        if s.exists():
            ctx.backup(s, s.with_name(f"settings.json.bak-lumen-{datetime.now():%Y%m%d-%H%M%S}"))
        m = KEY.search(text)
        prev = m.group(2) if m else ""
        if prev != THEME and not prev_file().exists():
            # An empty file means "there was no colorTheme setting" (the editor's default theme).
            ctx.write_text(prev_file(), prev + ("\n" if prev else ""))
        # settings.json may contain comments, so edit the text instead of re-writing it as JSON.
        if m:
            text = text[:m.start()] + m.group(1) + '"Lumen HUD"' + text[m.end():]
        else:
            i = text.index("{") + 1
            line = '\n    "workbench.colorTheme": "Lumen HUD"'
            if text[i:].lstrip().startswith("}"):
                text = text[:i] + line + "\n" + text[i:].lstrip()
            else:
                text = text[:i] + line + "," + text[i:]
        ctx.write_text(s, text)
        ctx.did("switched", "switch", f"{EDITORS[cmd][0]} to Lumen HUD")

    def disable(self, ctx: Ctx, opts: dict):
        ctx.heading("VS Code theme:")
        try:
            prev = prev_file().read_text().splitlines()[0]
        except (OSError, IndexError):
            prev = ""
        found = False
        for cmd in EDITORS:
            s = settings_file(cmd)
            if color_theme(cmd) == THEME:
                found = True
                ctx.backup(s, s.with_name("settings.json.bak-lumen-uninstall"))
                text = s.read_text()
                if prev:
                    esc = prev.replace("\\", "\\\\").replace('"', '\\"')
                    text = KEY.sub(lambda m: m.group(1) + '"' + esc + '"', text, count=1)
                else:
                    # No theme was set before: drop the line, and a trailing comma it leaves dangling.
                    text = re.sub(r'\n?[ \t]*"workbench\.colorTheme"\s*:\s*"Lumen HUD"\s*,?', "", text, count=1)
                    text = re.sub(r",(\s*})", r"\1", text)
                ctx.write_text(s, text)
                ctx.did("switched", "switch", f"{EDITORS[cmd][0]} back to {prev or 'its default theme'}")
            if ext_versions(cmd) and which(cmd):
                found = True
                ctx.run(which(cmd), "--uninstall-extension", EXT_ID, quiet=True, check=False)
                ctx.did("uninstalled", "uninstall", f"the Lumen HUD extension from {EDITORS[cmd][0]}")
        if not found:
            ctx.say("Lumen HUD isn't installed in VS Code")
        ctx.remove(prev_file())
        tidy_config_dir(ctx)
