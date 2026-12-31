"""Gtk4LayerShell resident Wayland app drawer daemon with instant IPC toggle."""
import logging
import logging.handlers
import os
import signal
import sys
import uuid

import gi

import init_gi
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango

try:
    gi.require_version("GLibUnix", "2.0")
    from gi.repository import GLibUnix
except (ValueError, ImportError):
    GLibUnix = None

import apps_index
import config as config_mod
import ipc
import quick_actions
import styles
import wm
from constants import APP_NAME, CATEGORY_DEFS, DAEMON_APP_ID

if init_gi.HAS_LAYER_SHELL:
    from gi.repository import Gtk4LayerShell
else:
    Gtk4LayerShell = None

log = logging.getLogger(__name__)

_ANCHOR_ALIGN = {
    "center": (Gtk.Align.CENTER, Gtk.Align.CENTER),
    "top-left": (Gtk.Align.START, Gtk.Align.START),
    "top-center": (Gtk.Align.CENTER, Gtk.Align.START),
    "top-right": (Gtk.Align.END, Gtk.Align.START),
    "bottom-left": (Gtk.Align.START, Gtk.Align.END),
    "bottom-center": (Gtk.Align.CENTER, Gtk.Align.END),
    "bottom-right": (Gtk.Align.END, Gtk.Align.END),
}


