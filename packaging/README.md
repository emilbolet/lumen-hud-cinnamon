# Debian package

`make_deb.py` builds `lumen-hud_<version>_all.deb` with nothing but Python and `dpkg-deb`:

```bash
python3 packaging/make_deb.py          # writes dist/lumen-hud_<version>_all.deb
sudo apt install ./dist/lumen-hud_*_all.deb
```

## What's in it

The package keeps the repo's folder layout under `/usr/share/lumen-hud`, because the app finds its files relative to itself (`REPO` in `app/lumen_hud/core.py`). Only what the app reads at run time goes in: the code, the built theme, the wallpaper PNG, the extension, the desklet, and the terminal, oh-my-posh, Claude Code and VS Code themes. Build sources, previews and the old shell scripts stay out.

| Path | |
|---|---|
| `/usr/bin/lumen-hud` | symlink to `/usr/share/lumen-hud/app/lumen-hud` |
| `/usr/share/applications/lumen-hud.desktop` | menu entry (`lumen-hud.desktop` here) |
| `/usr/share/icons/hicolor/scalable/apps/lumen-hud.svg` | icon |
| `/usr/share/polkit-1/actions/io.github.emilbolet.lumen-hud.policy` | the password prompt for the login screen; pkexec runs `greeter_root.py` directly and matches it by path |
| `/usr/share/man/man1/lumen-hud.1.gz` | man page (`lumen-hud.1` here) |
| `/usr/share/doc/lumen-hud/` | `copyright`, `changelog.gz` |
| `DEBIAN/prerm` | on removal, restores the login screen (`greeter_root.py --uninstall`) |

Running from `/usr/share/lumen-hud` sets `core.PACKAGED`. The app then leaves the menu entry to the package and runs the login-screen helper through its polkit action.

The app switches parts on **per user**, in each user's home folder and settings. dpkg can't reach those, so removing the package leaves them in place: run `lumen-hud off all` first. The login screen is system-wide, so `prerm` puts it back.

## Releasing

The GitHub Actions workflow (`.github/workflows/deb.yml`) builds the package on every push and pull request, lints it with lintian (report only), installs it on Ubuntu 24.04, runs `lumen-hud status` and a dry run, removes it, and uploads the `.deb` as a build artifact.

To publish a release:

1. Bump `__version__` in `app/lumen_hud/__init__.py` in a pull request and merge it.
2. Tag the merge commit and push the tag:
   ```bash
   git checkout main && git pull
   git tag v1.0.1 && git push origin v1.0.1
   ```
3. The workflow checks that the tag matches `__version__`, builds the `.deb` and creates the GitHub release with it attached and notes generated from the merged pull requests.

## Testing without installing

Extract the package and lay it over `/usr/share` in a private mount namespace, with a throwaway `HOME`:

```bash
dpkg-deb -x dist/lumen-hud_*_all.deb /tmp/x
unshare -rm sh -c 'mount -t overlay overlay -o lowerdir=/tmp/x/usr/share:/usr/share /usr/share &&
  env -i HOME=/tmp/h PATH=/usr/bin:/bin LUMEN_HUD_ALLOW_ROOT=1 dbus-run-session -- /usr/share/lumen-hud/app/lumen-hud status'
```

To try `prerm` or the login-screen helper as well, bind-mount scratch folders over `/etc/lightdm`, `/usr/share/themes` and `/usr/share/backgrounds` (an overlay can't copy up the real root-owned folders).
