"""The pieces of Lumen HUD that can be switched on and off.

Each part says whether it can be used on this PC, what state it's in, and how to
switch it on (which also updates an out-of-date copy) and off.
"""
from dataclasses import dataclass, field

from ..core import Ctx, Status


@dataclass
class Option:
    """A setting shown under a part in the window, and a flag on the command line."""
    key: str
    label: str
    kind: str                  # "bool", "int", "choice" or "text"
    default: object = None
    choices: list = field(default_factory=list)   # for "choice": [(value, label)]
    minimum: int = 0
    maximum: int = 100
    when: str = "on"           # "on" or "off": which action it applies to
    help: str = ""


class Part:
    id = ""
    title = ""
    summary = ""
    icon = "applications-graphics-symbolic"
    group = "Desktop"
    # Text for a confirmation before switching on / off (None = don't ask).
    confirm_on: str | None = None
    confirm_off: str | None = None

    def available(self) -> str | None:
        """None if this part can be used here, otherwise the reason it can't."""
        return None

    def status(self) -> Status:
        raise NotImplementedError

    def options(self) -> list[Option]:
        return []

    def enable(self, ctx: Ctx, opts: dict):
        raise NotImplementedError

    def disable(self, ctx: Ctx, opts: dict):
        raise NotImplementedError


def all_parts() -> list[Part]:
    from .desktop import DesktopTheme
    from .xlets import LiveWallpaper, MonitorDesklet
    from .greeter import LoginScreen
    from .flatpak import FlatpakApps
    from .terminal import TerminalProfile
    from .prompt import Prompt
    from .claude import ClaudeCode
    from .vscode import VSCode
    return [DesktopTheme(), LiveWallpaper(), MonitorDesklet(), LoginScreen(), FlatpakApps(),
            TerminalProfile(), Prompt(), ClaudeCode(), VSCode()]


def by_id() -> dict[str, Part]:
    return {p.id: p for p in all_parts()}
