"""The Lumen HUD window: one row per part, with a switch, its state and its options."""
import threading
import traceback
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from . import __version__  # noqa: E402
from .core import PACKAGED, REPO, WALLPAPER_SRC, Ctx, PartError, State, Status  # noqa: E402
from .launcher import has_menu_entry, install_menu_entry, remove_menu_entry  # noqa: E402
from .parts import Option, Part, all_parts  # noqa: E402

APP_ID = "lumen.hud.Control"
ICON = REPO / "app" / "lumen-hud.svg"

CSS = """
.lh-banner {
  background-image: linear-gradient(to bottom, alpha(#060d14, 0.15), alpha(#060d14, 0.85)), url("%(wall)s");
  background-size: cover; background-position: 50%% 45%%;
  border-bottom: 1px solid alpha(#00c8f0, 0.45);
  padding: 22px 24px 16px 24px;
}
.lh-banner-title { color: #e6f9ff; font-size: 22px; font-weight: bold; letter-spacing: 6px;
                   text-shadow: 0 0 10px alpha(#00c8f0, 0.8); }
.lh-banner-sub { color: #9fd6e6; letter-spacing: 1px; }
.lh-section { font-size: 11px; font-weight: bold; letter-spacing: 3px; opacity: 0.75; margin: 6px 4px 0 4px; }
.lh-list row { padding: 0; }
.lh-title { font-weight: bold; }
.lh-summary { opacity: 0.72; }
.lh-status { font-size: 0.9em; }
.lh-on { color: @success_color; }
.lh-outdated, .lh-partial { color: @warning_color; }
.lh-off { opacity: 0.65; }
.lh-unavailable { opacity: 0.55; font-style: italic; }
.lh-options { margin: 0 0 12px 0; }
.lh-option-note { font-size: 0.9em; opacity: 0.7; }
.lh-log { font-family: monospace; font-size: 0.9em; }
.lh-footer { padding: 4px 10px; }
"""

STATE_CLASS = {State.ON: "lh-on", State.OUTDATED: "lh-outdated", State.PARTIAL: "lh-partial",
               State.OFF: "lh-off", State.UNAVAILABLE: "lh-unavailable"}


def dialog(parent, kind, title, text, ok_label=None) -> bool:
    buttons = Gtk.ButtonsType.NONE if ok_label else Gtk.ButtonsType.CLOSE
    d = Gtk.MessageDialog(transient_for=parent, modal=True, message_type=kind, buttons=buttons, text=title)
    d.format_secondary_text(text)
    if ok_label:
        d.add_button("Cancel", Gtk.ResponseType.CANCEL)
        b = d.add_button(ok_label, Gtk.ResponseType.OK)
        b.get_style_context().add_class("destructive-action" if kind == Gtk.MessageType.WARNING
                                        else "suggested-action")
        d.set_default_response(Gtk.ResponseType.CANCEL)
    r = d.run()
    d.destroy()
    return r == Gtk.ResponseType.OK


