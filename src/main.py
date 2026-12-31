"""Main application coordinator and state manager for launcher-gtk Studio."""
from contextlib import contextmanager
import copy
import logging
import os
import threading

from gi.repository import Adw, Gdk, Gio, GLib, Gtk

import apps_index
import config as config_mod
import ipc
import styles
import ui as ui_module
import wm
from constants import (
    APP_ID,
    APP_NAME,
    APP_VER,
    CONFIG_PATH,
    CUSTOM_CSS_PATH,
    DRAWER_COLOR_SCHEMES,
    ISSUE_URL,
    LAYOUT_PRESETS,
    REPO_URL,
    make_default_config,
)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)


class LauncherGtkApp(Adw.Application):
    def __init__(self):
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self.win: Adw.ApplicationWindow | None = None
        self.css_provider = Gtk.CssProvider()
        self.theme_css_provider = Gtk.CssProvider()
        self.cfg: dict = config_mod.load_config()
        self._config_mtime_ns: int | None = self._read_config_mtime_ns()
        self.detected_monitors: list[dict] = []
        self.installed_apps: list[apps_index.DesktopApp] = []
        self.preview_cards: list = []
        self._sync_depth = 0
        self._shutting_down = False
        self._status_poll_busy = False
        self._daemon_op_busy = False
        self._applying_initial_theme = False
        self._pending_debounced_save = False
        self._reload_debounce_id: int | None = None
        self._apps_search_debounce_id: int | None = None
        self._status_timer_id: int | None = None
        self._current_toast: Adw.Toast | None = None

    @property
    def _syncing_ui(self) -> bool:
        return self._sync_depth > 0

    @contextmanager
    def syncing_ui(self):
        self._sync_depth += 1
        try:
            yield
        finally:
            self._sync_depth = max(0, self._sync_depth - 1)

    def refresh_live_previews(self) -> None:
        dcfg = self.cfg.get("drawer") or {}
        theme_key = (self.cfg.get("ui") or {}).get("theme", "default")
        for card in self.preview_cards:
            fn = getattr(card, "update_preview", None)
            if callable(fn):
                fn(dcfg, theme_key)

    def _refresh_all_pages(self, force_css: bool = False, reload_css_from_disk: bool = True) -> None:
        for fn_name in (
            "refresh_layout_page",
            "refresh_apps_page",
            "refresh_appearance_page",
            "refresh_custom_css_page",
        ):
            fn = getattr(self, fn_name, None)
            if callable(fn):
                if fn_name == "refresh_custom_css_page":
                    fn(force=force_css, reload_from_disk=reload_css_from_disk)
                else:
                    fn()
        self._update_overview_counts()
        self.refresh_live_previews()

    @staticmethod
    def _read_config_mtime_ns() -> int | None:
        try:
            return os.stat(CONFIG_PATH).st_mtime_ns
        except OSError:
            return None

    def _on_window_active_changed(self, win, _pspec) -> None:
        if self._shutting_down or not win.is_active() or self._pending_debounced_save:
            return
        cur_mtime = self._read_config_mtime_ns()
        if cur_mtime is not None and cur_mtime != self._config_mtime_ns:
            self.cfg = config_mod.load_config()
            self._config_mtime_ns = cur_mtime
            self._refresh_all_pages(force_css=False)

    def _cancel_debounced_save(self) -> None:
        if self._reload_debounce_id is not None:
            GLib.source_remove(self._reload_debounce_id)
            self._reload_debounce_id = None
        self._pending_debounced_save = False

    def _flush_debounced_save(self, force_save: bool = False) -> bool:
        if self._reload_debounce_id is not None:
            GLib.source_remove(self._reload_debounce_id)
            self._reload_debounce_id = None
        if self._pending_debounced_save or force_save:
            self._pending_debounced_save = False
            return self.save_config_only()
        return False

    def save_config_only(self, write_custom_css: bool = False) -> bool:
        try:
            config_mod.save_config(self.cfg, write_custom_css=write_custom_css)
            self._config_mtime_ns = self._read_config_mtime_ns()
            return True
        except Exception as e:
            log.error("Failed to save config: %s", e)
            self._show_toast(f"Failed to save configuration: {e}", timeout=5)
            return False

    def save_and_reload(
        self,
        toast_msg: str | None = None,
        debounced: bool = False,
        write_custom_css: bool = False,
    ) -> None:
        self._update_overview_counts()
        self.refresh_live_previews()
        if hasattr(self, "refresh_profile_highlights"):
            self.refresh_profile_highlights()

        if debounced:
            if toast_msg:
                self._show_toast(toast_msg)
            self._pending_debounced_save = True
            if self._reload_debounce_id is not None:
                GLib.source_remove(self._reload_debounce_id)
            self._reload_debounce_id = GLib.timeout_add(90, self._fire_debounced_reload)
        else:
            self._cancel_debounced_save()
            if self.save_config_only(write_custom_css=write_custom_css):
                if toast_msg:
                    self._show_toast(toast_msg)
                threading.Thread(target=ipc.reload_daemon, daemon=True).start()

    def _fire_debounced_reload(self) -> bool:
        self._reload_debounce_id = None
        if self._pending_debounced_save:
            self._pending_debounced_save = False
            if not self.save_config_only():
                return False
        threading.Thread(target=ipc.reload_daemon, daemon=True).start()
        return False

    def do_activate(self) -> None:
        if self.win is not None:
            self.win.present()
            wm.focus_app_window(APP_ID)
            return

        sm = Adw.StyleManager.get_default()
        scheme = wm.detect_color_scheme()
        if scheme == "prefer-light":
            sm.set_color_scheme(Adw.ColorScheme.FORCE_LIGHT)
        elif scheme == "prefer-dark":
            sm.set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        elif scheme == "default":
            sm.set_color_scheme(Adw.ColorScheme.DEFAULT)
        else:
            sm.set_color_scheme(Adw.ColorScheme.PREFER_DARK)

        display = Gdk.Display.get_default()
        if display:
            self.css_provider.load_from_string(styles.GUI_CSS)
            Gtk.StyleContext.add_provider_for_display(
                display,
                self.css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
            )
            Gtk.StyleContext.add_provider_for_display(
                display,
                self.theme_css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_USER,
            )
            try:
                icon_theme = Gtk.IconTheme.get_for_display(display)
                curr_dir = os.path.dirname(os.path.abspath(__file__))
                assets_dir = os.path.join(curr_dir, "assets")
                if os.path.isdir(assets_dir):
                    icon_theme.add_search_path(assets_dir)
            except Exception:
                pass

        GLib.set_prgname(APP_ID)
        GLib.set_application_name(APP_NAME)

        self.installed_apps = apps_index.load_desktop_apps()
        self._register_actions()

        self.win = ui_module.build_main_window(self)
        self.win.set_icon_name(APP_ID)
        self.win.connect("notify::is-active", self._on_window_active_changed)
        self.win.present()

        self._refresh_environment_async()
        self._status_timer_id = GLib.timeout_add(3000, self._poll_daemon_status)

    def do_shutdown(self) -> None:
        self._shutting_down = True
        if self._flush_debounced_save():
            ipc.send_ipc_command("reload", timeout=0.35)
        if self._apps_search_debounce_id is not None:
            GLib.source_remove(self._apps_search_debounce_id)
            self._apps_search_debounce_id = None
        if self._status_timer_id is not None:
            GLib.source_remove(self._status_timer_id)
            self._status_timer_id = None
        Adw.Application.do_shutdown(self)

    def _refresh_environment_async(self, reload_daemon: bool = False) -> None:
        def worker():
            mons = wm.list_monitors()
            status = ipc.get_daemon_status()
            if status and status.get("ok"):
                if ipc.is_daemon_stale(status):
                    ipc.restart_daemon()
                    status = ipc.get_daemon_status()
                elif reload_daemon:
                    ipc.reload_daemon()
                    status = ipc.get_daemon_status()
            GLib.idle_add(self._on_env_loaded, mons, status)

        threading.Thread(target=worker, daemon=True).start()

    def _on_env_loaded(self, mons: list[dict], status: dict | None) -> bool:
        if self._shutting_down:
            return False
        if not mons:
            try:
                display = Gdk.Display.get_default()
                if display:
                    model = display.get_monitors()
                    for i in range(model.get_n_items()):
                        mon = model.get_item(i)
                        if mon is None:
                            continue
                        geom = mon.get_geometry()
                        mons.append({
                            "name": str(mon.get_connector() or f"Output-{i + 1}"),
                            "description": str(mon.get_model() or ""),
                            "width": int(geom.width),
                            "height": int(geom.height),
                            "focused": i == 0,
                        })
            except Exception:
                pass
        self.detected_monitors = mons
        self._apply_daemon_status(status)
        if hasattr(self, "card_wm") and self.card_wm:
            self.card_wm._val_lbl.set_text(wm.get_wm_display_name())
        if hasattr(self, "card_monitors") and self.card_monitors:
            self.card_monitors._val_lbl.set_text(str(len(mons)))
        if hasattr(self, "refresh_layout_page"):
            self.refresh_layout_page()
        self._update_overview_counts()
        return False

    def _poll_daemon_status(self) -> bool:
        if self._shutting_down:
            return False
        if self._status_poll_busy:
            return True
        self._status_poll_busy = True

        def worker():
            try:
                status = ipc.get_daemon_status()
            finally:
                GLib.idle_add(self._on_status_poll_done, status if "status" in locals() else None)

        threading.Thread(target=worker, daemon=True).start()
        return True

    def _on_status_poll_done(self, status: dict | None) -> bool:
        self._status_poll_busy = False
        if self._shutting_down:
            return False
        return self._apply_daemon_status(status)

    def _apply_daemon_status(self, status: dict | None) -> bool:
        if self._shutting_down:
            return False
        running = bool(status and status.get("ok"))
        pill = getattr(self, "overview_status_pill", None)
        if pill:
            pill.remove_css_class("off")
            if running:
                mode = str(status.get("layout_mode", "fullscreen")).capitalize()
                pill.set_text(f"RUNNING ({mode})")
                pill.set_tooltip_text("Resident drawer daemon is running and ready for instant toggle")
            else:
                pill.set_text("STOPPED")
                pill.set_tooltip_text("Resident drawer daemon is not running")
                pill.add_css_class("off")

        if hasattr(self, "btn_start_daemon") and self.btn_start_daemon:
            self.btn_start_daemon.set_sensitive(not running)
        if hasattr(self, "btn_stop_daemon") and self.btn_stop_daemon:
            self.btn_stop_daemon.set_sensitive(running)
        if hasattr(self, "stopped_banner") and self.stopped_banner:
            self.stopped_banner.set_revealed(not running)
        if hasattr(self, "layer_shell_banner") and self.layer_shell_banner:
            self.layer_shell_banner.set_revealed(bool(running and not status.get("layer_shell")))
        if hasattr(self, "window_title") and self.window_title:
            self.window_title.set_subtitle(wm.get_wm_display_name())
        return False

    def _update_overview_counts(self) -> None:
        dcfg = self.cfg.get("drawer") or {}
        if hasattr(self, "card_apps") and self.card_apps:
            hidden = set(dcfg.get("hidden_apps") or [])
            visible = sum(1 for a in self.installed_apps if a.app_id not in hidden)
            self.card_apps._val_lbl.set_text(str(visible))
        if hasattr(self, "card_pinned") and self.card_pinned:
            self.card_pinned._val_lbl.set_text(str(len(dcfg.get("pinned_apps") or [])))

    def on_start_daemon(self) -> None:
        if self._daemon_op_busy:
            return
        self._daemon_op_busy = True
        self._flush_debounced_save(force_save=True)

        def worker():
            try:
                ok, msg = ipc.start_daemon()
                status = ipc.get_daemon_status()
            finally:
                GLib.idle_add(
                    self._after_daemon_op,
                    ok if "ok" in locals() else False,
                    ("Drawer daemon started" if ok else f"Start failed: {msg}") if "ok" in locals() else "Start failed",
                    status if "status" in locals() else None,
                )

        threading.Thread(target=worker, daemon=True).start()

    def on_open_drawer(self) -> None:
        if self._daemon_op_busy:
            return
        self._daemon_op_busy = True
        self._flush_debounced_save(force_save=True)

        def worker():
            try:
                ok, msg = ipc.open_drawer()
                status = ipc.get_daemon_status()
            finally:
                GLib.idle_add(
                    self._after_daemon_op,
                    ok if "ok" in locals() else False,
                    ("Opened drawer overlay" if ok else f"Open failed: {msg}") if "ok" in locals() else "Open failed",
                    status if "status" in locals() else None,
                )

        threading.Thread(target=worker, daemon=True).start()

    def on_reload_daemon(self) -> None:
        if self._daemon_op_busy:
            return
        self._daemon_op_busy = True
        self._flush_debounced_save(force_save=True)

        def worker():
            try:
                ok = ipc.reload_daemon()
                if not ok:
                    ok, msg = ipc.start_daemon()
                    text = "Drawer daemon started" if ok else f"Start failed: {msg}"
                else:
                    text = "Drawer reloaded"
                status = ipc.get_daemon_status()
            finally:
                GLib.idle_add(
                    self._after_daemon_op,
                    ok if "ok" in locals() else False,
                    text if "text" in locals() else "Reload failed",
                    status if "status" in locals() else None,
                )

        threading.Thread(target=worker, daemon=True).start()

    def on_stop_daemon(self) -> None:
        if self._daemon_op_busy:
            return
        self._daemon_op_busy = True

        def worker():
            try:
                ok = ipc.stop_daemon()
                status = ipc.get_daemon_status()
            finally:
                GLib.idle_add(
                    self._after_daemon_op,
                    ok if "ok" in locals() else False,
                    ("Drawer daemon stopped" if ok else "Daemon is not running") if "ok" in locals() else "Stop failed",
                    status if "status" in locals() else None,
                )

        threading.Thread(target=worker, daemon=True).start()

    def _after_daemon_op(self, ok: bool, msg: str, status: dict | None) -> bool:
        self._daemon_op_busy = False
        if self._shutting_down:
            return False
        self._apply_daemon_status(status)
        if not ok:
            self._show_toast(msg, timeout=5, button_label="View Log", on_button=self.on_view_daemon_log)
        else:
            self._show_toast(msg)
        return False

    def on_apply_layout_preset(self, preset_key: str) -> None:
        dcfg = self.cfg.setdefault("drawer", {})
        prev = copy.deepcopy(dcfg)
        if config_mod.apply_layout_preset(dcfg, preset_key):
            label = (LAYOUT_PRESETS.get(preset_key) or {}).get("label", preset_key)
            self._refresh_all_pages()
            self.save_and_reload()

            def _undo():
                self.cfg["drawer"] = prev
                self._refresh_all_pages()
                self.save_and_reload(f"Undid {label} preset")

            self._show_undo_toast(f"Applied {label} layout preset", _undo)

    def on_apply_color_scheme(self, scheme_key: str) -> None:
        dcfg = self.cfg.setdefault("drawer", {})
        prev = copy.deepcopy(dcfg)
        if config_mod.apply_color_scheme(dcfg, scheme_key):
            label = (DRAWER_COLOR_SCHEMES.get(scheme_key) or {}).get("label", scheme_key)
            self._refresh_all_pages()
            self.save_and_reload()

            def _undo():
                self.cfg["drawer"] = prev
                self._refresh_all_pages()
                self.save_and_reload(f"Undid {label} scheme")

            self._show_undo_toast(f"Applied {label} color scheme", _undo)

    def on_match_bar_gtk_palette(self) -> None:
        cur_theme = (self.cfg.get("ui") or {}).get("theme", "default")
        palette = config_mod.load_bar_gtk_palette(current_theme=cur_theme)
        if not palette:
            self._show_toast("Could not read ~/.config/bar-gtk/config.json", timeout=5)
            return
        dcfg = self.cfg.setdefault("drawer", {})
        prev = copy.deepcopy(dcfg)
        dcfg.update(palette)
        self._refresh_all_pages()
        self.save_and_reload()

        def _undo():
            self.cfg["drawer"] = prev
            self._refresh_all_pages()
            self.save_and_reload("Undid bar-gtk palette sync")

        self._show_undo_toast("Matched bar-gtk colors, opacity, and font", _undo)

    def _register_actions(self) -> None:
        action_reload = Gio.SimpleAction.new("reload", None)
        action_reload.connect("activate", lambda _a, _p: self.on_refresh_clicked(None))
        self.add_action(action_reload)
        self.set_accels_for_action("app.reload", ["F5"])

        action_search = Gio.SimpleAction.new("search", None)
        action_search.connect("activate", self._on_focus_search)
        self.add_action(action_search)
        self.set_accels_for_action("app.search", ["<Control>f", "<Control>k"])

        action_about = Gio.SimpleAction.new("about", None)
        action_about.connect("activate", self.on_about_activated)
        self.add_action(action_about)

        initial_theme = (self.cfg.get("ui") or {}).get("theme", "default")
        action_theme = Gio.SimpleAction.new_stateful(
            "theme-color",
            GLib.VariantType.new("s"),
            GLib.Variant.new_string(initial_theme),
        )
        action_theme.connect("change-state", self.on_theme_color_changed)
        self.add_action(action_theme)

        self._applying_initial_theme = True
        try:
            self.on_theme_color_changed(action_theme, GLib.Variant.new_string(initial_theme))
        finally:
            self._applying_initial_theme = False

    def on_theme_color_changed(self, action, state) -> None:
        action.set_state(state)
        color = state.get_string()
        self.cfg.setdefault("ui", {})["theme"] = color
        self.theme_css_provider.load_from_string(styles.build_theme_css(color))
        if hasattr(self, "setting_theme_row") and self.setting_theme_row:
            keys = getattr(self, "setting_theme_keys", [])
            if color in keys:
                idx = keys.index(color)
                with self.syncing_ui():
                    if self.setting_theme_row.get_selected() != idx:
                        self.setting_theme_row.set_selected(idx)
        if not self._applying_initial_theme:
            self.refresh_live_previews()
            self.save_and_reload()

    def _on_focus_search(self, _action, _param) -> None:
        if hasattr(self, "btn_sidebar") and self.btn_sidebar and not self.btn_sidebar.get_active():
            self.btn_sidebar.set_active(True)
        if hasattr(self, "sidebar_search") and self.sidebar_search:
            self.sidebar_search.grab_focus()
            self.sidebar_search.select_region(0, -1)

    def on_refresh_clicked(self, _button) -> None:
        self._cancel_debounced_save()
        self.cfg = config_mod.load_config()
        self._config_mtime_ns = self._read_config_mtime_ns()
        self.installed_apps = apps_index.load_desktop_apps()
        theme_key = (self.cfg.get("ui") or {}).get("theme", "default")
        action_theme = self.lookup_action("theme-color")
        if action_theme:
            self._applying_initial_theme = True
            try:
                self.on_theme_color_changed(action_theme, GLib.Variant.new_string(theme_key))
            finally:
                self._applying_initial_theme = False
        if hasattr(self, "setting_autostart_switch") and self.setting_autostart_switch:
            with self.syncing_ui():
                self.setting_autostart_switch.set_active(config_mod.is_autostart_enabled())
        self._refresh_all_pages(force_css=True)
        self._refresh_environment_async(reload_daemon=True)
        self._show_toast("Refreshed apps, config, and daemon")

    def _show_toast(
        self,
        message: str,
        timeout: int = 2,
        button_label: str | None = None,
        on_button=None,
    ) -> bool:
        if self._current_toast is not None:
            try:
                self._current_toast.dismiss()
            except Exception:
                pass
        if hasattr(self, "toast_overlay") and self.toast_overlay:
            toast = Adw.Toast.new(message)
            toast.set_use_markup(False)
            toast.set_timeout(timeout)
            if button_label and callable(on_button):
                toast.set_button_label(button_label)
                state = {"done": False}

                def _on_btn(_t):
                    if state["done"]:
                        return
                    state["done"] = True
                    on_button()

                toast.connect("button-clicked", _on_btn)
            self._current_toast = toast
            self.toast_overlay.add_toast(toast)
        return False

    def _show_undo_toast(self, message: str, on_undo) -> bool:
        return self._show_toast(message, timeout=5, button_label="Undo", on_button=on_undo)

    def on_about_activated(self, _action, _param) -> None:
        about = Adw.AboutDialog()
        about.set_application_name(APP_NAME)
        about.set_application_icon(APP_ID)
        about.set_version(APP_VER)
        about.set_developer_name("Marley")
        about.set_website(REPO_URL)
        about.set_issue_url(ISSUE_URL)
        about.set_license_type(Gtk.License.GPL_3_0)
        about.set_comments(
            "A clean native GTK4 and Libadwaita Wayland app drawer with a visual studio."
        )
        about.set_developers(["Marley <warburtonmarley@proton.me>"])
        about.present(self.win)

    def on_view_daemon_log(self) -> None:
        log_path = ipc.get_daemon_log_path()
        dialog = Adw.Dialog()
        dialog.set_title("Daemon Diagnostics Log")
        dialog.set_content_width(720)
        dialog.set_content_height(460)

        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()

        tv = Gtk.TextView()
        tv.add_css_class("log-view")
        tv.set_editable(False)
        tv.set_monospace(True)
        tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        tv.set_top_margin(12)
        tv.set_bottom_margin(12)
        tv.set_left_margin(12)
        tv.set_right_margin(12)

        def _load_log(_btn=None):
            if os.path.isfile(log_path):
                try:
                    with open(log_path, "r", encoding="utf-8", errors="replace") as f:
                        content = f.read().strip()
                except OSError as e:
                    content = f"Could not read {log_path}: {e}"
            else:
                content = f"No daemon log found yet at {log_path}."
            tv.get_buffer().set_text(content or "(Log file is empty)")

        btn_ref = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_ref.set_tooltip_text("Reload log")
        btn_ref.connect("clicked", _load_log)
        header.pack_end(btn_ref)
        toolbar.add_top_bar(header)

        sc = Gtk.ScrolledWindow()
        sc.set_vexpand(True)
        sc.set_child(tv)
        toolbar.set_content(sc)
        dialog.set_child(toolbar)
        _load_log()
        dialog.present(self.win)

    def on_export_config(self) -> None:
        self._flush_debounced_save()
        dialog = Gtk.FileDialog()
        dialog.set_title("Export launcher-gtk Configuration")
        dialog.set_initial_name("launcher-gtk-config.json")

        def done(dlg, res):
            try:
                gfile = dlg.save_finish(res)
                if gfile and gfile.get_path():
                    ext_css = config_mod.load_custom_css_file()
                    if ext_css is not None:
                        self.cfg["custom_css"] = ext_css
                    config_mod.save_config(self.cfg, gfile.get_path())
                    self._show_toast(f"Exported to {os.path.basename(gfile.get_path())}")
            except GLib.Error:
                pass
            except OSError as e:
                self._show_toast(f"Export failed: {e}", timeout=5)

        dialog.save(self.win, None, done)

    def on_import_config(self) -> None:
        dialog = Gtk.FileDialog()
        dialog.set_title("Import launcher-gtk Configuration")

        def done(dlg, res):
            try:
                gfile = dlg.open_finish(res)
                if gfile and gfile.get_path():
                    loaded = config_mod.import_config_from_file(gfile.get_path())
                    if loaded is None:
                        self._show_toast(
                            "Could not import: file is not a valid launcher-gtk configuration",
                            timeout=5,
                        )
                        return
                    self._cancel_debounced_save()
                    prev_cfg = copy.deepcopy(self.cfg)
                    ext_css = config_mod.load_custom_css_file()
                    if ext_css is not None:
                        prev_cfg["custom_css"] = ext_css

                    loaded["autostart"] = config_mod.is_autostart_enabled()
                    self.cfg = loaded

                    def _sync_theme():
                        theme_key = (self.cfg.get("ui") or {}).get("theme", "default")
                        action_theme = self.lookup_action("theme-color")
                        if action_theme:
                            self._applying_initial_theme = True
                            try:
                                self.on_theme_color_changed(action_theme, GLib.Variant.new_string(theme_key))
                            finally:
                                self._applying_initial_theme = False

                    _sync_theme()
                    if hasattr(self, "setting_autostart_switch") and self.setting_autostart_switch:
                        with self.syncing_ui():
                            self.setting_autostart_switch.set_active(config_mod.is_autostart_enabled())
                    self._refresh_all_pages(force_css=True, reload_css_from_disk=False)
                    self.save_and_reload(write_custom_css=True)

                    def _undo():
                        self._cancel_debounced_save()
                        prev_cfg["autostart"] = config_mod.is_autostart_enabled()
                        self.cfg = prev_cfg
                        _sync_theme()
                        if hasattr(self, "setting_autostart_switch") and self.setting_autostart_switch:
                            with self.syncing_ui():
                                self.setting_autostart_switch.set_active(config_mod.is_autostart_enabled())
                        self._refresh_all_pages(force_css=True, reload_css_from_disk=False)
                        self.save_and_reload("Undid configuration import", write_custom_css=True)

                    self._show_undo_toast("Imported configuration", _undo)
            except GLib.Error:
                pass

        dialog.open(self.win, None, done)

    def on_factory_reset_clicked(self, _btn) -> None:
        dialog = Adw.AlertDialog.new(
            "Factory Reset?",
            "This will reset all drawer layout settings, pinned and hidden apps, custom CSS, and accent color back to defaults.",
        )
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("reset", "Reset Everything")
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.set_response_appearance("reset", Adw.ResponseAppearance.DESTRUCTIVE)

        def on_response(_d, response):
            if response == "reset":
                self._execute_factory_reset()

        dialog.connect("response", on_response)
        dialog.present(self.win)

    def _execute_factory_reset(self) -> None:
        self._cancel_debounced_save()
        try:
            if os.path.exists(CONFIG_PATH):
                os.remove(CONFIG_PATH)
            if os.path.exists(CUSTOM_CSS_PATH):
                os.remove(CUSTOM_CSS_PATH)
            self.cfg = make_default_config()
            config_mod.set_autostart_enabled(False)
            if hasattr(self, "setting_autostart_switch") and self.setting_autostart_switch:
                with self.syncing_ui():
                    self.setting_autostart_switch.set_active(config_mod.is_autostart_enabled())
            action_theme = self.lookup_action("theme-color")
            if action_theme:
                self._applying_initial_theme = True
                try:
                    self.on_theme_color_changed(action_theme, GLib.Variant.new_string("default"))
                finally:
                    self._applying_initial_theme = False
            self._refresh_all_pages(force_css=True, reload_css_from_disk=False)
            self.save_and_reload("Settings reset to defaults", write_custom_css=True)
        except Exception as e:
            log.error("Factory reset failed: %s", e)
            self._show_toast(f"Failed to reset: {e}", timeout=5)