class DrawerOverlayWindow:
    """Live GTK4 layer shell overlay window for the application drawer."""

    def __init__(self, daemon: "DrawerDaemonApp"):
        self.daemon = daemon
        self.win: Gtk.Window | None = None
        self._backdrop: Gtk.Box | None = None
        self._panel: Gtk.Box | None = None
        self._current_monitor: Gdk.Monitor | None = None
        self._search_entry: Gtk.SearchEntry | None = None
        self._quick_action_btn: Gtk.Button | None = None
        self._quick_action_icon: Gtk.Image | None = None
        self._quick_action_title: Gtk.Label | None = None
        self._quick_action_sub: Gtk.Label | None = None
        self._quick_action_hint: Gtk.Label | None = None
        self._quick_action_cb = None
        self._quick_action_term_cb = None
        self._quick_action_primary = False
        self._pinned_section: Gtk.Box | None = None
        self._pinned_flow: Gtk.FlowBox | None = None
        self._cat_buttons: dict[str, Gtk.ToggleButton] = {}
        self._cat_order: list[str] = []
        self._scroll: Gtk.ScrolledWindow | None = None
        self._grid_flow: Gtk.FlowBox | None = None
        self._empty_box: Gtk.Box | None = None
        self._count_lbl: Gtk.Label | None = None
        self._active_category = "all"
        self._current_query = ""
        self._syncing_cats = False
        self._syncing_search = False
        self._syncing_selection = False
        self._is_open = False
        self._was_active_since_open = False
        self._popover_open = False
        self._active_popover: Gtk.Popover | None = None
        self._monitors_model = None
        self._monitors_handler_id: int | None = None
        self._primary_child: Gtk.FlowBoxChild | None = None
        self._tile_apps: dict[Gtk.FlowBoxChild, apps_index.DesktopApp] = {}
        self._grid_tiles: list[tuple[Gtk.FlowBoxChild, apps_index.DesktopApp]] = []
        self._match_scores: dict[str, int] = {}
        self._power_confirm_state: dict = {"key": None, "btn": None, "label": None, "timer": None, "orig_text": "", "was_hidden": False}

    @property
    def is_open(self) -> bool:
        return bool(self._is_open and self.win is not None and self.win.get_visible())

    def rebuild(self, monitor: Gdk.Monitor | None = None) -> None:
        was_open = self.is_open
        self.destroy()
        self._build_window(target_monitor=monitor)
        if was_open:
            self.open()

    def _reset_power_confirm(self) -> None:
        st = self._power_confirm_state
        if st["timer"] is not None:
            try:
                GLib.source_remove(st["timer"])
            except Exception:
                pass
            st["timer"] = None
        if st["btn"] is not None and st["label"] is not None:
            try:
                st["btn"].remove_css_class("confirm-armed")
                st["label"].set_text(st["orig_text"])
                if st.get("was_hidden"):
                    st["label"].set_visible(False)
            except Exception:
                pass
        st["key"] = None
        st["btn"] = None
        st["label"] = None
        st["orig_text"] = ""
        st["was_hidden"] = False

    def _dismiss_active_popover(self) -> None:
        self._popover_open = False
        pop = self._active_popover
        self._active_popover = None
        if pop is not None:
            try:
                pop.popdown()
            except Exception:
                pass
            try:
                if pop.get_parent() is not None:
                    pop.unparent()
            except Exception:
                pass

    def _connect_monitors_signal(self) -> None:
        if self._monitors_handler_id is not None:
            return
        display = Gdk.Display.get_default()
        if display is None:
            return
        monitors = display.get_monitors()
        self._monitors_model = monitors
        self._monitors_handler_id = monitors.connect("items-changed", self._on_monitors_changed)

    def _disconnect_monitors_signal(self) -> None:
        if self._monitors_model is not None and self._monitors_handler_id is not None:
            try:
                self._monitors_model.disconnect(self._monitors_handler_id)
            except Exception:
                pass
        self._monitors_model = None
        self._monitors_handler_id = None

    def _on_monitors_changed(self, _monitors, _position: int, _removed: int, _added: int) -> None:
        if self._current_monitor is not None and not self._current_monitor.is_valid():
            self._current_monitor = None
            if (
                self.win is not None
                and not self.win.get_visible()
                and self.daemon.layer_shell_supported
                and Gtk4LayerShell is not None
            ):
                Gtk4LayerShell.set_monitor(self.win, None)

    def destroy(self) -> None:
        self._disconnect_monitors_signal()
        self._dismiss_active_popover()
        self._reset_power_confirm()
        self._is_open = False
        self._was_active_since_open = False
        self._primary_child = None
        self._tile_apps.clear()
        self._grid_tiles.clear()
        self._cat_buttons.clear()
        self._cat_order.clear()
        self._match_scores.clear()
        self._backdrop = None
        self._panel = None
        self._current_monitor = None
        self._search_entry = None
        self._quick_action_btn = None
        self._quick_action_icon = None
        self._quick_action_title = None
        self._quick_action_sub = None
        self._quick_action_hint = None
        self._quick_action_cb = None
        self._quick_action_term_cb = None
        self._quick_action_primary = False
        self._pinned_section = None
        self._pinned_flow = None
        self._scroll = None
        self._grid_flow = None
        self._syncing_selection = False
        self._empty_box = None
        self._count_lbl = None
        if self.win is not None:
            try:
                self.win.destroy()
            except Exception:
                pass
            self.win = None

    def _resolve_target_monitor(self) -> Gdk.Monitor | None:
        display = Gdk.Display.get_default()
        if display is None:
            return None
        monitors = display.get_monitors()
        n = monitors.get_n_items()
        if n == 0:
            return None

        target = str((self.daemon.cfg.get("drawer") or {}).get("monitor", "focused")).strip()
        if target in ("focused", "", "auto"):
            if n <= 1:
                return None
            focused_name = wm.get_focused_monitor_name()
            if focused_name:
                for i in range(n):
                    mon = monitors.get_item(i)
                    if mon and mon.get_connector() == focused_name:
                        return mon
            # Returning None lets the Wayland compositor place the surface on the active output
            return None

        for i in range(n):
            mon = monitors.get_item(i)
            if mon and mon.get_connector() == target:
                return mon
        return monitors.get_item(0)

    def _configure_layer_shell(self, win: Gtk.Window, monitor: Gdk.Monitor | None) -> None:
        if not self.daemon.layer_shell_supported or Gtk4LayerShell is None:
            return
        dcfg = self.daemon.cfg.get("drawer") or {}
        Gtk4LayerShell.init_for_window(win)
        Gtk4LayerShell.set_namespace(win, "launcher-gtk")

        layer = (
            Gtk4LayerShell.Layer.TOP
            if str(dcfg.get("layer", "overlay")).lower() == "top"
            else Gtk4LayerShell.Layer.OVERLAY
        )
        Gtk4LayerShell.set_layer(win, layer)
        Gtk4LayerShell.set_monitor(win, monitor)

        for edge in (
            Gtk4LayerShell.Edge.TOP,
            Gtk4LayerShell.Edge.BOTTOM,
            Gtk4LayerShell.Edge.LEFT,
            Gtk4LayerShell.Edge.RIGHT,
        ):
            Gtk4LayerShell.set_anchor(win, edge, True)
            Gtk4LayerShell.set_margin(win, edge, 0)

        is_floating = str(dcfg.get("layout_mode", "fullscreen")).lower() == "floating"
        excl_zone = 0 if (is_floating and layer == Gtk4LayerShell.Layer.TOP) else -1
        Gtk4LayerShell.set_exclusive_zone(win, excl_zone)
        Gtk4LayerShell.set_keyboard_mode(win, Gtk4LayerShell.KeyboardMode.EXCLUSIVE)
        if hasattr(Gtk4LayerShell, "set_respect_close"):
            Gtk4LayerShell.set_respect_close(win, True)

    def _build_window(self, target_monitor: Gdk.Monitor | None = None) -> None:
        dcfg = self.daemon.cfg.get("drawer") or {}
        layout_mode = str(dcfg.get("layout_mode", "fullscreen")).lower()
        view_mode = str(dcfg.get("view_mode", "grid")).lower()
        is_floating = layout_mode == "floating"
        is_list = view_mode == "list"

        win = Gtk.Window(application=self.daemon)
        win.set_decorated(False)
        win.set_title(APP_NAME)
        win.add_css_class("launcher-gtk-surface")
        win.add_css_class("drawer-floating-mode" if is_floating else "drawer-fullscreen-mode")
        if is_list:
            win.add_css_class("drawer-list-mode")

        monitor = target_monitor if target_monitor is not None else self._resolve_target_monitor()
        self._current_monitor = monitor
        self._connect_monitors_signal()
        self._configure_layer_shell(win, monitor)

        if not self.daemon.layer_shell_supported:
            if is_floating:
                win.set_default_size(int(dcfg.get("panel_width", 860)), int(dcfg.get("panel_height", 620)))
            else:
                win.set_default_size(1100, 740)

        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        key_ctrl.connect("key-pressed", self._on_key_pressed)
        win.add_controller(key_ctrl)

        win.connect("notify::is-active", self._on_window_active_changed)
        win.connect("notify::focus-widget", self._on_focus_widget_changed)

        backdrop = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        backdrop.add_css_class("drawer-backdrop")
        backdrop.set_hexpand(True)
        backdrop.set_vexpand(True)
        self._backdrop = backdrop

        if is_floating and dcfg.get("close_on_click_outside", True):
            bg_click = Gtk.GestureClick()
            bg_click.connect("pressed", self._on_backdrop_pressed)
            backdrop.add_controller(bg_click)

        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        panel.add_css_class("drawer-panel")
        panel_width = int(dcfg.get("panel_width", 860))
        panel_height = int(dcfg.get("panel_height", 620))
        eff_w, eff_h = panel_width, panel_height
        if is_floating:
            panel.add_css_class("floating")
            anchor = str(dcfg.get("panel_anchor", "center")).lower()
            h_align, v_align = _ANCHOR_ALIGN.get(anchor, (Gtk.Align.CENTER, Gtk.Align.CENTER))
            panel.set_halign(h_align)
            panel.set_valign(v_align)
            margin = max(0, int(dcfg.get("edge_margin", 14)))
            if anchor != "center" and margin > 0:
                panel.set_margin_top(margin)
                panel.set_margin_bottom(margin)
                panel.set_margin_start(margin)
                panel.set_margin_end(margin)
            eff_w, eff_h = self._compute_floating_panel_size(dcfg, monitor)
            panel.set_size_request(eff_w, eff_h)
        else:
            panel.add_css_class("fullscreen")
            panel.set_hexpand(True)
            panel.set_vexpand(True)
        self._panel = panel

        inner_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        inner_wrap.add_css_class("drawer-inner")
        inner_wrap.set_vexpand(True)
        inner_wrap.set_hexpand(True)

        # Top Search Row
        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        top_row.add_css_class("drawer-top-row")

        search = Gtk.SearchEntry()
        search.add_css_class("drawer-search-entry")
        search.set_hexpand(True)
        search.set_placeholder_text(str(dcfg.get("search_placeholder") or "Search applications..."))
        search.set_tooltip_text(
            "Type to search apps • = math • > command • >> terminal • Tab categories • Ctrl+1 to 9 quick launch"
        )
        search.connect("search-changed", self._on_search_changed)
        search.connect("activate", self._on_search_activate)
        search.connect("stop-search", self._on_stop_search)
        self._search_entry = search
        top_row.append(search)

        count_lbl = Gtk.Label(label="")
        count_lbl.add_css_class("drawer-count-chip")
        count_lbl.set_valign(Gtk.Align.CENTER)
        self._count_lbl = count_lbl
        top_row.append(count_lbl)

        inner_wrap.append(top_row)

        # Instant Quick Action Banner (Calculator, Command Runner, or Matching Desktop Action)
        qa_btn = Gtk.Button()
        qa_btn.add_css_class("drawer-quick-action-btn")
        qa_btn.set_visible(False)
        qa_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        qa_ic = Gtk.Image.new_from_icon_name("accessories-calculator-symbolic")
        qa_ic.set_pixel_size(20)
        qa_box.append(qa_ic)

        qa_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        qa_text.set_hexpand(True)
        qa_title = Gtk.Label(label="")
        qa_title.add_css_class("drawer-qa-title")
        qa_title.set_halign(Gtk.Align.START)
        qa_title.set_ellipsize(Pango.EllipsizeMode.END)
        qa_text.append(qa_title)

        qa_sub = Gtk.Label(label="")
        qa_sub.add_css_class("drawer-qa-sub")
        qa_sub.set_halign(Gtk.Align.START)
        qa_sub.set_ellipsize(Pango.EllipsizeMode.END)
        qa_text.append(qa_sub)
        qa_box.append(qa_text)

        qa_hint = Gtk.Label(label="Enter")
        qa_hint.add_css_class("drawer-count-chip")
        qa_hint.set_valign(Gtk.Align.CENTER)
        qa_box.append(qa_hint)

        qa_btn.set_child(qa_box)
        qa_btn.connect("clicked", self._on_quick_action_clicked)
        self._quick_action_btn = qa_btn
        self._quick_action_icon = qa_ic
        self._quick_action_title = qa_title
        self._quick_action_sub = qa_sub
        self._quick_action_hint = qa_hint
        inner_wrap.append(qa_btn)

        # Category Filter Pills (empty categories hidden dynamically in _update_category_visibility)
        if dcfg.get("show_categories", True):
            cat_scroll = Gtk.ScrolledWindow()
            cat_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
            cat_scroll.set_vexpand(False)
            cat_scroll.add_css_class("drawer-cat-scroll")

            cat_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            cat_box.add_css_class("drawer-cat-bar")
            cat_box.set_halign(Gtk.Align.CENTER)
            self._cat_buttons.clear()

            for cat_key, cat_label, cat_icon in CATEGORY_DEFS:
                btn = Gtk.ToggleButton()
                btn.add_css_class("drawer-cat-btn")
                b_in = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                ic = Gtk.Image.new_from_icon_name(cat_icon)
                ic.set_pixel_size(14)
                b_in.append(ic)
                b_in.append(Gtk.Label(label=cat_label))
                btn.set_child(b_in)
                btn.set_active(cat_key == self._active_category)
                btn.connect("toggled", self._on_category_toggled, cat_key)
                self._cat_buttons[cat_key] = btn
                cat_box.append(btn)

            cat_scroll.set_child(cat_box)
            inner_wrap.append(cat_scroll)

        # Main Scrollable Content
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        scroll.set_hexpand(True)
        scroll.add_css_class("drawer-scroll")
        self._scroll = scroll

        content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        content_box.add_css_class("drawer-content-box")

        pinned_sec = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        pinned_sec.add_css_class("drawer-pinned-section")
        pin_hdr = Gtk.Label(label="Pinned")
        pin_hdr.add_css_class("drawer-section-heading")
        pin_hdr.set_halign(Gtk.Align.START)
        pinned_sec.append(pin_hdr)

        spacing = max(4, int(dcfg.get("tile_spacing", 14)))
        cols = 1 if is_list else max(2, int(dcfg.get("columns", 6)))

        pinned_flow = Gtk.FlowBox()
        pinned_flow.add_css_class("drawer-app-grid")
        pinned_flow.set_homogeneous(not is_list)
        pinned_flow.set_selection_mode(Gtk.SelectionMode.SINGLE)
        pinned_flow.set_max_children_per_line(cols)
        pinned_flow.set_min_children_per_line(1 if is_list else min(cols, 2))
        pinned_flow.set_row_spacing(spacing)
        pinned_flow.set_column_spacing(spacing)
        pinned_flow.set_activate_on_single_click(True)
        pinned_flow.connect("child-activated", self._on_flow_child_activated)
        pinned_flow.connect("selected-children-changed", self._on_flow_selection_changed)
        pinned_sec.append(pinned_flow)

        pin_sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        pin_sep.add_css_class("drawer-section-sep")
        pinned_sec.append(pin_sep)

        self._pinned_section = pinned_sec
        self._pinned_flow = pinned_flow
        content_box.append(pinned_sec)

        # Cached Main App Grid / List
        grid_flow = Gtk.FlowBox()
        grid_flow.add_css_class("drawer-app-grid")
        grid_flow.set_homogeneous(not is_list)
        grid_flow.set_selection_mode(Gtk.SelectionMode.SINGLE)
        grid_flow.set_max_children_per_line(cols)
        grid_flow.set_min_children_per_line(1 if is_list else min(cols, 2))
        grid_flow.set_row_spacing(spacing)
        grid_flow.set_column_spacing(spacing)
        grid_flow.set_activate_on_single_click(True)
        grid_flow.connect("child-activated", self._on_flow_child_activated)
        grid_flow.connect("selected-children-changed", self._on_flow_selection_changed)
        grid_flow.set_filter_func(self._filter_grid_child)
        grid_flow.set_sort_func(self._sort_grid_children)
        self._grid_flow = grid_flow
        content_box.append(grid_flow)

        empty_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        empty_box.set_halign(Gtk.Align.CENTER)
        empty_box.set_valign(Gtk.Align.CENTER)
        empty_box.set_margin_top(48)
        empty_box.set_margin_bottom(48)
        empty_ic = Gtk.Image.new_from_icon_name("edit-find-symbolic")
        empty_ic.set_pixel_size(40)
        empty_ic.add_css_class("drawer-empty-icon")
        empty_box.append(empty_ic)
        empty_lbl = Gtk.Label(label="No matching applications")
        empty_lbl.add_css_class("drawer-empty-label")
        empty_box.append(empty_lbl)
        empty_hint = Gtk.Label(label="Try > command, >> terminal, or = math")
        empty_hint.add_css_class("drawer-app-desc")
        empty_box.append(empty_hint)
        empty_box.set_visible(False)
        self._empty_box = empty_box
        content_box.append(empty_box)

        scroll.set_child(content_box)
        inner_wrap.append(scroll)

        # Bottom Action Bar
        show_power = bool(dcfg.get("show_power_bar", True))
        show_settings = bool(dcfg.get("show_settings_btn", True))
        if show_power or show_settings:
            footer = Gtk.CenterBox()
            footer.add_css_class("drawer-footer")

            if show_settings:
                btn_settings = Gtk.Button()
                btn_settings.add_css_class("drawer-footer-btn")
                s_in = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                s_in.append(Gtk.Image.new_from_icon_name("preferences-system-symbolic"))
                s_in.append(Gtk.Label(label="Studio"))
                btn_settings.set_child(s_in)
                btn_settings.set_tooltip_text("Open launcher-gtk Studio")
                btn_settings.connect("clicked", self._on_open_studio_clicked)
                footer.set_start_widget(btn_settings)

            if show_power:
                power_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                lock_cmd = str(dcfg.get("lock_cmd", "") or "")
                actions = [
                    ("lock", "system-lock-screen-symbolic", "Lock", False, False, lambda: wm.run_lock(lock_cmd)),
                    ("logout", "system-log-out-symbolic", "Logout", False, True, wm.run_logout),
                    ("suspend", "weather-clear-night-symbolic", "Suspend", False, False, wm.run_suspend),
                    ("reboot", "system-reboot-symbolic", "Reboot", False, True, wm.run_reboot),
                    ("shutdown", "system-shutdown-symbolic", "Shutdown", True, True, wm.run_shutdown),
                ]
                for key, icon_name, label, destructive, needs_confirm, fn in actions:
                    pbtn = Gtk.Button()
                    pbtn.add_css_class("drawer-footer-btn")
                    if destructive:
                        pbtn.add_css_class("destructive")
                    p_in = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
                    ic = Gtk.Image.new_from_icon_name(icon_name)
                    ic.set_pixel_size(15)
                    p_in.append(ic)
                    plbl = Gtk.Label(label=label)
                    if is_floating and eff_w < 720:
                        plbl.set_visible(False)
                    p_in.append(plbl)
                    pbtn.set_child(p_in)
                    pbtn.set_tooltip_text(label)
                    pbtn.connect(
                        "clicked",
                        self._on_power_action_clicked,
                        key,
                        label,
                        needs_confirm,
                        plbl,
                        fn,
                    )
                    power_box.append(pbtn)
                footer.set_end_widget(power_box)

            inner_wrap.append(footer)

        if not is_floating:
            clamp = Adw.Clamp()
            clamp.set_maximum_size(max(540, int(dcfg.get("content_max_width", 1060))))
            clamp.set_tightening_threshold(640)
            clamp.set_hexpand(True)
            clamp.set_vexpand(True)
            clamp.set_child(inner_wrap)
            panel.append(clamp)
        else:
            panel.append(inner_wrap)

        backdrop.append(panel)
        win.set_child(backdrop)
        win.connect("close-request", self._on_close_request)
        self.win = win
        self._rebuild_tile_cache()
        self._refresh_view()

    def _on_window_active_changed(self, win: Gtk.Window, _pspec) -> None:
        if not self._is_open or self._popover_open:
            return
        if win.is_active():
            self._was_active_since_open = True
            return
        dcfg = self.daemon.cfg.get("drawer") or {}
        if self._was_active_since_open and dcfg.get("close_on_unfocus", False):
            self.close()

    def _reset_scroll(self) -> None:
        if self._scroll is None:
            return
        vadj = self._scroll.get_vadjustment()
        if vadj is not None:
            vadj.set_value(vadj.get_lower())

    def _unselect_all_flows(self) -> None:
        self._syncing_selection = True
        try:
            if self._grid_flow is not None:
                self._grid_flow.unselect_all()
            if self._pinned_flow is not None:
                self._pinned_flow.unselect_all()
        finally:
            self._syncing_selection = False

    def _on_flow_selection_changed(self, flow: Gtk.FlowBox) -> None:
        if self._syncing_selection:
            return
        if not flow.get_selected_children():
            return
        self._syncing_selection = True
        try:
            other = self._grid_flow if flow is self._pinned_flow else self._pinned_flow
            if other is not None:
                other.unselect_all()
        finally:
            self._syncing_selection = False
        self._set_primary_highlight(None)

    def _on_focus_widget_changed(self, _win: Gtk.Window, _pspec) -> None:
        if not self._is_open:
            return
        if self._is_search_focused():
            self._unselect_all_flows()
            first_vis = self._first_visible_grid_child()
            self._set_primary_highlight(
                first_vis if (self._current_query and not self._quick_action_primary) else None
            )
        else:
            self._set_primary_highlight(None)

    def _is_search_focused(self) -> bool:
        if self.win is None or self._search_entry is None:
            return False
        focus = self.win.get_focus()
        if focus is None:
            return False
        return focus is self._search_entry or focus.is_ancestor(self._search_entry)

    def _focused_tile_child(self) -> Gtk.FlowBoxChild | None:
        if self.win is None:
            return None
        w = self.win.get_focus()
        while w is not None:
            if isinstance(w, Gtk.FlowBoxChild) and w in self._tile_apps:
                return w
            w = w.get_parent()
        return None

    def _on_close_request(self, _win) -> bool:
        self.close()
        return True

    def _on_stop_search(self, _entry: Gtk.SearchEntry) -> None:
        if self._search_entry and self._search_entry.get_text():
            self._search_entry.set_text("")
        else:
            self.close()

    def _on_backdrop_pressed(self, _gesture, _n_press, x: float, y: float) -> None:
        if not self.is_open or self._backdrop is None or self._panel is None:
            return
        dcfg = self.daemon.cfg.get("drawer") or {}
        if not dcfg.get("close_on_click_outside", True):
            return
        hit = self._backdrop.pick(x, y, Gtk.PickFlags.DEFAULT)
        if hit is None or (hit is not self._panel and not hit.is_ancestor(self._panel)):
            self.close()

    def _cycle_category(self, delta: int) -> bool:
        if not self._cat_order:
            return False
        try:
            idx = self._cat_order.index(self._active_category)
        except ValueError:
            idx = 0
        nxt = self._cat_order[(idx + delta) % len(self._cat_order)]
        btn = self._cat_buttons.get(nxt)
        if btn is not None and btn.get_visible():
            btn.set_active(True)
            return True
        return False

    def _visible_grid_children(self) -> list[Gtk.FlowBoxChild]:
        if self._grid_flow is None:
            return []
        out: list[Gtk.FlowBoxChild] = []
        child = self._grid_flow.get_first_child()
        while child is not None:
            if isinstance(child, Gtk.FlowBoxChild) and child.get_child_visible():
                out.append(child)
            child = child.get_next_sibling()
        return out

    def _first_visible_grid_child(self) -> Gtk.FlowBoxChild | None:
        if self._grid_flow is None:
            return None
        child = self._grid_flow.get_first_child()
        while child is not None:
            if isinstance(child, Gtk.FlowBoxChild) and child.get_child_visible():
                return child
            child = child.get_next_sibling()
        return None

    def _navigable_tiles(self) -> list[tuple[Gtk.FlowBox, Gtk.FlowBoxChild]]:
        out: list[tuple[Gtk.FlowBox, Gtk.FlowBoxChild]] = []
        if (
            self._pinned_section is not None
            and self._pinned_section.get_visible()
            and self._pinned_flow is not None
        ):
            child = self._pinned_flow.get_first_child()
            while child is not None:
                if isinstance(child, Gtk.FlowBoxChild) and child.get_child_visible():
                    out.append((self._pinned_flow, child))
                child = child.get_next_sibling()
        if self._grid_flow is not None:
            for child in self._visible_grid_children():
                out.append((self._grid_flow, child))
        return out

    def _step_selection(self, delta: int) -> bool:
        tiles = self._navigable_tiles()
        if not tiles:
            return False
        cur = self._focused_tile_child()
        children = [c for _fb, c in tiles]
        if cur in children:
            idx = (children.index(cur) + delta) % len(tiles)
        else:
            idx = 0 if delta >= 0 else len(tiles) - 1
        flow, target = tiles[idx]
        flow.select_child(target)
        target.grab_focus()
        return True

    def _on_key_pressed(self, _ctrl, keyval: int, _keycode: int, state: Gdk.ModifierType) -> bool:
        if self._popover_open:
            return False
        in_search = self._is_search_focused()
        ctrl_on = bool(state & Gdk.ModifierType.CONTROL_MASK)
        shift_on = bool(state & Gdk.ModifierType.SHIFT_MASK)

        if keyval == Gdk.KEY_Escape:
            if self._search_entry and self._search_entry.get_text():
                self._search_entry.set_text("")
                self._search_entry.grab_focus()
                return True
            self.close()
            return True

        # Ctrl+1..9 instant launch of visible apps
        if ctrl_on and Gdk.KEY_1 <= keyval <= Gdk.KEY_9:
            idx = keyval - Gdk.KEY_1
            vis = self._visible_grid_children()
            if 0 <= idx < len(vis):
                app = self._tile_apps.get(vis[idx])
                if app is not None:
                    self._launch_app(app)
                    return True

        # Ctrl+J / Ctrl+N and Ctrl+K / Ctrl+P navigation
        if ctrl_on and keyval in (Gdk.KEY_j, Gdk.KEY_J, Gdk.KEY_n, Gdk.KEY_N):
            return self._step_selection(1)
        if ctrl_on and keyval in (Gdk.KEY_k, Gdk.KEY_K, Gdk.KEY_p, Gdk.KEY_P):
            return self._step_selection(-1)

        if keyval == Gdk.KEY_Tab:
            if self._current_query:
                return self._step_selection(1)
            if self._cat_order:
                return self._cycle_category(1)
        if keyval == Gdk.KEY_ISO_Left_Tab:
            if self._current_query:
                return self._step_selection(-1)
            if self._cat_order:
                return self._cycle_category(-1)

        if keyval == Gdk.KEY_Down and in_search:
            if (
                self._pinned_section is not None
                and self._pinned_section.get_visible()
                and self._pinned_flow is not None
            ):
                p_first = self._pinned_flow.get_child_at_index(0)
                if p_first is not None:
                    self._pinned_flow.select_child(p_first)
                    p_first.grab_focus()
                    return True
            first = self._first_visible_grid_child()
            if first is not None and self._grid_flow is not None:
                self._grid_flow.select_child(first)
                first.grab_focus()
                return True

        # Menu key or Ctrl+Return opens context/actions menu on focused or primary tile
        if keyval == Gdk.KEY_Menu or (ctrl_on and keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter)):
            focused_child = self._focused_tile_child() or self._primary_child or self._first_visible_grid_child()
            if focused_child is not None:
                app = self._tile_apps.get(focused_child)
                tile_box = focused_child.get_child()
                if app is not None and tile_box is not None:
                    self._open_tile_popover(app, tile_box, 16, 16)
                    return True
            return True

        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and in_search and not ctrl_on:
            self._activate_primary_result(in_terminal=shift_on)
            return True

        # Backspace while browsing grid jumps back into search
        if keyval == Gdk.KEY_BackSpace and not in_search and self._search_entry is not None:
            cur = self._search_entry.get_text()
            self._search_entry.grab_focus()
            if cur:
                self._search_entry.set_text(cur[:-1])
            self._search_entry.set_position(-1)
            return True

        # Redirect printable character presses back to the search box when browsing the grid
        if (
            self._search_entry is not None
            and not in_search
            and keyval != Gdk.KEY_space
            and not (state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.ALT_MASK | Gdk.ModifierType.SUPER_MASK))
        ):
            uni = Gdk.keyval_to_unicode(keyval)
            if uni and chr(uni).isprintable():
                self._search_entry.grab_focus()
                cur = self._search_entry.get_text()
                self._search_entry.set_text(cur + chr(uni))
                self._search_entry.set_position(-1)
                return True
        return False

    def _on_search_changed(self, _entry: Gtk.SearchEntry) -> None:
        if self._syncing_search:
            return
        self._refresh_view()

    def _on_search_activate(self, _entry: Gtk.SearchEntry) -> None:
        self._activate_primary_result(in_terminal=False)

    def _on_category_toggled(self, btn: Gtk.ToggleButton, cat_key: str) -> None:
        if self._syncing_cats:
            return
        if not btn.get_active():
            if self._active_category == cat_key:
                self._syncing_cats = True
                btn.set_active(True)
                self._syncing_cats = False
            return
        self._active_category = cat_key
        self._syncing_cats = True
        for k, other in self._cat_buttons.items():
            if k != cat_key and other.get_active():
                other.set_active(False)
        self._syncing_cats = False
        self._reset_scroll()
        self._refresh_view()

    def _make_app_tile(self, app: apps_index.DesktopApp) -> Gtk.FlowBoxChild:
        dcfg = self.daemon.cfg.get("drawer") or {}
        is_list = str(dcfg.get("view_mode", "grid")).lower() == "list"
        icon_size = max(24, int(dcfg.get("icon_size", 32 if is_list else 64)))
        tile_width = max(84, int(dcfg.get("tile_width", 132)))
        show_labels = bool(dcfg.get("show_labels", True))
        show_desc = bool(dcfg.get("show_descriptions", is_list))

        child = Gtk.FlowBoxChild()
        child.add_css_class("drawer-app-child")

        if is_list:
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            box.add_css_class("drawer-app-tile")
            box.add_css_class("list-tile")
            box.set_hexpand(True)

            img = Gtk.Image.new_from_gicon(app.icon) if app.icon is not None else Gtk.Image.new_from_icon_name("application-x-executable-symbolic")
            img.set_pixel_size(min(icon_size, 48))
            img.add_css_class("drawer-app-icon")
            box.append(img)

            text_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            text_col.set_hexpand(True)
            text_col.set_valign(Gtk.Align.CENTER)

            lbl = Gtk.Label(label=app.name)
            lbl.add_css_class("drawer-app-label")
            lbl.set_halign(Gtk.Align.START)
            lbl.set_ellipsize(Pango.EllipsizeMode.END)
            text_col.append(lbl)

            if show_desc and (app.description or app.generic_name):
                desc = Gtk.Label(label=app.description or app.generic_name)
                desc.add_css_class("drawer-app-desc")
                desc.set_halign(Gtk.Align.START)
                desc.set_ellipsize(Pango.EllipsizeMode.END)
                text_col.append(desc)

            box.append(text_col)
        else:
            font_size = max(10, int(dcfg.get("font_size", 13)))
            max_chars = max(8, int((tile_width - 22) / max(6.5, font_size * 0.58)))

            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            box.add_css_class("drawer-app-tile")
            box.set_size_request(tile_width, -1)
            box.set_halign(Gtk.Align.CENTER)
            box.set_valign(Gtk.Align.FILL)

            img = Gtk.Image.new_from_gicon(app.icon) if app.icon is not None else Gtk.Image.new_from_icon_name("application-x-executable-symbolic")
            img.set_pixel_size(icon_size)
            img.add_css_class("drawer-app-icon")
            box.append(img)

            if show_labels:
                lbl = Gtk.Label(label=app.name)
                lbl.add_css_class("drawer-app-label")
                lbl.set_justify(Gtk.Justification.CENTER)
                lbl.set_ellipsize(Pango.EllipsizeMode.END)
                lbl.set_max_width_chars(max_chars)
                lbl.set_lines(2)
                lbl.set_wrap(True)
                lbl.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
                box.append(lbl)

            if show_desc and app.description:
                desc = Gtk.Label(label=app.description)
                desc.add_css_class("drawer-app-desc")
                desc.set_justify(Gtk.Justification.CENTER)
                desc.set_ellipsize(Pango.EllipsizeMode.END)
                desc.set_max_width_chars(max(10, int(max_chars * 1.2)))
                box.append(desc)

        tip = app.name if not app.description else f"{app.name}\n{app.description}"
        box.set_tooltip_text(tip)

        rclick = Gtk.GestureClick()
        rclick.set_button(3)
        rclick.connect("pressed", self._on_tile_right_click, app, box)
        box.add_controller(rclick)

        child.set_child(box)
        self._tile_apps[child] = app
        return child

    def _on_tile_right_click(self, _gesture, _n_press, x: float, y: float, app: apps_index.DesktopApp, parent: Gtk.Widget) -> None:
        self._open_tile_popover(app, parent, int(x), int(y))

    def _open_tile_popover(self, app: apps_index.DesktopApp, parent: Gtk.Widget, x: int, y: int) -> None:
        dcfg = self.daemon.cfg.setdefault("drawer", {})
        pinned = list(dcfg.get("pinned_apps") or [])
        is_pinned = app.app_id in pinned

        self._dismiss_active_popover()
        pop = Gtk.Popover()
        pop.set_parent(parent)
        pop.add_css_class("drawer-context-popover")
        self._popover_open = True
        self._active_popover = pop
        pop_state = {"scheduled": False, "done": False}

        def _do_unparent() -> bool:
            if self._active_popover is pop:
                self._active_popover = None
                self._popover_open = False
            if not pop_state["done"]:
                pop_state["done"] = True
                try:
                    if pop.get_parent() is not None:
                        pop.unparent()
                except Exception:
                    pass
            return False

        def _schedule_unparent(_p=None) -> None:
            if not pop_state["scheduled"]:
                pop_state["scheduled"] = True
                GLib.idle_add(_do_unparent)

        pop.connect("closed", _schedule_unparent)
        rect = Gdk.Rectangle()
        rect.x = x
        rect.y = y
        rect.width = 1
        rect.height = 1
        pop.set_pointing_to(rect)

        menu_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)

        def _make_ctx_btn(label: str, cb) -> Gtk.Button:
            b = Gtk.Button()
            lbl = Gtk.Label(label=label)
            lbl.set_xalign(0.0)
            b.set_child(lbl)
            b.add_css_class("flat")
            b.add_css_class("drawer-ctx-btn")
            b.set_halign(Gtk.Align.FILL)
            b.connect("clicked", lambda _b: (pop.popdown(), _schedule_unparent(), GLib.idle_add(lambda: (cb(), False)[-1])))
            return b

        menu_box.append(_make_ctx_btn(f"Launch {app.name}", lambda: self._launch_app(app)))

        if dcfg.get("show_desktop_actions", True) and app.actions:
            sep1 = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
            sep1.add_css_class("drawer-section-sep")
            menu_box.append(sep1)
            for act in app.actions[:6]:
                menu_box.append(_make_ctx_btn(act.name, lambda aid=act.action_id: self._launch_action(app, aid)))

        sep2 = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep2.add_css_class("drawer-section-sep")
        menu_box.append(sep2)
        menu_box.append(_make_ctx_btn("Unpin from Top" if is_pinned else "Pin to Top", lambda: self._toggle_pin(app.app_id)))
        menu_box.append(_make_ctx_btn("Hide from Drawer", lambda: self._hide_app(app.app_id)))

        pop.set_child(menu_box)
        pop.popup()

    def _toggle_pin(self, app_id: str) -> None:
        dcfg = self.daemon.cfg.setdefault("drawer", {})
        pinned = list(dcfg.get("pinned_apps") or [])
        if app_id in pinned:
            pinned.remove(app_id)
        else:
            pinned.append(app_id)
        dcfg["pinned_apps"] = pinned
        try:
            config_mod.save_config(self.daemon.cfg)
        except OSError as e:
            log.warning("Failed to save config after toggling pin: %s", e)
        self._refresh_view()
        if self._search_entry is not None and self._focused_tile_child() is None:
            self._search_entry.grab_focus()

    def _hide_app(self, app_id: str) -> None:
        dcfg = self.daemon.cfg.setdefault("drawer", {})
        hidden = list(dcfg.get("hidden_apps") or [])
        if app_id not in hidden:
            hidden.append(app_id)
        dcfg["hidden_apps"] = hidden
        pinned = list(dcfg.get("pinned_apps") or [])
        if app_id in pinned:
            pinned.remove(app_id)
            dcfg["pinned_apps"] = pinned
        try:
            config_mod.save_config(self.daemon.cfg)
        except OSError as e:
            log.warning("Failed to save config after hiding app: %s", e)
        self._refresh_view()
        if self._search_entry is not None and self._focused_tile_child() is None:
            self._search_entry.grab_focus()

    def _clear_flowbox(self, fb: Gtk.FlowBox | None) -> None:
        if fb is None:
            return
        child = fb.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self._tile_apps.pop(child, None)
            fb.remove(child)
            child = nxt

    def _rebuild_tile_cache(self) -> None:
        self._clear_flowbox(self._grid_flow)
        self._grid_tiles.clear()
        self._primary_child = None
        if self._grid_flow is None:
            return
        for app in self.daemon.apps:
            child = self._make_app_tile(app)
            self._grid_tiles.append((child, app))
            self._grid_flow.append(child)

    def _update_category_visibility(self, hidden: set[str]) -> None:
        """Hide empty categories so minimal Arch installs never show dead tabs."""
        if not self._cat_buttons:
            self._cat_order = []
            return
        populated: set[str] = {"all"}
        for app in self.daemon.apps:
            if app.app_id in hidden:
                continue
            for c in app.categories:
                populated.add(c)

        order: list[str] = []
        for cat_key, _lbl, _ic in CATEGORY_DEFS:
            btn = self._cat_buttons.get(cat_key)
            if btn is None:
                continue
            vis = cat_key in populated
            btn.set_visible(vis)
            if vis:
                order.append(cat_key)
        self._cat_order = order

        if self._active_category not in populated:
            self._active_category = "all"
            self._syncing_cats = True
            for k, btn in self._cat_buttons.items():
                btn.set_active(k == "all")
            self._syncing_cats = False

    def _filter_grid_child(self, child: Gtk.FlowBoxChild) -> bool:
        app = self._tile_apps.get(child)
        if app is None:
            return False
        return self._match_scores.get(app.app_id, 0) > 0

    def _sort_grid_children(self, child1: Gtk.FlowBoxChild, child2: Gtk.FlowBoxChild) -> int:
        app1 = self._tile_apps.get(child1)
        app2 = self._tile_apps.get(child2)
        if app1 is None or app2 is None:
            return 0
        s1 = self._match_scores.get(app1.app_id, 0)
        s2 = self._match_scores.get(app2.app_id, 0)
        if s1 != s2:
            return -1 if s1 > s2 else 1
        dcfg = self.daemon.cfg.get("drawer") or {}
        if dcfg.get("sort_mode", "alpha") == "usage":
            u1 = self.daemon.usage_counts.get(app1.app_id, 0)
            u2 = self.daemon.usage_counts.get(app2.app_id, 0)
            if u1 != u2:
                return -1 if u1 > u2 else 1
        n1 = app1.name.lower()
        n2 = app2.name.lower()
        return -1 if n1 < n2 else (1 if n1 > n2 else 0)

    def _update_quick_action(self, query: str, visible_apps: int, top_app: apps_index.DesktopApp | None) -> None:
        if self._quick_action_btn is None:
            return
        self._quick_action_cb = None
        self._quick_action_term_cb = None
        self._quick_action_primary = False
        dcfg = self.daemon.cfg.get("drawer") or {}
        q = (query or "").strip()
        if not q:
            self._quick_action_btn.set_visible(False)
            return

        if dcfg.get("enable_calculator", True):
            math_res = quick_actions.evaluate_math(q)
            if math_res is not None:
                self._quick_action_icon.set_from_icon_name("accessories-calculator-symbolic")
                self._quick_action_title.set_text(f"= {math_res}")
                self._quick_action_sub.set_text("Copy result to clipboard")
                self._quick_action_hint.set_text("Enter")

                def _copy_res(val=math_res):
                    display = Gdk.Display.get_default()
                    if display:
                        display.get_clipboard().set(val)
                    self.close()

                self._quick_action_cb = _copy_res
                self._quick_action_primary = True
                self._quick_action_btn.set_visible(True)
                return

        if dcfg.get("enable_run_command", True):
            parsed = quick_actions.parse_run_command(q)
            if parsed is not None:
                disp, argv, in_term = parsed
                self._quick_action_icon.set_from_icon_name("utilities-terminal-symbolic")
                if in_term:
                    self._quick_action_title.set_text(f"Run in Terminal: {disp}")
                    self._quick_action_sub.set_text("Launch inside your default terminal")
                    self._quick_action_hint.set_text("Enter")
                    self._quick_action_cb = lambda cmd=argv: self._run_quick_cmd(cmd, in_terminal=True)
                else:
                    self._quick_action_title.set_text(f"Run: {disp}")
                    self._quick_action_sub.set_text("Execute directly or press Shift+Enter for Terminal")
                    self._quick_action_hint.set_text("Enter / Shift+Enter")
                    self._quick_action_cb = lambda cmd=argv: self._run_quick_cmd(cmd, in_terminal=False)
                    self._quick_action_term_cb = lambda cmd=argv: self._run_quick_cmd(cmd, in_terminal=True)
                self._quick_action_primary = True
                self._quick_action_btn.set_visible(True)
                return

            if visible_apps == 0:
                direct = quick_actions.can_run_direct_command(q)
                if direct is not None:
                    self._quick_action_icon.set_from_icon_name("utilities-terminal-symbolic")
                    self._quick_action_title.set_text(f"Run command: {q}")
                    self._quick_action_sub.set_text("Found in PATH (Shift+Enter runs in Terminal)")
                    self._quick_action_hint.set_text("Enter / Shift+Enter")
                    self._quick_action_cb = lambda cmd=direct: self._run_quick_cmd(cmd, in_terminal=False)
                    self._quick_action_term_cb = lambda cmd=direct: self._run_quick_cmd(cmd, in_terminal=True)
                    self._quick_action_primary = True
                    self._quick_action_btn.set_visible(True)
                    return

        # Surface matching Freedesktop Desktop Action when query targets an action name
        if dcfg.get("show_desktop_actions", True) and top_app is not None:
            matched_act = apps_index.find_matching_action(top_app, q)
            if matched_act is not None:
                self._quick_action_icon.set_from_icon_name("media-playback-start-symbolic")
                self._quick_action_title.set_text(f"{top_app.name}: {matched_act.name}")
                self._quick_action_sub.set_text("Desktop Action")
                self._quick_action_hint.set_text("Click or Enter")
                self._quick_action_cb = lambda a=top_app, aid=matched_act.action_id: self._launch_action(a, aid)
                self._quick_action_primary = True
                self._quick_action_btn.set_visible(True)
                return

        self._quick_action_btn.set_visible(False)

    def _run_quick_cmd(self, cmd: list[str], in_terminal: bool = False) -> None:
        ok = apps_index.launch_in_terminal(cmd) if in_terminal else wm.run_detached(cmd)
        if ok:
            self.close()
        elif self._quick_action_sub is not None:
            self._quick_action_sub.set_text(
                "No supported terminal emulator found on PATH"
                if in_terminal
                else "Command not found or failed to launch"
            )

    def _on_quick_action_clicked(self, _btn) -> None:
        if callable(self._quick_action_cb):
            self._quick_action_cb()

    def _set_primary_highlight(self, child: Gtk.FlowBoxChild | None) -> None:
        if self._primary_child is not None:
            self._primary_child.remove_css_class("primary-match")
        self._primary_child = child
        if child is not None:
            child.add_css_class("primary-match")

    def _refresh_view(self) -> None:
        if self._grid_flow is None:
            return

        dcfg = self.daemon.cfg.get("drawer") or {}
        query = self._search_entry.get_text().strip() if self._search_entry else ""
        self._current_query = query
        hidden = set(dcfg.get("hidden_apps") or [])
        pinned_ids = list(dcfg.get("pinned_apps") or [])

        self._update_category_visibility(hidden)

        self._clear_flowbox(self._pinned_flow)
        show_pinned = bool(dcfg.get("show_pinned", True)) and not query and self._active_category == "all"
        pinned_apps: list[apps_index.DesktopApp] = []
        if show_pinned and pinned_ids:
            by_id = {a.app_id: a for a in self.daemon.apps if a.app_id not in hidden}
            for pid in pinned_ids:
                if pid in by_id:
                    pinned_apps.append(by_id[pid])

        if self._pinned_section is not None and self._pinned_flow is not None:
            if pinned_apps:
                for app in pinned_apps:
                    self._pinned_flow.append(self._make_app_tile(app))
                self._pinned_section.set_visible(True)
            else:
                self._pinned_section.set_visible(False)

        self._unselect_all_flows()
        self._reset_scroll()

        self._match_scores.clear()
        visible_count = 0
        cat = self._active_category
        usage = self.daemon.usage_counts

        for app in self.daemon.apps:
            if app.app_id in hidden:
                continue
            if not query and cat != "all" and cat not in app.categories:
                continue
            score = apps_index.score_app_match(app, query, usage if query else None)
            if score > 0:
                self._match_scores[app.app_id] = score
                visible_count += 1

        self._grid_flow.invalidate_filter()
        self._grid_flow.invalidate_sort()

        first_vis = self._first_visible_grid_child()
        top_app = self._tile_apps.get(first_vis) if first_vis is not None else None
        self._update_quick_action(query, visible_count, top_app)
        self._set_primary_highlight(
            first_vis if (query and not self._quick_action_primary and self._is_search_focused()) else None
        )
        has_qa = bool(self._quick_action_btn and self._quick_action_btn.get_visible())

        if self._empty_box is not None:
            self._empty_box.set_visible(visible_count == 0 and not has_qa)

        if self._count_lbl is not None:
            self._count_lbl.set_text(f"{visible_count} app" if visible_count == 1 else f"{visible_count} apps")

    def _on_flow_child_activated(self, _flow: Gtk.FlowBox, child: Gtk.FlowBoxChild) -> None:
        app = self._tile_apps.get(child)
        if app is not None:
            self._launch_app(app)

    def _activate_primary_result(self, in_terminal: bool = False) -> None:
        if in_terminal and callable(self._quick_action_term_cb):
            self._quick_action_term_cb()
            return
        if self._quick_action_primary and callable(self._quick_action_cb):
            self._quick_action_cb()
            return
        first = self._first_visible_grid_child()
        if first is not None:
            if not self._current_query:
                if self._grid_flow is not None:
                    self._grid_flow.select_child(first)
                first.grab_focus()
                return
            app = self._tile_apps.get(first)
            if app is not None:
                self._launch_app(app)
                return
        if callable(self._quick_action_cb):
            self._quick_action_cb()

    def _launch_app(self, app: apps_index.DesktopApp) -> None:
        dcfg = self.daemon.cfg.get("drawer") or {}
        launched = apps_index.launch_desktop_app(app)
        if launched:
            self.daemon.usage_counts[app.app_id] = self.daemon.usage_counts.get(app.app_id, 0) + 1
        if launched and dcfg.get("close_on_launch", True):
            self.close()

    def _launch_action(self, app: apps_index.DesktopApp, action_id: str) -> None:
        dcfg = self.daemon.cfg.get("drawer") or {}
        launched = apps_index.launch_desktop_action(app, action_id)
        if launched:
            self.daemon.usage_counts[app.app_id] = self.daemon.usage_counts.get(app.app_id, 0) + 1
        if launched and dcfg.get("close_on_launch", True):
            self.close()

    def _on_open_studio_clicked(self, _btn) -> None:
        self.close()
        wm.run_detached(config_mod.get_exec_command_for_studio())

    def _on_power_action_clicked(self, btn: Gtk.Button, key: str, label: str, needs_confirm: bool, plbl: Gtk.Label, fn) -> None:
        dcfg = self.daemon.cfg.get("drawer") or {}
        if needs_confirm and dcfg.get("confirm_power_actions", True):
            st = self._power_confirm_state
            if st["key"] != key:
                self._reset_power_confirm()
                st["key"] = key
                st["btn"] = btn
                st["label"] = plbl
                st["orig_text"] = label
                st["was_hidden"] = not plbl.get_visible()
                btn.add_css_class("confirm-armed")
                if st["was_hidden"]:
                    plbl.set_text("Confirm?")
                    plbl.set_visible(True)
                else:
                    plbl.set_text(f"Confirm {label}?")
                st["timer"] = GLib.timeout_add(3500, lambda: (self._reset_power_confirm(), False)[-1])
                return
        self._reset_power_confirm()
        self.close()
        fn()

    def _compute_floating_panel_size(self, dcfg: dict, monitor) -> tuple[int, int]:
        panel_width = int(dcfg.get("panel_width", 860))
        panel_height = int(dcfg.get("panel_height", 620))
        margin = max(0, int(dcfg.get("edge_margin", 14)))
        eff_w, eff_h = panel_width, panel_height
        geom_mon = monitor
        if geom_mon is None:
            display = Gdk.Display.get_default()
            if display is not None:
                monitors = display.get_monitors()
                if monitors.get_n_items() > 0:
                    geom_mon = monitors.get_item(0)
        if geom_mon is not None:
            geom = geom_mon.get_geometry()
            if geom.width > 0 and geom.height > 0:
                eff_w = min(panel_width, max(360, geom.width - 2 * margin))
                eff_h = min(panel_height, max(300, geom.height - 2 * margin))
        return eff_w, eff_h

    def open(self) -> None:
        if self.daemon.layer_shell_supported:
            display = Gdk.Display.get_default()
            if display is None or display.get_monitors().get_n_items() == 0:
                return
        self._reset_power_confirm()
        changed = self.daemon.refresh_apps_if_changed()

        desired_mon = self._resolve_target_monitor()
        if self.win is None:
            self._build_window(target_monitor=desired_mon)
        else:
            if self.daemon.layer_shell_supported and Gtk4LayerShell is not None and desired_mon != self._current_monitor:
                if self.win.get_visible():
                    self.win.set_visible(False)
                Gtk4LayerShell.set_monitor(self.win, desired_mon)
                self._current_monitor = desired_mon
                dcfg = self.daemon.cfg.get("drawer") or {}
                if self._panel is not None and dcfg.get("layout_mode", "fullscreen") == "floating":
                    eff_w, eff_h = self._compute_floating_panel_size(dcfg, desired_mon)
                    self._panel.set_size_request(eff_w, eff_h)
            if changed:
                self._rebuild_tile_cache()

        if self.win is None:
            return

        self._active_category = "all"
        self._syncing_cats = True
        for k, btn in self._cat_buttons.items():
            btn.set_active(k == "all")
        self._syncing_cats = False

        if self._search_entry is not None:
            self._syncing_search = True
            self._search_entry.set_text("")
            self._syncing_search = False

        self._unselect_all_flows()
        self._reset_scroll()
        self._refresh_view()
        self._was_active_since_open = False
        self._is_open = True
        self.win.set_visible(True)
        self.win.present()
        if self._search_entry is not None:
            GLib.idle_add(self._focus_search)

    def _focus_search(self) -> bool:
        if self._search_entry is not None and self.is_open:
            self._search_entry.grab_focus()
        return False

    def close(self) -> None:
        self._dismiss_active_popover()
        self._reset_power_confirm()
        self._is_open = False
        if self.win is not None:
            self.win.set_visible(False)

    def toggle(self) -> None:
        if self.is_open:
            self.close()
        else:
            self.open()


