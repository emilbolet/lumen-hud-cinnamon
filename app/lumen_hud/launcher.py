"""The application-menu entry (~/.local/share/applications/lumen-hud.desktop)."""
from .core import PACKAGED, REPO, data_home, tilde

APP = REPO / "app"


def entry_path():
    return data_home() / "applications" / "lumen-hud.desktop"


def install_menu_entry() -> str:
    if PACKAGED:
        return "Lumen HUD is already in the application menu (the package installed it)."
    text = f"""[Desktop Entry]
Type=Application
Name=Lumen HUD
GenericName=Theme settings
Comment=Switch the parts of the Lumen HUD theme on and off
Exec="{APP / 'lumen-hud'}"
Icon={APP / 'lumen-hud.svg'}
Terminal=false
Categories=Settings;DesktopSettings;GTK;
Keywords=theme;hud;wallpaper;desklet;login;terminal;
StartupNotify=true
StartupWMClass=lumen-hud
"""
    p = entry_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return f"Added Lumen HUD to the application menu ({tilde(p)})."


def remove_menu_entry() -> str:
    p = entry_path()
    if p.exists():
        p.unlink()
        return f"Removed {tilde(p)}."
    return "Lumen HUD isn't in the application menu."


def has_menu_entry() -> bool:
    return entry_path().exists()
