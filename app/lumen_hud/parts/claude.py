"""The Claude Code colour theme (custom:lumen-hud)."""
import re

from ..core import REPO, Ctx, State, Status, home, same_file, tilde, which
from . import Option, Part

SRC = REPO / "terminal" / "claude-code" / "lumen-hud.json"
THEME_ID = "custom:lumen-hud"
KEY = re.compile(r'("theme"\s*:\s*)"((?:[^"\\]|\\.)*)"')


def claude_dir():
    return home() / ".claude"


def settings():
    return claude_dir() / "settings.json"


def first_backup():
    return claude_dir() / "backups" / "settings.json.before-lumen-hud"


def current_theme(path) -> str | None:
    try:
        m = KEY.search(path.read_text())
    except OSError:
        return None
    return m.group(2) if m else None


def set_theme(text: str, theme: str) -> str:
    """Change just that one value so the rest of the file keeps its formatting."""
    value = '"' + theme.replace("\\", "\\\\").replace('"', '\\"') + '"'
    m = KEY.search(text)
    if m:
        return text[:m.start()] + m.group(1) + value + text[m.end():]
    if not text.strip():
        return '{\n  "theme": ' + value + "\n}\n"
    i = text.index("{") + 1
    if text[i:].lstrip().startswith("}"):
        return text[:i] + '\n  "theme": ' + value + "\n" + text[i:].lstrip()
    return text[:i] + '\n  "theme": ' + value + "," + text[i:]


class ClaudeCode(Part):
    id = "claude"
    title = "Claude Code"
    summary = "A matching colour theme for the Claude Code terminal app."
    icon = "accessories-text-editor-symbolic"
    group = "Terminal and editors"

    def available(self):
        if claude_dir().is_dir() or which("claude"):
            return None
        return "Claude Code isn't installed"

    def status(self) -> Status:
        on = current_theme(settings()) == THEME_ID
        theme_file = claude_dir() / "themes" / SRC.name
        if on and theme_file.is_file():
            if not same_file(SRC, theme_file):
                return Status(State.OUTDATED, "On, but older than this copy of Lumen HUD")
            return Status(State.ON, "On")
        if on:
            return Status(State.PARTIAL, f"Selected, but {tilde(theme_file)} is missing")
        if theme_file.is_file():
            return Status(State.PARTIAL, "Installed but not selected (/theme in Claude Code)")
        return Status(State.OFF, "Off")

    def options(self):
        return [Option("claude_theme", "Theme to go back to (empty: the one you had before, else dark)", "text", "",
                       when="off")]

    def enable(self, ctx: Ctx, opts: dict):
        ctx.heading("Claude Code theme:")
        ctx.copy_file(SRC, claude_dir() / "themes" / SRC.name)
        s = settings()
        if current_theme(s) == THEME_ID:
            ctx.say("Claude Code already uses it")
            return
        if s.exists() and not first_backup().exists():
            ctx.backup(s, first_backup())
        ctx.write_text(s, set_theme(s.read_text() if s.exists() else "", THEME_ID))
        ctx.did("switched", "switch", f"Claude Code to {THEME_ID} ({tilde(s)})")

    def disable(self, ctx: Ctx, opts: dict):
        ctx.heading("Claude Code theme:")
        back = (opts.get("claude_theme") or "").strip()
        if not back:
            back = current_theme(first_backup()) or ""
            if not back or back == THEME_ID:
                back = "dark"
        s = settings()
        if current_theme(s) == THEME_ID:
            ctx.backup(s, s.with_name("settings.json.bak-lumen-uninstall"))
            ctx.write_text(s, set_theme(s.read_text(), back))
            ctx.did("switched", "switch", f"Claude Code back to {back}")
        else:
            ctx.say("Claude Code isn't using the Lumen HUD theme")
        for name in ("lumen-hud.json", "lumen-hud-preview.sh"):
            ctx.remove(claude_dir() / "themes" / name)