class DrawerDaemonApp(Adw.Application):
    """Resident GTK4 application holding the layer shell drawer overlay and IPC socket."""

    def __init__(self, open_on_start: bool = False):
        super().__init__(
            application_id=DAEMON_APP_ID,
            flags=Gio.ApplicationFlags.NON_UNIQUE,
        )
        self._open_on_start = open_on_start
        self.instance_id = uuid.uuid4().hex[:12]
        self._code_fingerprint = ipc.get_code_fingerprint()
        self.wm_id = wm.detect_wm()
        self.layer_shell_supported = False
        self.cfg: dict = config_mod.load_config()
        self.apps: list[apps_index.DesktopApp] = []
        self.usage_counts: dict[str, int] = {}
        self._apps_dir_sig: tuple[tuple[str, int], ...] = ()
        self.drawer_css_provider = Gtk.CssProvider()
        self.custom_css_provider = Gtk.CssProvider()
        self.custom_css_provider.connect("parsing-error", self._on_custom_css_error)
        self.overlay: DrawerOverlayWindow | None = None
        self.ipc_server: ipc.IpcServer | None = None
        self._reexec_requested = False

    def _on_custom_css_error(self, _provider, section, error) -> None:
        line_info = ""
        try:
            loc = section.get_start_location()
            line_info = f" (line {loc.lines + 1})"
        except Exception:
            pass
        log.warning("Custom CSS parse error%s: %s", line_info, error.message)

    def do_activate(self) -> None:
        self.ipc_server = ipc.IpcServer(self._handle_ipc)
        try:
            self.ipc_server.start()
        except (RuntimeError, OSError) as e:
            log.warning("%s", e)
            self.ipc_server = None
            self.quit()
            return

        self.hold()
        self.wm_id = wm.detect_wm()
        self.layer_shell_supported = bool(Gtk4LayerShell is not None and Gtk4LayerShell.is_supported())

        display = Gdk.Display.get_default()
        if display:
            Gtk.StyleContext.add_provider_for_display(
                display,
                self.drawer_css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
            )
            Gtk.StyleContext.add_provider_for_display(
                display,
                self.custom_css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_USER,
            )

        self._refresh_apps_index()
        self._apply_css()
        self.overlay = DrawerOverlayWindow(self)
        self.overlay._build_window()

        try:
            if GLibUnix is not None and hasattr(GLibUnix, "signal_add"):
                GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, self._on_signal_quit)
                GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, self._on_signal_quit)
            else:
                GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, self._on_signal_quit)
                GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, self._on_signal_quit)
        except Exception:
            pass

        if self._open_on_start:
            GLib.idle_add(self._idle_open)

    def _on_signal_quit(self, *_args) -> bool:
        self.quit()
        return False

    def _refresh_apps_index(self) -> None:
        self.apps = apps_index.load_desktop_apps()
        self.usage_counts = apps_index.load_usage_counts()
        self._apps_dir_sig = apps_index.get_desktop_dirs_signature()

    def refresh_apps_if_changed(self) -> bool:
        sig = apps_index.get_desktop_dirs_signature()
        if sig != self._apps_dir_sig:
            self._refresh_apps_index()
            return True
        return False

    def _apply_css(self) -> None:
        dcfg = self.cfg.get("drawer") or {}
        theme_key = (self.cfg.get("ui") or {}).get("theme", "default")
        is_light = styles._contrast_fg(dcfg.get("bg_color", "#1a1b26")) == "#111111"
        Adw.StyleManager.get_default().set_color_scheme(
            Adw.ColorScheme.FORCE_LIGHT if is_light else Adw.ColorScheme.FORCE_DARK
        )
        self.drawer_css_provider.load_from_string(styles.build_drawer_css(dcfg, theme_key))
        custom_css = str(self.cfg.get("custom_css", "") or "")
        self.custom_css_provider.load_from_string(custom_css)

    def _idle_open(self) -> bool:
        if self.overlay:
            self.overlay.open()
        return False

    def _idle_close(self) -> bool:
        if self.overlay:
            self.overlay.close()
        return False

    def _idle_toggle(self) -> bool:
        if self.overlay:
            self.overlay.toggle()
        return False

    def _idle_reload(self) -> bool:
        self.cfg = config_mod.load_config()
        self._refresh_apps_index()
        self._apply_css()
        if self.overlay:
            self.overlay.rebuild()
        return False

    def _idle_stop(self) -> bool:
        if self.overlay:
            self.overlay.destroy()
        self.quit()
        return False

    def _idle_reexec(self) -> bool:
        self._reexec_requested = True
        if self.overlay:
            self.overlay.destroy()
        self.quit()
        return False

    def _handle_ipc(self, cmd: str) -> dict:
        if cmd == "ping":
            return {"ok": True}
        if cmd == "status":
            return {
                "ok": True,
                "wm": self.wm_id,
                "layer_shell": self.layer_shell_supported,
                "visible": bool(self.overlay and self.overlay._is_open),
                "apps_count": len(self.apps),
                "layout_mode": (self.cfg.get("drawer") or {}).get("layout_mode", "fullscreen"),
                "instance_id": self.instance_id,
                "code_fingerprint": self._code_fingerprint,
                "src_dir": os.path.dirname(os.path.abspath(__file__)),
            }
        if cmd == "toggle":
            GLib.idle_add(self._idle_toggle)
            return {"ok": True}
        if cmd == "open":
            GLib.idle_add(self._idle_open)
            return {"ok": True}
        if cmd == "close":
            GLib.idle_add(self._idle_close)
            return {"ok": True}
        if cmd == "reload":
            GLib.idle_add(self._idle_reload)
            return {"ok": True}
        if cmd == "reexec":
            GLib.idle_add(self._idle_reexec)
            return {"ok": True}
        if cmd == "stop":
            GLib.idle_add(self._idle_stop)
            return {"ok": True}
        return {"ok": False, "error": f"unknown command: {cmd}"}

    def do_shutdown(self) -> None:
        if self.ipc_server is not None:
            self.ipc_server.stop()
            self.ipc_server = None
        if self.overlay is not None:
            self.overlay.destroy()
            self.overlay = None
        Adw.Application.do_shutdown(self)