class PartRow(Gtk.ListBoxRow):
    def __init__(self, win: "Window", part: Part):
        super().__init__(activatable=False, selectable=False)
        self.win, self.part = win, part
        self.status = Status(State.OFF)
        self.unavailable: str | None = None
        self._syncing = False
        self.opt_widgets: dict[str, tuple[Option, Gtk.Widget]] = {}

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        top = Gtk.Box(spacing=14, margin=12, margin_start=14)
        outer.pack_start(top, False, False, 0)

        img = Gtk.Image.new_from_icon_name(part.icon, Gtk.IconSize.DND)
        img.set_valign(Gtk.Align.START)
        img.set_margin_top(2)
        top.pack_start(img, False, False, 0)

        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True)
        title = Gtk.Label(label=part.title, xalign=0)
        title.get_style_context().add_class("lh-title")
        summary = Gtk.Label(label=part.summary, xalign=0, wrap=True, max_width_chars=60)
        summary.get_style_context().add_class("lh-summary")
        self.state_label = Gtk.Label(label="…", xalign=0, wrap=True, max_width_chars=60)
        self.state_label.get_style_context().add_class("lh-status")
        for w in (title, summary, self.state_label):
            text.pack_start(w, False, False, 0)
        top.pack_start(text, True, True, 0)

        self.update_btn = Gtk.Button(label="Update", valign=Gtk.Align.CENTER, no_show_all=True)
        self.update_btn.get_style_context().add_class("suggested-action")
        self.update_btn.set_tooltip_text("Replace the older installed copy with this version")
        self.update_btn.connect("clicked", lambda *_: self.win.switch(self, True))
        top.pack_start(self.update_btn, False, False, 0)

        opts = part.options()
        self.opt_btn = Gtk.ToggleButton(valign=Gtk.Align.CENTER, no_show_all=not opts)
        self.opt_btn.add(Gtk.Image.new_from_icon_name("emblem-system-symbolic", Gtk.IconSize.BUTTON))
        self.opt_btn.set_tooltip_text("Options")
        self.opt_btn.get_style_context().add_class("flat")
        top.pack_start(self.opt_btn, False, False, 0)

        self.switch = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.switch.connect("state-set", self._on_state_set)
        top.pack_start(self.switch, False, False, 0)

        if opts:
            self.revealer = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN)
            self.revealer.add(self._build_options(opts))
            self.opt_btn.connect("toggled", lambda b: self.revealer.set_reveal_child(b.get_active()))
            outer.pack_start(self.revealer, False, False, 0)
        self.add(outer)

    def _build_options(self, opts: list[Option]) -> Gtk.Widget:
        grid = Gtk.Grid(column_spacing=12, row_spacing=8, margin_start=14 + 32 + 14, margin_end=14)
        grid.get_style_context().add_class("lh-options")
        row = 0
        for when, heading in (("on", None), ("off", "When switching off:")):
            group = [o for o in opts if o.when == when]
            if not group:
                continue
            if heading:
                lab = Gtk.Label(label=heading, xalign=0)
                lab.get_style_context().add_class("lh-option-note")
                grid.attach(lab, 0, row, 2, 1)
                row += 1
            for o in group:
                if o.kind == "bool":
                    w = Gtk.CheckButton(label=o.label, active=bool(o.default))
                    grid.attach(w, 0, row, 2, 1)
                else:
                    grid.attach(Gtk.Label(label=o.label, xalign=0), 0, row, 1, 1)
                    if o.kind == "int":
                        w = Gtk.SpinButton.new_with_range(o.minimum, o.maximum, 1)
                        w.set_value(int(o.default or 0))
                    elif o.kind == "choice":
                        w = Gtk.ComboBoxText()
                        for value, label in o.choices:
                            w.append(value, label)
                        w.set_active_id(o.default)
                    else:
                        w = Gtk.Entry(text=str(o.default or ""), placeholder_text=o.help, hexpand=True)
                    w.set_halign(Gtk.Align.START if o.kind != "text" else Gtk.Align.FILL)
                    grid.attach(w, 1, row, 1, 1)
                self.opt_widgets[o.key] = (o, w)
                row += 1
        self.apply_btn = Gtk.Button(label="Apply these options", halign=Gtk.Align.START, no_show_all=True)
        self.apply_btn.set_tooltip_text("Switch it on again with these options")
        self.apply_btn.connect("clicked", lambda *_: self.win.switch(self, True))
        if any(o.when == "on" for o in opts):
            grid.attach(self.apply_btn, 0, row, 2, 1)
        return grid

    def values(self) -> dict:
        out = {}
        for key, (o, w) in self.opt_widgets.items():
            if o.kind == "bool":
                out[key] = w.get_active()
            elif o.kind == "int":
                out[key] = int(w.get_value())
            elif o.kind == "choice":
                out[key] = w.get_active_id()
            else:
                out[key] = w.get_text()
        return out

    def show_status(self, unavailable: str | None, status: Status):
        self.unavailable, self.status = unavailable, status
        ctx = self.state_label.get_style_context()
        for c in STATE_CLASS.values():
            ctx.remove_class(c)
        if unavailable:
            ctx.add_class(STATE_CLASS[State.UNAVAILABLE])
            self.state_label.set_text(unavailable)
        else:
            ctx.add_class(STATE_CLASS[status.state])
            self.state_label.set_text(status.detail)
        self.update_btn.set_visible(not unavailable and status.state == State.OUTDATED)
        if hasattr(self, "apply_btn"):
            self.apply_btn.set_visible(status.is_on)
        self.sync_switch()
        self.set_busy(False)

    def sync_switch(self):
        self._syncing = True
        on = self.status.is_on and not self.unavailable
        self.switch.set_active(on)
        self.switch.set_state(on)
        self._syncing = False

    def set_busy(self, busy: bool):
        usable = not busy and not self.unavailable
        for w in (self.switch, self.update_btn, self.opt_btn):
            w.set_sensitive(usable)
        if hasattr(self, "apply_btn"):
            self.apply_btn.set_sensitive(usable)

    def _on_state_set(self, switch, want):
        if self._syncing:
            return False
        self.win.switch(self, want)
        return True        # the state is set once the work is done


