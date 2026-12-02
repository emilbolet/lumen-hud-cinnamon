#!/usr/bin/env python3
"""Builds lumen-hud_<version>_all.deb from this repo, with nothing but Python and dpkg-deb.

Usage: python3 packaging/make_deb.py [OUT_DIR]   (default: ./dist)

The package keeps the repo's folder layout under /usr/share/lumen-hud, because the app
finds its files relative to itself (core.REPO). Only what the app reads at run time goes
in: the built theme, wallpaper PNG, extension, desklet, terminal/Claude/VS Code themes.
The version comes from app/lumen_hud/__init__.py.
"""
import gzip
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from email.utils import formatdate
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
NAME = "lumen-hud"
PREFIX = Path("usr/share") / NAME
MAINTAINER = "Emil Bolet <12206233+emilbolet@users.noreply.github.com>"
HOMEPAGE = "https://github.com/emilbolet/lumen-hud-cinnamon"

# (source in the repo, destination under /usr/share/lumen-hud)
TREES = ["app/lumen_hud",
         "desktop-theme/Lumen-HUD",
         "desktop-theme/live-wallpaper/lumen-hud-live@lumen",
         "desktop-theme/desklet/lumen-hud-monitor@lumen",
         "vscode/themes", "vscode/images"]
FILES = ["app/lumen-hud", "app/lumen-hud.svg",
         "desktop-theme/wallpaper/lumen-hud-wallpaper.png",
         "terminal/claude-code/lumen-hud.json",
         "terminal/oh-my-posh/lumen-hud.omp.json",
         "vscode/make_vsix.py", "vscode/package.json", "vscode/README.md"]
EXECUTABLE = {"app/lumen-hud": "#!/usr/bin/python3",
              "app/lumen_hud/greeter_root.py": "#!/usr/bin/python3 -I"}   # pkexec runs it directly

CONTROL = """Package: {name}
Version: {version}
Architecture: all
Maintainer: {maintainer}
Installed-Size: {size}
Depends: python3, python3-gi, gir1.2-gtk-3.0, libglib2.0-bin, pkexec | policykit-1
Recommends: cinnamon, mint-y-icons
Suggests: slick-greeter, gnome-terminal
Section: x11
Priority: optional
Homepage: {homepage}
Description: dark holographic-HUD look for Linux Mint Cinnamon
 Lumen HUD is a dark theme with deep navy surfaces, cyan glowing edges and
 thin lines. This package installs the Lumen HUD app, which switches each
 part on and off for the user who runs it: the GTK/Cinnamon theme and
 wallpaper, an animated wallpaper extension, a system-monitor desklet, the
 login and lock screens, a GNOME Terminal profile, an oh-my-posh prompt and
 colour themes for VS Code and Claude Code.
 .
 Run "lumen-hud off all" as yourself before removing the package, because
 package scripts can't undo settings in your home folder.
"""


def version() -> str:
    m = re.search(r'__version__\s*=\s*"([^"]+)"', (REPO / "app/lumen_hud/__init__.py").read_text())
    if not m:
        sys.exit("No __version__ in app/lumen_hud/__init__.py")
    return m.group(1)


def ignore(_dir, names):
    return [n for n in names if n == "__pycache__" or n.endswith((".pyc", "~"))]


def put(src: Path, dst: Path, mode=0o644):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    dst.chmod(mode)


def build(out_dir: Path) -> Path:
    ver = version()
    epoch = int(os.environ.get("SOURCE_DATE_EPOCH") or time.time())
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "root"
        share = root / PREFIX
        for t in TREES:
            shutil.copytree(REPO / t, share / t, ignore=ignore)
        for f in FILES:
            put(REPO / f, share / f)
        # make_vsix.py packs ../LICENSE; point it at the system copy of the GPL.
        (share / "LICENSE").symlink_to("../common-licenses/GPL-3")

        for rel, shebang in EXECUTABLE.items():
            p = share / rel
            lines = p.read_text().split("\n")
            if not lines[0].startswith("#!"):
                sys.exit(f"{rel} has no #! line")
            p.write_text("\n".join([shebang] + lines[1:]))
        # Normalise permissions: the repo's file modes depend on the checkout.
        for p in sorted(share.rglob("*")):
            if p.is_symlink():
                continue
            p.chmod(0o755 if p.is_dir() else 0o644)
        for rel in EXECUTABLE:
            (share / rel).chmod(0o755)

        (root / "usr/bin").mkdir(parents=True)
        (root / "usr/bin" / NAME).symlink_to(f"../share/{NAME}/app/lumen-hud")
        put(HERE / "lumen-hud.desktop", root / "usr/share/applications/lumen-hud.desktop")
        put(REPO / "app/lumen-hud.svg", root / "usr/share/icons/hicolor/scalable/apps/lumen-hud.svg")
        put(HERE / "io.github.emilbolet.lumen-hud.policy",
            root / "usr/share/polkit-1/actions/io.github.emilbolet.lumen-hud.policy")

        man = root / "usr/share/man/man1" / f"{NAME}.1.gz"
        man.parent.mkdir(parents=True)
        with open(man, "wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as z:
                z.write((HERE / "lumen-hud.1").read_bytes())
        man.chmod(0o644)

        doc = root / "usr/share/doc" / NAME
        put(HERE / "copyright", doc / "copyright")
        changelog = (f"{NAME} ({ver}) unstable; urgency=medium\n\n"
                     f"  * Release {ver}. See {HOMEPAGE}/releases\n\n"
                     f" -- {MAINTAINER}  {formatdate(epoch)}\n")
        with open(doc / "changelog.gz", "wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as z:
                z.write(changelog.encode())
        (doc / "changelog.gz").chmod(0o644)

        for d in [root] + [p for p in root.rglob("*") if p.is_dir() and not p.is_symlink()]:
            d.chmod(0o755)

        debian = root / "DEBIAN"
        debian.mkdir()
        sums = []
        for p in sorted(root.rglob("*")):
            if p.is_file() and not p.is_symlink() and debian not in p.parents:
                sums.append(f"{hashlib.md5(p.read_bytes()).hexdigest()}  {p.relative_to(root)}\n")
        (debian / "md5sums").write_text("".join(sums))
        size_kb = sum((p.lstat().st_size + 1023) // 1024 for p in root.rglob("*")
                      if debian not in p.parents and not p.is_dir())
        (debian / "control").write_text(CONTROL.format(name=NAME, version=ver, maintainer=MAINTAINER,
                                                       size=size_kb, homepage=HOMEPAGE))
        put(HERE / "prerm", debian / "prerm", 0o755)
        for p in (debian / "md5sums", debian / "control"):
            p.chmod(0o644)

        for p in [root] + list(root.rglob("*")):
            os.utime(p, (epoch, epoch), follow_symlinks=False)

        out_dir.mkdir(parents=True, exist_ok=True)
        deb = out_dir / f"{NAME}_{ver}_all.deb"
        env = dict(os.environ, SOURCE_DATE_EPOCH=str(epoch))
        subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", str(root), str(deb)],
                       check=True, env=env, stdout=subprocess.DEVNULL)
    return deb


if __name__ == "__main__":
    print(build(Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "dist"))