def _configure_daemon_logging() -> None:
    fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stderr)]
    try:
        log_path = ipc.get_daemon_log_path()
        stderr_is_log = False
        try:
            if os.path.exists(log_path):
                stderr_is_log = os.path.samefile(sys.stderr.fileno(), log_path)
        except (OSError, ValueError):
            stderr_is_log = False
        if not stderr_is_log:
            handlers.append(
                logging.handlers.RotatingFileHandler(
                    log_path,
                    maxBytes=262_144,
                    backupCount=1,
                    encoding="utf-8",
                )
            )
    except OSError:
        pass
    logging.basicConfig(level=logging.INFO, format=fmt, handlers=handlers, force=True)


def run_daemon(argv: list[str], open_on_start: bool = False) -> int:
    _configure_daemon_logging()
    app = DrawerDaemonApp(open_on_start=open_on_start)
    rc = app.run(argv)
    if app._reexec_requested:
        cmd = config_mod.get_exec_command_for_daemon()
        env = dict(os.environ)
        so_path = ipc._find_layer_shell_so()
        if so_path and "libgtk4-layer-shell" not in env.get("LD_PRELOAD", ""):
            cur = env.get("LD_PRELOAD", "")
            env["LD_PRELOAD"] = f"{so_path}:{cur}" if cur else so_path
            env["LAUNCHER_GTK_PRELOADED"] = "1"
        os.execvpe(cmd[0], cmd, env)
    return rc