class Window(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Lumen HUD")
        self.set_default_size(760, 820)
        if ICON.exists():
            self.set_icon_from_file(str(ICON))
        self.busy = False
        self.dry = False

        hb = Gtk.HeaderBar(show_close_button=True)
        # A plain label: the theme's letter-spaced header title gets cut short by GtkHeaderBar.
        hb_title = Gtk.Label(label="Lumen HUD")
        hb_title.get_style_context().add_class("title")
        hb.set_custom_title(hb_title)
        self.set_titlebar(hb)
        refresh = Gtk.Button.new_from_icon_name("view-refresh-symbolic", Gtk.IconSize.BUTTON)
        refresh.set_tooltip_text("Check again")
        refresh.connect("clicked", lambda *_: self.refresh())
        hb.pack_start(refresh)
        self.refresh_btn = refresh
        hb.pack_end(self._build_menu())

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(root)

        banner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        banner.get_style_context().add_class("lh-banner")
        t = Gtk.Label(label="LUMEN HUD", xalign=0)
        t.get_style_context().add_class("lh-banner-title")
        self.banner_sub = Gtk.Label(label="Checking what's installed…", xalign=0)
        self.banner_sub.get_style_context().add_class("lh-banner-sub")
        banner.pack_start(t, False, False, 0)
        banner.pack_start(self.banner_sub, False, False, 0)
        root.pack_start(banner, False, False, 0)

        self.infobar = Gtk.InfoBar(show_close_button=True, no_show_all=True)
        self.info_label = Gtk.Label(xalign=0, wrap=True)
        self.infobar.get_content_area().add(self.info_label)
        self.info_label.show()
        self.infobar.connect("response", lambda bar, *_: bar.hide())
        root.pack_start(self.infobar, False, False, 0)

        self.dry_bar = Gtk.InfoBar(message_type=Gtk.MessageType.INFO, no_show_all=True)
        lab = Gtk.Label(label="Preview mode: nothing is changed. The log shows what would be done.", xalign=0)
        lab.show()
        self.dry_bar.get_content_area().add(lab)
        root.pack_start(self.dry_bar, False, False, 0)

        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=18, margin_top=14)
        scroll.add(body)
        root.pack_start(scroll, True, True, 0)

        self.rows: list[PartRow] = []
        groups: dict[str, Gtk.ListBox] = {}
        for part in all_parts():
            if part.group not in groups:
                head = Gtk.Label(label=part.group.upper(), xalign=0)
                head.get_style_context().add_class("lh-section")
                body.pack_start(head, False, False, 0)
                lb = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
                lb.get_style_context().add_class("frame")
                lb.get_style_context().add_class("lh-list")
                lb.set_header_func(self._separator)
                body.pack_start(lb, False, False, 0)
                groups[part.group] = lb
            row = PartRow(self, part)
            groups[part.group].add(row)
            self.rows.append(row)

        # Footer: progress and the log.
        root.pack_start(Gtk.Separator(), False, False, 0)
        foot = Gtk.Box(spacing=8)
        foot.get_style_context().add_class("lh-footer")
        self.spinner = Gtk.Spinner()
        self.foot_label = Gtk.Label(xalign=0, ellipsize=3)   # Pango.EllipsizeMode.END
        self.log_btn = Gtk.ToggleButton(label="Log")
        self.log_btn.get_style_context().add_class("flat")
        foot.pack_start(self.spinner, False, False, 0)
        foot.pack_start(self.foot_label, True, True, 0)
        foot.pack_end(self.log_btn, False, False, 0)
        root.pack_start(foot, False, False, 0)

        self.log_view = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR,
                                     left_margin=10, right_margin=10, top_margin=6, bottom_margin=6)
        self.log_view.get_style_context().add_class("lh-log")
        log_scroll = Gtk.ScrolledWindow(min_content_height=200)
        log_scroll.add(self.log_view)
        self.log_rev = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_UP)
        self.log_rev.add(log_scroll)
        self.log_btn.connect("toggled", lambda b: self.log_rev.set_reveal_child(b.get_active()))
        root.pack_start(self.log_rev, False, False, 0)

        self.show_all()
        self.refresh()

    @staticmethod
    def _separator(row, before):
        if before and not row.get_header():
            row.set_header(Gtk.Separator())

    def _build_menu(self) -> Gtk.MenuButton:
        pop = Gtk.Popover()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin=10, spacing=2)
        self.dry_check = Gtk.CheckButton(label="Preview only (dry run)")
        self.dry_check.connect("toggled", self._on_dry)
        box.pack_start(self.dry_check, False, False, 4)
        box.pack_start(Gtk.Separator(), False, False, 4)
        self.menu_entry_btn = Gtk.ModelButton(text="")
        self.menu_entry_btn.connect("clicked", self._on_menu_entry)
        self._label_menu_entry()
        remove_all = Gtk.ModelButton(text="Remove everything…")
        remove_all.connect("clicked", lambda *_: self.remove_all())
        about = Gtk.ModelButton(text="About Lumen HUD")
        about.connect("clicked", lambda *_: self.about())
        for b in (self.menu_entry_btn, remove_all, about):
            box.pack_start(b, False, False, 0)
        box.show_all()
        # The package installs its own menu entry; offer only to remove an old personal one.
        self.menu_entry_btn.set_no_show_all(True)
        self.menu_entry_btn.set_visible(not PACKAGED or has_menu_entry())
        pop.add(box)
        mb = Gtk.MenuButton(popover=pop)
        mb.add(Gtk.Image.new_from_icon_name("open-menu-symbolic", Gtk.IconSize.BUTTON))
        self.menu_btn = mb
        return mb

    def _label_menu_entry(self):
        self.menu_entry_btn.set_property(
            "text", "Remove from the application menu" if has_menu_entry() else "Add to the application menu")

    def _on_menu_entry(self, *_):
        msg = remove_menu_entry() if has_menu_entry() else install_menu_entry()
        self._label_menu_entry()
        self.menu_entry_btn.set_visible(not PACKAGED or has_menu_entry())
        self.log(msg)
        self.foot_label.set_text(msg)

    def _on_dry(self, check):
        self.dry = check.get_active()
        self.dry_bar.set_visible(self.dry)
        if self.dry:
            self.log_btn.set_active(True)

    def about(self):
        d = Gtk.AboutDialog(transient_for=self, modal=True, program_name="Lumen HUD", version=__version__,
                            comments="A dark holographic-HUD look for Linux Mint Cinnamon.\n"
                                     "Switch its parts on and off here.",
                            license_type=Gtk.License.GPL_3_0, website="https://github.com/emilbolet/lumen-hud-cinnamon")
        if ICON.exists():
            from gi.repository import GdkPixbuf
            d.set_logo(GdkPixbuf.Pixbuf.new_from_file_at_size(str(ICON), 96, 96))
        d.run()
        d.destroy()

    # --- log and state -----------------------------------------------------------
    def log(self, text: str):
        buf = self.log_view.get_buffer()
        buf.insert(buf.get_end_iter(), text + "\n")
        mark = buf.create_mark(None, buf.get_end_iter(), False)
        self.log_view.scroll_mark_onscreen(mark)
        buf.delete_mark(mark)

    def _log_from_thread(self, text: str):
        GLib.idle_add(self.log, text)

    def set_busy(self, busy: bool, text: str = ""):
        self.busy = busy
        self.spinner.start() if busy else self.spinner.stop()
        if text:
            self.foot_label.set_text(text)
        for r in self.rows:
            r.set_busy(busy)
        self.refresh_btn.set_sensitive(not busy)
        self.menu_btn.set_sensitive(not busy)

    def refresh(self, then=None):
        self.set_busy(True, "Checking…")

        def work():
            out = []
            for r in self.rows:
                try:
                    why = r.part.available()
                    st = r.part.status() if not why else Status(State.UNAVAILABLE, why)
                except Exception as e:      # a broken check shouldn't take the window down
                    why, st = f"Couldn't check: {e}", Status(State.UNAVAILABLE)
                out.append((r, why, st))
            GLib.idle_add(done, out)

        def done(out):
            for r, why, st in out:
                r.show_status(why, st)
            on = sum(1 for _, why, st in out if not why and st.is_on)
            usable = sum(1 for _, why, _ in out if not why)
            old = sum(1 for _, why, st in out if not why and st.state == State.OUTDATED)
            sub = f"{on} of {usable} parts switched on"
            if old:
                sub += f" · {old} can be updated"
            self.banner_sub.set_text(sub)
            self.set_busy(False)
            self.foot_label.set_text("")
            if then:
                then()
            return False

        threading.Thread(target=work, daemon=True).start()

    # --- actions -------------------------------------------------------------------
    def switch(self, row: PartRow, on: bool):
        if self.busy:
            row.sync_switch()
            return
        note = row.part.confirm_on if on else row.part.confirm_off
        if note and not self.dry:
            verb = "Switch on" if on else "Switch off"
            if not dialog(self, Gtk.MessageType.QUESTION, f"{verb} {row.part.title.lower()}?", note, verb):
                row.sync_switch()
                return
        self.run_jobs([(row, on)], f"{'Switching on' if on else 'Switching off'} {row.part.title.lower()}…")

    def remove_all(self):
        jobs = [(r, False) for r in self.rows if not r.unavailable and r.status.state != State.OFF]
        if not jobs:
            dialog(self, Gtk.MessageType.INFO, "Nothing to remove", "No part of Lumen HUD is installed.")
            return
        if not self.dry:
            names = ", ".join(r.part.title.lower() for r, _ in jobs)
            extra = ""
            if any(r.part.id == "greeter" for r, _ in jobs):
                extra = " For the login screen you'll be asked for your password."
            if not dialog(self, Gtk.MessageType.WARNING, "Remove everything?",
                          f"This switches off and removes: {names}. Your previous theme and settings are put back, "
                          f"and backups are kept.{extra}", "Remove everything"):
                return
        self.run_jobs(jobs, "Removing everything…", finale=True)

    def run_jobs(self, jobs, label, finale=False):
        self.infobar.hide()
        self.set_busy(True, label)
        dry = self.dry
        self.log(("— Preview: " if dry else "— ") + label.rstrip("…"))
        opts = [(row, on, row.values()) for row, on in jobs]

        def work():
            ctx = Ctx(dry=dry, log=self._log_from_thread)
            errors = []
            for row, on, values in opts:
                try:
                    (row.part.enable if on else row.part.disable)(ctx, values)
                except PartError as e:
                    errors.append((row.part.title, str(e)))
                    self._log_from_thread(f"  {e}")
                except Exception as e:
                    errors.append((row.part.title, f"{type(e).__name__}: {e}"))
                    self._log_from_thread(traceback.format_exc())
            if finale and not dry and not errors:
                from .cli import backups
                b = backups()
                if b:
                    self._log_from_thread("Backups kept (delete them once you're happy):\n  " + "\n  ".join(b))
            GLib.idle_add(finished, errors)

        def finished(errors):
            if errors:
                text = "\n".join(f"{t}: {e}" for t, e in errors)
                self.infobar.set_message_type(Gtk.MessageType.ERROR)
                self.info_label.set_text(text)
                self.infobar.show()
                self.log_btn.set_active(True)
                msg = "Finished with problems; see the log."
            elif dry:
                msg = "Preview finished; nothing was changed."
            else:
                msg = "Done."
                if finale:
                    msg = "Done. Log out and back in to finish."
                elif any(r.part.id in ("desktop", "greeter") for r, _, _ in opts):
                    msg = "Done. Some changes show fully after logging out and back in."
            self.refresh(then=lambda: self.foot_label.set_text(msg))
            return False

        threading.Thread(target=work, daemon=True).start()


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)
        self.win = None

    def do_activate(self):
        if not self.win:
            provider = Gtk.CssProvider()
            wall = WALLPAPER_SRC.as_uri() if WALLPAPER_SRC.exists() else ""
            provider.load_from_data((CSS % {"wall": wall}).encode())
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                                     Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            self.win = Window(self)
        self.win.present()


def run() -> int:
    GLib.set_prgname("lumen-hud")
    GLib.set_application_name("Lumen HUD")
    return App().run([])
