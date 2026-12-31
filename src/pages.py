"""Studio GUI pages for launcher-gtk."""
from gi.repository import Adw, Gdk, GLib, Gtk

import apps_index
import config as config_mod
import css_conflicts
from constants import (
    APP_ID,
    APP_NAME,
    APP_VER,
    CONFIG_PATH,
    CSS_SNIPPETS,
    CUSTOM_CSS_PATH,
    DRAWER_COLOR_SCHEMES,
    LAYOUT_PRESETS,
    REPO_URL,
    make_default_drawer_config,
)
from widgets import (
    DrawerPreviewCard,
    _build_monitor_card,
    _build_section_header,
    build_color_row,
    build_color_scheme_card,
    build_font_row,
    build_preset_card,
    build_slider_row,
    set_card_conflict,
    set_color_button_hex,
    set_font_button_family,
    set_row_conflict,
    set_row_icon,
)


def _wrap_page_box(max_width: int = 1000) -> tuple[Gtk.ScrolledWindow, Gtk.Box]:
    scroll = Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroll.set_vexpand(True)

    clamp = Adw.Clamp()
    clamp.set_maximum_size(max_width)
    clamp.set_margin_top(24)
    clamp.set_margin_bottom(32)
    clamp.set_margin_start(16)
    clamp.set_margin_end(16)

    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    clamp.set_child(box)
    scroll.set_child(clamp)
    return scroll, box


# ── Overview Page ──────────────────────────────────────────────────────────────


def _build_overview_page(app) -> Gtk.Widget:
    scroll, box = _wrap_page_box()

    hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    hero.add_css_class("hero-box")

    hero_top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
    hero_top.set_hexpand(True)

    hero_icon = Gtk.Image.new_from_icon_name(APP_ID)
    hero_icon.set_pixel_size(48)
    hero_icon.add_css_class("hero-icon")
    hero_top.append(hero_icon)

    title_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    title_col.set_valign(Gtk.Align.CENTER)
    title_col.set_hexpand(True)

    lbl_title = Gtk.Label(label=APP_NAME)
    lbl_title.add_css_class("hero-title")
    lbl_title.set_halign(Gtk.Align.START)
    title_col.append(lbl_title)

    lbl_sub = Gtk.Label(label="Native GTK4 Wayland application drawer and visual studio")
    lbl_sub.add_css_class("hero-subtitle")
    lbl_sub.set_halign(Gtk.Align.START)
    lbl_sub.set_wrap(True)
    lbl_sub.set_xalign(0)
    title_col.append(lbl_sub)
    hero_top.append(title_col)

    status_pill = Gtk.Label(label="STOPPED")
    status_pill.add_css_class("live-status-pill")
    status_pill.add_css_class("off")
    status_pill.set_halign(Gtk.Align.END)
    status_pill.set_valign(Gtk.Align.CENTER)
    app.overview_status_pill = status_pill
    hero_top.append(status_pill)
    hero.append(hero_top)

    btn_open = Gtk.Button(label="Open Drawer")
    btn_open.add_css_class("apply-btn")
    btn_open.set_hexpand(True)
    btn_open.set_margin_top(4)
    btn_open.set_tooltip_text("Toggle the live Wayland app drawer overlay now")
    btn_open.connect("clicked", lambda _b: app.on_open_drawer())
    hero.append(btn_open)

    actions_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
    actions_row.set_homogeneous(True)

    btn_start = Gtk.Button(label="Start Daemon")
    btn_start.add_css_class("preset-btn")
    btn_start.add_css_class("btn-power-saving")
    btn_start.set_tooltip_text("Start the resident background daemon for instant keybind toggling")
    btn_start.connect("clicked", lambda _b: app.on_start_daemon())
    app.btn_start_daemon = btn_start
    actions_row.append(btn_start)

    btn_reload = Gtk.Button(label="Reload Live")
    btn_reload.add_css_class("preset-btn")
    btn_reload.add_css_class("btn-balance")
    btn_reload.set_tooltip_text("Save configuration and reload the running drawer daemon")
    btn_reload.connect("clicked", lambda _b: app.on_reload_daemon())
    actions_row.append(btn_reload)

    btn_stop = Gtk.Button(label="Stop")
    btn_stop.add_css_class("preset-btn")
    btn_stop.add_css_class("btn-max-performance")
    btn_stop.set_tooltip_text("Stop the resident drawer daemon")
    btn_stop.connect("clicked", lambda _b: app.on_stop_daemon())
    app.btn_stop_daemon = btn_stop
    actions_row.append(btn_stop)

    hero.append(actions_row)
    box.append(hero)

    # Status Cards Grid (2x2 matching bar-gtk / cpupower-gtk)
    box.append(_build_section_header("Session Status", "computer-symbolic"))
    cards_grid = Gtk.Grid()
    cards_grid.set_column_spacing(16)
    cards_grid.set_row_spacing(16)
    cards_grid.set_column_homogeneous(True)

    app.card_wm = _build_monitor_card("Compositor", "", "video-display-symbolic", "...", "WAYLAND", "system")
    app.card_monitors = _build_monitor_card("Monitors", "active", "preferences-desktop-display-symbolic", "0", "OUTPUTS", "perf")
    app.card_apps = _build_monitor_card("Visible Apps", "indexed", "view-app-grid-symbolic", "0", "CATALOG", "live")
    app.card_pinned = _build_monitor_card("Pinned Apps", "favorites", "starred-symbolic", "0", "QUICK", "live")

    cards_grid.attach(app.card_wm, 0, 0, 1, 1)
    cards_grid.attach(app.card_monitors, 1, 0, 1, 1)
    cards_grid.attach(app.card_apps, 0, 1, 1, 1)
    cards_grid.attach(app.card_pinned, 1, 1, 1, 1)
    box.append(cards_grid)

    # Live Drawer Preview
    box.append(_build_section_header("Live Preview", "view-reveal-symbolic"))
    preview = DrawerPreviewCard(
        app.cfg.get("drawer") or {},
        (app.cfg.get("ui") or {}).get("theme", "default"),
    )
    app.preview_cards.append(preview)
    box.append(preview)

    # One Click Layout Presets (2x2 grid)
    box.append(_build_section_header("Layout Presets", "view-fullscreen-symbolic"))

    presets_grid = Gtk.Grid()
    presets_grid.set_column_spacing(16)
    presets_grid.set_row_spacing(16)
    presets_grid.set_column_homogeneous(True)
    app.preset_cards = {}
    for idx, (key, info) in enumerate(LAYOUT_PRESETS.items()):
        card = build_preset_card(
            info["label"],
            info["description"],
            info["icon"],
            lambda k=key: app.on_apply_layout_preset(k),
        )
        app.preset_cards[key] = card
        presets_grid.attach(card, idx % 2, idx // 2, 1, 1)
    box.append(presets_grid)

    # WM Keybind & Frosted Glass Blur Reference
    box.append(_build_section_header("Compositor Keybind & Blur Setup", "input-keyboard-symbolic"))

    kb_group = Adw.PreferencesGroup()
    kb_group.set_description("Bind launcher-gtk --toggle to your preferred shortcut, and add the optional blur rule for Frosted Glass.")

    snippets = [
        (
            "Hyprland Keybind",
            "exec-once = launcher-gtk --daemon   |   bind = SUPER, D, exec, launcher-gtk --toggle",
            "exec-once = launcher-gtk --daemon\nbind = SUPER, D, exec, launcher-gtk --toggle",
        ),
        (
            "Hyprland Blur",
            "layerrule = blur on, match:namespace launcher-gtk   |   layerrule = ignore_alpha 0.2, match:namespace launcher-gtk",
            "layerrule = blur on, match:namespace launcher-gtk\nlayerrule = ignore_alpha 0.2, match:namespace launcher-gtk",
        ),
        (
            "Sway Keybind",
            "exec launcher-gtk --daemon   |   bindsym $mod+d exec launcher-gtk --toggle",
            "exec launcher-gtk --daemon\nbindsym $mod+d exec launcher-gtk --toggle",
        ),
        (
            "Niri Keybind",
            'spawn-at-startup "launcher-gtk" "--daemon"   |   Mod+D { spawn "launcher-gtk" "--toggle"; }',
            'spawn-at-startup "launcher-gtk" "--daemon"\nMod+D { spawn "launcher-gtk" "--toggle"; }',
        ),
    ]
    for wm_label, display_text, copy_text in snippets:
        row = Adw.ActionRow()
        row.set_use_markup(False)
        row.set_title(wm_label)
        row.set_subtitle(display_text)
        set_row_icon(row, "utilities-terminal-symbolic")

        btn_copy = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_copy.add_css_class("flat")
        btn_copy.set_valign(Gtk.Align.CENTER)
        btn_copy.set_tooltip_text(f"Copy {wm_label} snippet")

        def _copy(_b, txt=copy_text, label=wm_label):
            display = Gdk.Display.get_default()
            if display:
                display.get_clipboard().set(txt)
                app._show_toast(f"Copied {label} snippet")

        btn_copy.connect("clicked", _copy)
        row.add_suffix(btn_copy)
        kb_group.add(row)

    box.append(kb_group)
    return scroll


# ── Layout & Behavior Page ─────────────────────────────────────────────────────


def _build_layout_page(app) -> Gtk.Widget:
    scroll, box = _wrap_page_box()
    dcfg = app.cfg.setdefault("drawer", {})
    defaults = make_default_drawer_config()

    box.append(_build_section_header("Mode & Placement", "view-fullscreen-symbolic"))
    mode_group = Adw.PreferencesGroup()

    mode_row = Adw.ComboRow()
    mode_row.set_title("Drawer Layout Mode")
    mode_row.set_subtitle("Switch between a fullscreen overlay and a centered or corner anchored floating panel")
    set_row_icon(mode_row, "window-maximize-symbolic")
    mode_keys = ["fullscreen", "floating"]
    mode_row.set_model(Gtk.StringList.new(["Fullscreen Overlay", "Floating Panel"]))
    mode_group.add(mode_row)

    view_row = Adw.ComboRow()
    view_row.set_title("App View Style")
    view_row.set_subtitle("Classic icon grid or compact keyboard first vertical list")
    set_row_icon(view_row, "view-list-symbolic")
    view_keys = ["grid", "list"]
    view_row.set_model(Gtk.StringList.new(["Icon Grid", "Compact List"]))
    mode_group.add(view_row)

    anchor_row = Adw.ComboRow()
    anchor_row.set_title("Floating Panel Position")
    anchor_row.set_subtitle("Center for Spotlight feel, or corner anchor to open next to bar-gtk")
    set_row_icon(anchor_row, "view-grid-symbolic")
    anchor_keys = [
        "center",
        "top-left",
        "top-center",
        "top-right",
        "bottom-left",
        "bottom-center",
        "bottom-right",
    ]
    anchor_row.set_model(
        Gtk.StringList.new([
            "Center",
            "Top Left (Start Menu)",
            "Top Center",
            "Top Right",
            "Bottom Left (Start Menu)",
            "Bottom Center",
            "Bottom Right",
        ])
    )
    mode_group.add(anchor_row)

    mon_row = Adw.ComboRow()
    mon_row.set_title("Target Monitor")
    mon_row.set_subtitle("Choose which display opens the drawer overlay")
    set_row_icon(mon_row, "video-display-symbolic")
    mon_state = {"keys": ["focused"]}
    mon_row.set_model(Gtk.StringList.new(["Focused Monitor (Auto)"]))
    mode_group.add(mon_row)

    layer_row = Adw.ComboRow()
    layer_row.set_title("Overlay Layer")
    layer_row.set_subtitle("Overlay draws above fullscreen windows. Top draws above regular windows and sits neatly next to bar-gtk.")
    set_row_icon(layer_row, "view-paged-symbolic")
    layer_keys = ["overlay", "top"]
    layer_row.set_model(Gtk.StringList.new(["Overlay (Recommended)", "Top"]))
    mode_group.add(layer_row)

    box.append(mode_group)

    # Dimensions & Grid
    box.append(_build_section_header("Grid & Dimensions", "view-app-grid-symbolic"))
    grid_group = Adw.PreferencesGroup()

    def _set_int(key: str, val: float) -> None:
        if app._syncing_ui:
            return
        app.cfg.setdefault("drawer", {})[key] = int(round(val))
        app.save_and_reload(debounced=True)

    row_pw, s_pw, lbl_pw = build_slider_row(
        "Floating Panel Width", "Width of the floating panel in Floating mode", "object-flip-horizontal-symbolic",
        420, 1600, 10, dcfg.get("panel_width", 860), lambda v: f"{int(round(v))} px", lambda v: _set_int("panel_width", v),
    )
    row_ph, s_ph, lbl_ph = build_slider_row(
        "Floating Panel Height", "Height of the floating panel in Floating mode", "object-flip-vertical-symbolic",
        320, 1100, 10, dcfg.get("panel_height", 620), lambda v: f"{int(round(v))} px", lambda v: _set_int("panel_height", v),
    )
    row_em, s_em, lbl_em = build_slider_row(
        "Corner Edge Margin", "Distance from screen edge when Floating Panel is corner or edge anchored", "view-paged-symbolic",
        0, 96, 2, dcfg.get("edge_margin", 14), lambda v: f"{int(round(v))} px", lambda v: _set_int("edge_margin", v),
    )
    row_cw, s_cw, lbl_cw = build_slider_row(
        "Fullscreen Content Width", "Maximum centered grid width in Fullscreen mode", "view-fullscreen-symbolic",
        540, 1600, 20, dcfg.get("content_max_width", 1060), lambda v: f"{int(round(v))} px", lambda v: _set_int("content_max_width", v),
    )
    row_cols, s_cols, lbl_cols = build_slider_row(
        "Columns", "Maximum app tiles per row", "view-grid-symbolic",
        2, 12, 1, dcfg.get("columns", 6), lambda v: f"{int(round(v))}", lambda v: _set_int("columns", v),
    )
    row_ic, s_ic, lbl_ic = build_slider_row(
        "Icon Size", "App icon size inside each tile", "image-x-generic-symbolic",
        24, 128, 4, dcfg.get("icon_size", 64), lambda v: f"{int(round(v))} px", lambda v: _set_int("icon_size", v),
    )
    row_tw, s_tw, lbl_tw = build_slider_row(
        "Tile Width", "Minimum width of each app tile", "view-continuous-symbolic",
        84, 220, 4, dcfg.get("tile_width", 132), lambda v: f"{int(round(v))} px", lambda v: _set_int("tile_width", v),
    )
    row_sp, s_sp, lbl_sp = build_slider_row(
        "Tile Spacing", "Gap between app tiles in the grid", "view-more-symbolic",
        4, 36, 2, dcfg.get("tile_spacing", 14), lambda v: f"{int(round(v))} px", lambda v: _set_int("tile_spacing", v),
    )

    for r in (row_pw, row_ph, row_em, row_cw, row_cols, row_ic, row_tw, row_sp):
        grid_group.add(r)
    box.append(grid_group)

    # Behavior & Sections
    box.append(_build_section_header("Sections & Behavior", "preferences-other-symbolic"))
    beh_group = Adw.PreferencesGroup()

    sort_row = Adw.ComboRow()
    sort_row.set_title("App Sort Order")
    sort_row.set_subtitle("Order apps alphabetically or float your most launched apps to the top")
    set_row_icon(sort_row, "view-sort-ascending-symbolic")
    sort_keys = ["alpha", "usage"]
    sort_row.set_model(Gtk.StringList.new(["Alphabetical (A to Z)", "Most Used First"]))
    beh_group.add(sort_row)

    reset_usage_row = Adw.ActionRow()
    reset_usage_row.set_title("Reset Usage History")
    reset_usage_row.set_subtitle("Clear recorded launch counts used by Most Used First sorting")
    set_row_icon(reset_usage_row, "edit-clear-all-symbolic")
    btn_reset_usage = Gtk.Button(label="Clear")
    btn_reset_usage.add_css_class("filter-pill")
    btn_reset_usage.set_valign(Gtk.Align.CENTER)

    def _on_clear_usage(_b):
        if apps_index.clear_usage_counts():
            app.save_and_reload("Cleared app launch history")
        else:
            app._show_toast("Could not clear launch history")

    btn_reset_usage.connect("clicked", _on_clear_usage)
    reset_usage_row.add_suffix(btn_reset_usage)
    beh_group.add(reset_usage_row)

    placeholder_row = Adw.EntryRow()
    placeholder_row.set_title("Search Placeholder Text")
    placeholder_row.set_text(str(dcfg.get("search_placeholder") or "Search applications..."))
    set_row_icon(placeholder_row, "system-search-symbolic")
    beh_group.add(placeholder_row)

    switches: dict[str, Adw.SwitchRow] = {}
    switch_defs = [
        ("show_categories", "Show Category Filter Bar", "Display category tabs below the search bar (Tab cycles categories)", "view-list-symbolic"),
        ("show_pinned", "Show Pinned Favorites Row", "Keep your pinned apps at the top when not searching", "starred-symbolic"),
        ("show_labels", "Show App Names", "Show application labels under icons", "font-x-generic-symbolic"),
        ("show_descriptions", "Show App Descriptions", "Show a short subtitle under each app name", "document-properties-symbolic"),
        ("show_desktop_actions", "Desktop Actions in Right Click Menu", "Show app specific actions like New Private Window or Steam Library", "view-more-symbolic"),
        ("enable_calculator", "Built in Math Calculator", "Evaluate math expressions in search (press Enter to copy result)", "accessories-calculator-symbolic"),
        ("enable_run_command", "Direct Command Runner", "Run commands with a leading > or directly when no app matches", "utilities-terminal-symbolic"),
        ("show_power_bar", "Show Session Power Bar", "Show Lock, Logout, Suspend, Reboot, and Shutdown buttons in the footer", "system-shutdown-symbolic"),
        ("confirm_power_actions", "Two Click Power Confirmation", "Require a second click on Logout, Reboot, and Shutdown to prevent misclicks", "security-high-symbolic"),
        ("show_settings_btn", "Show Studio Button in Footer", "Quick button in the drawer footer to open launcher-gtk Studio", "preferences-system-symbolic"),
        ("close_on_click_outside", "Click Outside to Close", "Dismiss the Floating Panel when clicking the dimmed backdrop", "window-close-symbolic"),
        ("close_on_unfocus", "Auto Close on Focus Loss", "Hide the drawer automatically if you switch windows or workspaces", "window-minimize-symbolic"),
        ("close_on_launch", "Close Drawer After Launch", "Automatically hide the drawer when an app is launched", "media-playback-start-symbolic"),
    ]
    for key, title, sub, icon_name in switch_defs:
        sw = Adw.SwitchRow()
        sw.set_title(title)
        sw.set_subtitle(sub)
        set_row_icon(sw, icon_name)

        def _on_sw(row, _pspec, k=key):
            if app._syncing_ui:
                return
            app.cfg.setdefault("drawer", {})[k] = row.get_active()
            app.save_and_reload()

        sw.connect("notify::active", _on_sw)
        switches[key] = sw
        beh_group.add(sw)

    lock_row = Adw.EntryRow()
    lock_row.set_title("Custom Lock Command (leave blank to auto detect)")
    lock_row.set_text(str(dcfg.get("lock_cmd") or ""))
    set_row_icon(lock_row, "system-lock-screen-symbolic")
    beh_group.add(lock_row)
    box.append(beh_group)

    def _on_mode_changed(row, _pspec):
        if app._syncing_ui:
            return
        idx = row.get_selected()
        if 0 <= idx < len(mode_keys):
            app.cfg.setdefault("drawer", {})["layout_mode"] = mode_keys[idx]
            _update_mode_visibility()
            if hasattr(app, "refresh_appearance_page"):
                app.refresh_appearance_page()
            app.save_and_reload()

    def _on_view_changed(row, _pspec):
        if app._syncing_ui:
            return
        idx = row.get_selected()
        if 0 <= idx < len(view_keys):
            app.cfg.setdefault("drawer", {})["view_mode"] = view_keys[idx]
            _update_mode_visibility()
            app.save_and_reload()

    def _on_anchor_changed(row, _pspec):
        if app._syncing_ui:
            return
        idx = row.get_selected()
        if 0 <= idx < len(anchor_keys):
            app.cfg.setdefault("drawer", {})["panel_anchor"] = anchor_keys[idx]
            _update_mode_visibility()
            app.save_and_reload()

    def _on_mon_changed(row, _pspec):
        if app._syncing_ui:
            return
        idx = row.get_selected()
        keys = mon_state["keys"]
        if 0 <= idx < len(keys):
            app.cfg.setdefault("drawer", {})["monitor"] = keys[idx]
            app.save_and_reload()

    def _on_layer_changed(row, _pspec):
        if app._syncing_ui:
            return
        idx = row.get_selected()
        if 0 <= idx < len(layer_keys):
            app.cfg.setdefault("drawer", {})["layer"] = layer_keys[idx]
            app.save_and_reload()

    def _on_sort_changed(row, _pspec):
        if app._syncing_ui:
            return
        idx = row.get_selected()
        if 0 <= idx < len(sort_keys):
            app.cfg.setdefault("drawer", {})["sort_mode"] = sort_keys[idx]
            app.save_and_reload()

    def _on_placeholder_changed(row):
        if app._syncing_ui:
            return
        app.cfg.setdefault("drawer", {})["search_placeholder"] = row.get_text()
        app.save_and_reload(debounced=True)

    def _on_lock_changed(row):
        if app._syncing_ui:
            return
        app.cfg.setdefault("drawer", {})["lock_cmd"] = row.get_text().strip()
        app.save_and_reload(debounced=True)

    mode_row.connect("notify::selected", _on_mode_changed)
    view_row.connect("notify::selected", _on_view_changed)
    anchor_row.connect("notify::selected", _on_anchor_changed)
    mon_row.connect("notify::selected", _on_mon_changed)
    layer_row.connect("notify::selected", _on_layer_changed)
    sort_row.connect("notify::selected", _on_sort_changed)
    placeholder_row.connect("changed", _on_placeholder_changed)
    lock_row.connect("changed", _on_lock_changed)

    def _update_mode_visibility():
        cur = app.cfg.get("drawer") or {}
        is_float = cur.get("layout_mode", "fullscreen") == "floating"
        is_list = cur.get("view_mode", "grid") == "list"
        anchor = cur.get("panel_anchor", "center")
        anchor_row.set_visible(is_float)
        row_pw.set_visible(is_float)
        row_ph.set_visible(is_float)
        row_em.set_visible(is_float and anchor != "center")
        row_cw.set_visible(not is_float)
        row_cols.set_visible(not is_list)
        row_tw.set_visible(not is_list)
        switches["show_labels"].set_visible(not is_list)
        switches["close_on_click_outside"].set_visible(is_float)

    def refresh_layout_page() -> None:
        cur = app.cfg.get("drawer") or {}
        with app.syncing_ui():
            m = cur.get("layout_mode", "fullscreen")
            mode_row.set_selected(mode_keys.index(m) if m in mode_keys else 0)

            vm = cur.get("view_mode", "grid")
            view_row.set_selected(view_keys.index(vm) if vm in view_keys else 0)

            anc = cur.get("panel_anchor", "center")
            anchor_row.set_selected(anchor_keys.index(anc) if anc in anchor_keys else 0)

            keys = ["focused"]
            labels = ["Focused Monitor (Auto)"]
            for mon in app.detected_monitors:
                name = str(mon.get("name") or "").strip()
                if name and name not in keys:
                    keys.append(name)
                    res = f" ({mon.get('width')}x{mon.get('height')})" if mon.get("width") else ""
                    labels.append(f"{name}{res}")
            cur_mon = str(cur.get("monitor") or "focused")
            if cur_mon not in keys:
                keys.append(cur_mon)
                labels.append(cur_mon)
            mon_state["keys"] = keys
            mon_row.set_model(Gtk.StringList.new(labels))
            mon_row.set_selected(keys.index(cur_mon))

            ly = cur.get("layer", "overlay")
            layer_row.set_selected(layer_keys.index(ly) if ly in layer_keys else 0)

            s_pw.set_value(cur.get("panel_width", 860))
            lbl_pw.set_text(f"{int(cur.get('panel_width', 860))} px")
            s_ph.set_value(cur.get("panel_height", 620))
            lbl_ph.set_text(f"{int(cur.get('panel_height', 620))} px")
            s_em.set_value(cur.get("edge_margin", 14))
            lbl_em.set_text(f"{int(cur.get('edge_margin', 14))} px")
            s_cw.set_value(cur.get("content_max_width", 1060))
            lbl_cw.set_text(f"{int(cur.get('content_max_width', 1060))} px")
            s_cols.set_value(cur.get("columns", 6))
            lbl_cols.set_text(f"{int(cur.get('columns', 6))}")
            s_ic.set_value(cur.get("icon_size", 64))
            lbl_ic.set_text(f"{int(cur.get('icon_size', 64))} px")
            s_tw.set_value(cur.get("tile_width", 132))
            lbl_tw.set_text(f"{int(cur.get('tile_width', 132))} px")
            s_sp.set_value(cur.get("tile_spacing", 14))
            lbl_sp.set_text(f"{int(cur.get('tile_spacing', 14))} px")

            smode = cur.get("sort_mode", "alpha")
            sort_row.set_selected(sort_keys.index(smode) if smode in sort_keys else 0)

            ph = str(cur.get("search_placeholder") or "Search applications...")
            if placeholder_row.get_text() != ph:
                placeholder_row.set_text(ph)
            lc = str(cur.get("lock_cmd") or "")
            if lock_row.get_text() != lc:
                lock_row.set_text(lc)
            for k, sw in switches.items():
                sw.set_active(bool(cur.get(k, defaults.get(k, True))))
            _update_mode_visibility()

    app.refresh_layout_page = refresh_layout_page
    refresh_layout_page()
    return scroll


# ── Pinned & Hidden Apps Page ──────────────────────────────────────────────────


def _build_apps_page(app) -> Gtk.Widget:
    scroll, box = _wrap_page_box()

    box.append(_build_section_header("Pinned Favorites", "starred-symbolic"))
    pinned_group = Adw.PreferencesGroup()
    pinned_group.set_description("Pinned apps stay at the top of the drawer. You can also right click any app inside the drawer to pin or hide it.")
    pinned_list = Gtk.ListBox()
    pinned_list.add_css_class("boxed-list")
    pinned_list.set_selection_mode(Gtk.SelectionMode.NONE)
    pinned_group.add(pinned_list)
    box.append(pinned_group)

    box.append(_build_section_header("All Installed Applications", "view-app-grid-symbolic"))

    filter_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    filter_bar.set_margin_bottom(12)
    search_entry = Gtk.SearchEntry()
    search_entry.set_hexpand(True)
    search_entry.set_placeholder_text("Filter installed apps...")
    filter_bar.append(search_entry)

    btn_only_hidden = Gtk.ToggleButton(label="Hidden Only")
    btn_only_hidden.add_css_class("filter-pill")
    filter_bar.append(btn_only_hidden)
    box.append(filter_bar)

    catalog_list = Gtk.ListBox()
    catalog_list.add_css_class("boxed-list")
    catalog_list.set_selection_mode(Gtk.SelectionMode.NONE)
    box.append(catalog_list)

    def _clear_listbox(lb: Gtk.ListBox) -> None:
        row = lb.get_first_child()
        while row is not None:
            nxt = row.get_next_sibling()
            lb.remove(row)
            row = nxt

    def _move_pinned(app_id: str, delta: int) -> None:
        dcfg = app.cfg.setdefault("drawer", {})
        pinned = list(dcfg.get("pinned_apps") or [])
        if app_id not in pinned:
            return
        idx = pinned.index(app_id)
        new_idx = idx + delta
        if 0 <= new_idx < len(pinned):
            pinned[idx], pinned[new_idx] = pinned[new_idx], pinned[idx]
            dcfg["pinned_apps"] = pinned
            refresh_apps_page()
            app.save_and_reload()

    def _toggle_pin(app_id: str) -> None:
        dcfg = app.cfg.setdefault("drawer", {})
        pinned = list(dcfg.get("pinned_apps") or [])
        hidden = list(dcfg.get("hidden_apps") or [])
        if app_id in pinned:
            pinned.remove(app_id)
        else:
            pinned.append(app_id)
            if app_id in hidden:
                hidden.remove(app_id)
        dcfg["pinned_apps"] = pinned
        dcfg["hidden_apps"] = hidden
        refresh_apps_page()
        app.save_and_reload()

    def _toggle_hide(app_id: str) -> None:
        dcfg = app.cfg.setdefault("drawer", {})
        hidden = list(dcfg.get("hidden_apps") or [])
        pinned = list(dcfg.get("pinned_apps") or [])
        if app_id in hidden:
            hidden.remove(app_id)
        else:
            hidden.append(app_id)
            if app_id in pinned:
                pinned.remove(app_id)
        dcfg["hidden_apps"] = hidden
        dcfg["pinned_apps"] = pinned
        refresh_apps_page()
        app.save_and_reload()

    def _make_app_icon(entry) -> Gtk.Image:
        img = Gtk.Image.new_from_gicon(entry.icon) if entry.icon else Gtk.Image.new_from_icon_name("application-x-executable-symbolic")
        img.set_pixel_size(28)
        img.set_valign(Gtk.Align.CENTER)
        return img

    def refresh_apps_page() -> None:
        if app._shutting_down:
            return
        _clear_listbox(pinned_list)
        _clear_listbox(catalog_list)

        dcfg = app.cfg.get("drawer") or {}
        pinned_ids = list(dcfg.get("pinned_apps") or [])
        hidden_ids = set(dcfg.get("hidden_apps") or [])
        by_id = {a.app_id: a for a in app.installed_apps}

        if not pinned_ids:
            empty_row = Adw.ActionRow()
            empty_row.set_title("No pinned apps yet")
            empty_row.set_subtitle("Click Pin on any app below to pin it to the top of your drawer")
            set_row_icon(empty_row, "starred-symbolic")
            pinned_list.append(empty_row)
        else:
            for idx, pid in enumerate(pinned_ids):
                entry = by_id.get(pid)
                row = Adw.ActionRow()
                row.set_use_markup(False)
                row.set_title(entry.name if entry else pid)
                row.set_subtitle(entry.app_id if entry else "Not currently installed")
                if entry:
                    row.add_prefix(_make_app_icon(entry))
                else:
                    set_row_icon(row, "application-x-executable-symbolic")

                btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
                btn_box.set_valign(Gtk.Align.CENTER)

                b_up = Gtk.Button(icon_name="go-up-symbolic")
                b_up.add_css_class("flat")
                b_up.set_sensitive(idx > 0)
                b_up.set_tooltip_text("Move Up")
                b_up.connect("clicked", lambda _b, aid=pid: _move_pinned(aid, -1))
                btn_box.append(b_up)

                b_dn = Gtk.Button(icon_name="go-down-symbolic")
                b_dn.add_css_class("flat")
                b_dn.set_sensitive(idx < len(pinned_ids) - 1)
                b_dn.set_tooltip_text("Move Down")
                b_dn.connect("clicked", lambda _b, aid=pid: _move_pinned(aid, 1))
                btn_box.append(b_dn)

                b_rm = Gtk.Button(icon_name="user-trash-symbolic")
                b_rm.add_css_class("flat")
                b_rm.set_tooltip_text("Unpin")
                b_rm.connect("clicked", lambda _b, aid=pid: _toggle_pin(aid))
                btn_box.append(b_rm)

                row.add_suffix(btn_box)
                pinned_list.append(row)

        q = search_entry.get_text().strip().lower()
        only_hidden = btn_only_hidden.get_active()
        shown = 0
        for entry in app.installed_apps:
            is_hidden = entry.app_id in hidden_ids
            if only_hidden and not is_hidden:
                continue
            if q and q not in entry.name.lower() and q not in entry.app_id.lower() and q not in entry.description.lower():
                continue

            row = Adw.ActionRow()
            row.set_use_markup(False)
            row.set_title(entry.name)
            row.set_subtitle(entry.description or entry.app_id)
            row.add_prefix(_make_app_icon(entry))

            actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            actions.set_valign(Gtk.Align.CENTER)

            is_pinned = entry.app_id in pinned_ids
            b_pin = Gtk.Button(label="Pinned" if is_pinned else "Pin")
            b_pin.add_css_class("filter-pill")
            if is_pinned:
                b_pin.add_css_class("suggested-action")
            b_pin.connect("clicked", lambda _b, aid=entry.app_id: _toggle_pin(aid))
            actions.append(b_pin)

            b_hide = Gtk.Button(label="Hidden" if is_hidden else "Hide")
            b_hide.add_css_class("filter-pill")
            if is_hidden:
                b_hide.add_css_class("destructive-action")
                b_hide.add_css_class("destructive")
            b_hide.connect("clicked", lambda _b, aid=entry.app_id: _toggle_hide(aid))
            actions.append(b_hide)

            row.add_suffix(actions)
            catalog_list.append(row)
            shown += 1

        if shown == 0:
            empty = Adw.ActionRow()
            empty.set_title("No matching applications")
            empty.set_subtitle("Clear the search filter or toggle Hidden Only off")
            set_row_icon(empty, "edit-find-symbolic")
            catalog_list.append(empty)

    def _fire_apps_search() -> bool:
        app._apps_search_debounce_id = None
        refresh_apps_page()
        return False

    def _on_apps_search_changed(_e):
        if app._apps_search_debounce_id is not None:
            GLib.source_remove(app._apps_search_debounce_id)
        app._apps_search_debounce_id = GLib.timeout_add(80, _fire_apps_search)

    search_entry.connect("search-changed", _on_apps_search_changed)
    btn_only_hidden.connect("toggled", lambda _b: refresh_apps_page())

    app.refresh_apps_page = refresh_apps_page
    refresh_apps_page()
    return scroll


# ── Appearance & Color Schemes Page ────────────────────────────────────────────


def _build_appearance_page(app) -> Gtk.Widget:
    scroll, box = _wrap_page_box()
    dcfg = app.cfg.setdefault("drawer", {})

    css_conflict_banner = Adw.Banner.new("Some appearance controls are locked by Custom CSS overrides.")
    css_conflict_banner.set_button_label("Edit Custom CSS")
    css_conflict_banner.set_revealed(False)
    css_conflict_banner.connect("button-clicked", lambda _b: app.select_page("custom_css"))
    box.append(css_conflict_banner)

    # Live Preview at top of Appearance page
    preview_hdr = _build_section_header("Live Preview", "view-reveal-symbolic")
    preview_hdr.add_css_class("first-section")
    box.append(preview_hdr)
    preview = DrawerPreviewCard(
        dcfg,
        (app.cfg.get("ui") or {}).get("theme", "default"),
    )
    app.preview_cards.append(preview)
    box.append(preview)

    box.append(_build_section_header("Color Schemes", "preferences-desktop-appearance-symbolic"))

    bar_sync_sub = "Detected ~/.config/bar-gtk/config.json. Copy your active bar colors, opacity, and font in one click."
    bar_sync_group = Adw.PreferencesGroup()
    bar_sync_group.set_margin_bottom(12)
    bar_sync_row = Adw.ActionRow()
    bar_sync_row.set_title("Match bar-gtk Palette")
    bar_sync_row.set_subtitle(bar_sync_sub)
    set_row_icon(bar_sync_row, "view-refresh-symbolic")
    btn_bar_sync = Gtk.Button(label="Match Bar")
    btn_bar_sync.add_css_class("filter-pill")
    btn_bar_sync.set_valign(Gtk.Align.CENTER)
    btn_bar_sync.connect("clicked", lambda _b: app.on_match_bar_gtk_palette())
    bar_sync_row.add_suffix(btn_bar_sync)
    bar_sync_group.add(bar_sync_row)
    bar_sync_group.set_visible(config_mod.load_bar_gtk_palette() is not None)
    box.append(bar_sync_group)

    schemes_grid = Gtk.Grid()
    schemes_grid.set_column_spacing(16)
    schemes_grid.set_row_spacing(16)
    schemes_grid.set_column_homogeneous(True)

    scheme_cards: dict[str, Gtk.Button] = {}
    for idx, (skey, info) in enumerate(DRAWER_COLOR_SCHEMES.items()):
        vals = info["values"]
        card = build_color_scheme_card(
            info["label"],
            info["description"],
            (vals["bg_color"], vals["fg_color"], vals["custom_accent"]),
            lambda k=skey: app.on_apply_color_scheme(k),
        )
        scheme_cards[skey] = card
        schemes_grid.attach(card, idx % 2, idx // 2, 1, 1)
    box.append(schemes_grid)

    box.append(_build_section_header("Colors & Surfaces", "color-select-symbolic"))
    colors_group = Adw.PreferencesGroup()

    def _set_val(key: str, val) -> None:
        if app._syncing_ui:
            return
        app.cfg.setdefault("drawer", {})[key] = val
        app.save_and_reload(debounced=True)

    row_bg, btn_bg = build_color_row(
        "Background Color", "Main drawer surface color", "preferences-desktop-wallpaper-symbolic",
        dcfg.get("bg_color", "#1a1b26"), lambda c: _set_val("bg_color", c),
    )

    def _on_panel_border_color_changed(c: str) -> None:
        if app._syncing_ui:
            return
        cur_d = app.cfg.setdefault("drawer", {})
        cur_d["panel_border_color"] = c
        if int(cur_d.get("border_width", 0)) <= 0:
            cur_d["border_width"] = 2
            with app.syncing_ui():
                s_bw.set_value(2)
                lbl_bw.set_text("2 px")
        btn_panel_border_clear.set_sensitive(True)
        app.save_and_reload(debounced=True)

    row_panel_border, btn_panel_border = build_color_row(
        "Drawer Border Color",
        "Outline color around the entire drawer background (clear to use subtle scheme border)",
        "object-select-symbolic",
        dcfg.get("panel_border_color") or dcfg.get("border_color", "#ffffff"),
        _on_panel_border_color_changed,
    )
    btn_panel_border_clear = Gtk.Button(icon_name="edit-clear-symbolic")
    btn_panel_border_clear.add_css_class("flat")
    btn_panel_border_clear.set_valign(Gtk.Align.CENTER)
    btn_panel_border_clear.set_tooltip_text("Reset drawer border to subtle scheme color")
    btn_panel_border_clear.set_sensitive(bool(str(dcfg.get("panel_border_color") or "").strip()))

    def _on_panel_border_clear(_b):
        app.cfg.setdefault("drawer", {})["panel_border_color"] = ""
        with app.syncing_ui():
            set_color_button_hex(btn_panel_border, (app.cfg.get("drawer") or {}).get("border_color", "#ffffff"))
        btn_panel_border_clear.set_sensitive(False)
        app.save_and_reload()

    btn_panel_border_clear.connect("clicked", _on_panel_border_clear)
    row_panel_border.add_suffix(btn_panel_border_clear)

    row_fg, btn_fg = build_color_row(
        "Text Color", "App labels, search text, and icons", "font-x-generic-symbolic",
        dcfg.get("fg_color", "#eceff4"), lambda c: _set_val("fg_color", c),
    )
    row_card, btn_card = build_color_row(
        "Card & Input Tint", "Tint for the search box, tabs, and tile hover states", "view-grid-symbolic",
        dcfg.get("card_bg_color", "#ffffff"), lambda c: _set_val("card_bg_color", c),
    )
    row_border, btn_border = build_color_row(
        "Input & Pill Border Color", "Subtle outline color for the search box, tabs, and pills", "object-select-symbolic",
        dcfg.get("border_color", "#ffffff"), lambda c: _set_val("border_color", c),
    )

    sw_sync = Adw.SwitchRow()
    sw_sync.set_title("Sync with Studio Accent Color")
    sw_sync.set_subtitle("Automatically match your active suite accent theme")
    set_row_icon(sw_sync, "starred-symbolic")

    row_accent, btn_accent = build_color_row(
        "Custom Accent Color", "Highlight color used when Studio accent sync is off", "color-select-symbolic",
        dcfg.get("custom_accent", "#3584e4"), lambda c: _set_val("custom_accent", c),
    )

    def _on_sync_accent(row, _pspec):
        if app._syncing_ui:
            return
        val = row.get_active()
        app.cfg.setdefault("drawer", {})["sync_accent"] = val
        row_accent.set_sensitive(not val)
        app.save_and_reload()

    sw_sync.connect("notify::active", _on_sync_accent)

    for r in (row_bg, row_panel_border, row_fg, row_card, row_border, sw_sync, row_accent):
        colors_group.add(r)
    box.append(colors_group)

    box.append(_build_section_header("Opacity, Shape & Typography", "applications-graphics-symbolic"))
    shape_group = Adw.PreferencesGroup()

    row_op, s_op, lbl_op = build_slider_row(
        "Drawer Opacity", "Surface transparency of the drawer background", "preferences-desktop-appearance-symbolic",
        0.2, 1.0, 0.02, dcfg.get("opacity", 0.90), lambda v: f"{int(round(v * 100))}%", lambda v: _set_val("opacity", round(v, 2)),
    )
    row_bop, s_bop, lbl_bop = build_slider_row(
        "Backdrop Dim Opacity", "Screen dim strength behind the Floating Panel", "weather-clear-night-symbolic",
        0.0, 0.9, 0.02, dcfg.get("backdrop_opacity", 0.42), lambda v: f"{int(round(v * 100))}%", lambda v: _set_val("backdrop_opacity", round(v, 2)),
    )
    row_cop, s_cop, lbl_cop = build_slider_row(
        "Card Tint Opacity", "Strength of search bar, category pill, and tile hover fills", "view-grid-symbolic",
        0.0, 0.4, 0.01, dcfg.get("card_opacity", 0.06), lambda v: f"{int(round(v * 100))}%", lambda v: _set_val("card_opacity", round(v, 2)),
    )
    row_rad, s_rad, lbl_rad = build_slider_row(
        "Panel Corner Radius", "Rounded corners for the Floating Panel card", "window-maximize-symbolic",
        0, 48, 2, dcfg.get("border_radius", 24), lambda v: f"{int(round(v))} px", lambda v: _set_val("border_radius", int(round(v))),
    )
    row_trad, s_trad, lbl_trad = build_slider_row(
        "Tile Corner Radius", "Rounded corners for app tile hover and selection highlights", "view-app-grid-symbolic",
        0, 36, 2, dcfg.get("tile_radius", 16), lambda v: f"{int(round(v))} px", lambda v: _set_val("tile_radius", int(round(v))),
    )
    row_bw, s_bw, lbl_bw = build_slider_row(
        "Drawer Border Size", "Border thickness around the entire drawer background", "object-select-symbolic",
        0, 12, 1, dcfg.get("border_width", 1), lambda v: f"{int(round(v))} px", lambda v: _set_val("border_width", int(round(v))),
    )

    sw_shadow = Adw.SwitchRow()
    sw_shadow.set_title("Drop Shadow")
    sw_shadow.set_subtitle("Soft elevation shadow around the Floating Panel")
    set_row_icon(sw_shadow, "preferences-desktop-appearance-symbolic")
    sw_shadow.connect("notify::active", lambda r, _p: _set_val("shadow", r.get_active()))

    font_row, btn_font, _btn_font_clear = build_font_row(
        "Font Family",
        "Choose a custom font or clear to use your system default",
        "font-x-generic-symbolic",
        str(dcfg.get("font_family") or ""),
        lambda fam: _set_val("font_family", fam),
    )

    row_fs, s_fs, lbl_fs = build_slider_row(
        "Font Size", "Base label size inside the drawer", "font-x-generic-symbolic",
        10, 22, 1, dcfg.get("font_size", 13), lambda v: f"{int(round(v))} px", lambda v: _set_val("font_size", int(round(v))),
    )

    for r in (row_op, row_bop, row_cop, row_rad, row_trad, row_bw, sw_shadow, font_row, row_fs):
        shape_group.add(r)
    box.append(shape_group)

    conflict_rows = [
        ("bg_color", row_bg, "Main drawer surface color"),
        ("border_color", row_panel_border, "Outline color around the entire drawer background (clear to use subtle scheme border)"),
        ("fg_color", row_fg, "App labels, search text, and icons"),
        ("card_bg_color", row_card, "Tint for the search box, tabs, and tile hover states"),
        ("border_color", row_border, "Subtle outline color for the search box, tabs, and pills"),
        ("opacity", row_op, "Surface transparency of the drawer background"),
        ("backdrop_opacity", row_bop, "Screen dim strength behind the Floating Panel"),
        ("card_opacity", row_cop, "Strength of search bar, category pill, and tile hover fills"),
        ("border_radius", row_rad, "Rounded corners for the Floating Panel card"),
        ("tile_radius", row_trad, "Rounded corners for app tile hover and selection highlights"),
        ("border_width", row_bw, "Border thickness around the entire drawer background"),
        ("shadow", sw_shadow, "Soft elevation shadow around the Floating Panel"),
        ("font_family", font_row, "Choose a custom font or clear to use your system default"),
        ("font_size", row_fs, "Base label size inside the drawer"),
    ]

    def refresh_appearance_page() -> None:
        cur = app.cfg.get("drawer") or {}
        conflicts = css_conflicts.detect_custom_css_conflicts(str(app.cfg.get("custom_css") or ""))
        with app.syncing_ui():
            set_color_button_hex(btn_bg, cur.get("bg_color", "#1a1b26"))
            p_border_hex = str(cur.get("panel_border_color") or "").strip()
            set_color_button_hex(btn_panel_border, p_border_hex or cur.get("border_color", "#ffffff"))
            btn_panel_border_clear.set_sensitive(bool(p_border_hex))
            set_color_button_hex(btn_fg, cur.get("fg_color", "#eceff4"))
            set_color_button_hex(btn_card, cur.get("card_bg_color", "#ffffff"))
            set_color_button_hex(btn_border, cur.get("border_color", "#ffffff"))
            set_color_button_hex(btn_accent, cur.get("custom_accent", "#3584e4"))

            sync_on = bool(cur.get("sync_accent", True))
            sw_sync.set_active(sync_on)
            row_accent.set_sensitive(not sync_on)

            s_op.set_value(cur.get("opacity", 0.90))
            lbl_op.set_text(f"{int(round(cur.get('opacity', 0.90) * 100))}%")
            s_bop.set_value(cur.get("backdrop_opacity", 0.42))
            lbl_bop.set_text(f"{int(round(cur.get('backdrop_opacity', 0.42) * 100))}%")
            s_cop.set_value(cur.get("card_opacity", 0.06))
            lbl_cop.set_text(f"{int(round(cur.get('card_opacity', 0.06) * 100))}%")
            s_rad.set_value(cur.get("border_radius", 0))
            lbl_rad.set_text(f"{int(cur.get('border_radius', 0))} px")
            s_trad.set_value(cur.get("tile_radius", 16))
            lbl_trad.set_text(f"{int(cur.get('tile_radius', 16))} px")
            s_bw.set_value(cur.get("border_width", 1))
            lbl_bw.set_text(f"{int(cur.get('border_width', 1))} px")
            sw_shadow.set_active(bool(cur.get("shadow", True)))

            set_font_button_family(btn_font, str(cur.get("font_family") or ""))
            s_fs.set_value(cur.get("font_size", 13))
            lbl_fs.set_text(f"{int(cur.get('font_size', 13))} px")

            is_float = cur.get("layout_mode", "fullscreen") == "floating"
            row_bop.set_visible(is_float)
            row_rad.set_visible(is_float)
            sw_shadow.set_visible(is_float)

            css_conflict_banner.set_revealed(bool(conflicts))
            for key, row, base_sub in conflict_rows:
                set_row_conflict(row, base_sub, conflicts.get(key))

            color_lock = conflicts.get("bg_color") or conflicts.get("fg_color")
            bar_sync_group.set_visible(config_mod.load_bar_gtk_palette() is not None)
            set_row_conflict(bar_sync_row, bar_sync_sub, color_lock)
            for _skey, card in scheme_cards.items():
                set_card_conflict(card, card._desc_lbl, card._base_desc, color_lock)
        refresh_profile_highlights()

    def refresh_profile_highlights() -> None:
        cur = app.cfg.get("drawer") or {}
        for skey, card in scheme_cards.items():
            vals = DRAWER_COLOR_SCHEMES[skey]["values"]
            is_active = (
                str(cur.get("bg_color", "")).lower() == vals["bg_color"].lower()
                and str(cur.get("fg_color", "")).lower() == vals["fg_color"].lower()
            )
            if is_active:
                card.add_css_class("active-profile")
            else:
                card.remove_css_class("active-profile")

        for pkey, pcard in getattr(app, "preset_cards", {}).items():
            pvals = LAYOUT_PRESETS[pkey]["values"]
            is_p_active = (
                cur.get("layout_mode") == pvals.get("layout_mode")
                and cur.get("view_mode", "grid") == pvals.get("view_mode", "grid")
                and (
                    pvals.get("layout_mode") == "fullscreen"
                    or cur.get("panel_width") == pvals.get("panel_width")
                )
            )
            if is_p_active:
                pcard.add_css_class("active-profile")
            else:
                pcard.remove_css_class("active-profile")

    app.refresh_profile_highlights = refresh_profile_highlights
    app.refresh_appearance_page = refresh_appearance_page
    refresh_appearance_page()
    return scroll


# ── Custom CSS Page ────────────────────────────────────────────────────────────


def _build_custom_css_page(app) -> Gtk.Widget:
    scroll, box = _wrap_page_box()

    box.append(_build_section_header("Custom CSS Overrides", "document-edit-symbolic"))

    info_lbl = Gtk.Label(
        label=f"Loaded after built in styles from {CUSTOM_CSS_PATH}. Useful classes: .drawer-panel, .drawer-search-entry, .drawer-quick-action-btn, .drawer-cat-btn, .drawer-app-tile, .drawer-footer-btn."
    )
    info_lbl.add_css_class("dimmed")
    info_lbl.set_wrap(True)
    info_lbl.set_xalign(0)
    info_lbl.set_margin_bottom(10)
    box.append(info_lbl)

    snip_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    snip_row.set_margin_bottom(12)
    for title, snippet in CSS_SNIPPETS:
        btn = Gtk.Button(label=f"+ {title}")
        btn.add_css_class("filter-pill")

        def _insert(_b, code=snippet):
            buf = text_view.get_buffer()
            cur = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
            sep = "\n\n" if cur.strip() else ""
            buf.set_text(cur + sep + code)

        btn.connect("clicked", _insert)
        snip_row.append(btn)
    box.append(snip_row)

    frame = Gtk.Frame()
    frame.add_css_class("card")
    frame.set_vexpand(True)
    frame.set_margin_bottom(12)
    text_scroll = Gtk.ScrolledWindow()
    text_scroll.set_min_content_height(340)
    text_scroll.set_vexpand(True)

    text_view = Gtk.TextView()
    text_view.add_css_class("log-view")
    text_view.set_monospace(True)
    text_view.set_top_margin(12)
    text_view.set_bottom_margin(12)
    text_view.set_left_margin(12)
    text_view.set_right_margin(12)
    text_scroll.set_child(text_view)
    frame.set_child(text_scroll)
    box.append(frame)

    btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    btn_row.set_halign(Gtk.Align.START)

    btn_save = Gtk.Button(label="Apply Custom CSS")
    btn_save.add_css_class("suggested-action")
    btn_save.add_css_class("pill")

    btn_clear = Gtk.Button(label="Clear CSS")
    btn_clear.add_css_class("filter-pill")

    last_loaded = {"css": None}

    def _on_save(_b):
        buf = text_view.get_buffer()
        css_text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
        parse_errors: list[str] = []
        if css_text.strip():
            validator = Gtk.CssProvider()

            def _on_parse_err(_provider, section, err):
                if not parse_errors:
                    line = section.get_start_location().lines + 1
                    parse_errors.append(f"Line {line}: {err.message}")

            validator.connect("parsing-error", _on_parse_err)
            validator.load_from_string(css_text)

        app.cfg["custom_css"] = css_text
        last_loaded["css"] = css_text
        if hasattr(app, "refresh_appearance_page"):
            app.refresh_appearance_page()
        if parse_errors:
            app.save_and_reload(write_custom_css=True)
            app._show_toast(f"Saved CSS with syntax error ({parse_errors[0]})", timeout=5)
        else:
            app.save_and_reload("Saved custom CSS and reloaded drawer", write_custom_css=True)

    def _on_clear(_b):
        buf = text_view.get_buffer()
        prev_css = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
        if not prev_css and not str(app.cfg.get("custom_css") or ""):
            return
        buf.set_text("")
        app.cfg["custom_css"] = ""
        last_loaded["css"] = ""
        if hasattr(app, "refresh_appearance_page"):
            app.refresh_appearance_page()
        app.save_and_reload(write_custom_css=True)

        def _undo():
            text_view.get_buffer().set_text(prev_css)
            app.cfg["custom_css"] = prev_css
            last_loaded["css"] = prev_css
            if hasattr(app, "refresh_appearance_page"):
                app.refresh_appearance_page()
            app.save_and_reload("Restored custom CSS", write_custom_css=True)

        app._show_undo_toast("Cleared custom CSS", _undo)

    btn_clear.connect("clicked", _on_clear)
    btn_save.connect("clicked", _on_save)
    btn_row.append(btn_save)
    btn_row.append(btn_clear)
    box.append(btn_row)

    def refresh_custom_css_page(force: bool = False, reload_from_disk: bool = True) -> None:
        disk_changed = False
        if reload_from_disk:
            ext = config_mod.load_custom_css_file()
            if ext is not None or last_loaded["css"] is not None:
                new_css = ext if ext is not None else ""
                if new_css != str(app.cfg.get("custom_css") or ""):
                    disk_changed = True
                app.cfg["custom_css"] = new_css
        want = str(app.cfg.get("custom_css") or "")
        # Never overwrite unsaved editor edits unless forced or the file changed externally on disk
        if force or last_loaded["css"] is None or want != last_loaded["css"]:
            text_view.get_buffer().set_text(want)
            last_loaded["css"] = want
        if disk_changed and not force and hasattr(app, "refresh_appearance_page"):
            app.refresh_appearance_page()

    app.refresh_custom_css_page = refresh_custom_css_page
    refresh_custom_css_page(force=True)
    return scroll


# ── Settings Page ──────────────────────────────────────────────────────────────


def _build_settings_page(app) -> Gtk.Widget:
    scroll, box = _wrap_page_box()

    box.append(_build_section_header("General", "preferences-system-symbolic"))
    gen_group = Adw.PreferencesGroup()

    sw_auto = Adw.SwitchRow()
    sw_auto.set_title("Autostart Resident Daemon at Login")
    sw_auto.set_subtitle("Writes ~/.config/autostart/launcher-gtk.desktop (for Hyprland, Sway, or Niri, use the exec snippet on Overview)")
    set_row_icon(sw_auto, "media-playback-start-symbolic")
    sw_auto.set_active(config_mod.is_autostart_enabled())

    def _on_autostart(row, _pspec):
        if app._syncing_ui:
            return
        want = row.get_active()
        ok, err = config_mod.set_autostart_enabled(want)
        if ok:
            app.cfg["autostart"] = want
            app.save_config_only()
            app._show_toast("Autostart enabled" if want else "Autostart disabled")
        else:
            with app.syncing_ui():
                row.set_active(config_mod.is_autostart_enabled())
            app._show_toast(f"Autostart failed: {err}")

    sw_auto.connect("notify::active", _on_autostart)
    app.setting_autostart_switch = sw_auto
    gen_group.add(sw_auto)

    theme_row = Adw.ComboRow()
    theme_row.set_title("Studio Accent Color")
    theme_row.set_subtitle("Switchable accent color shared across the marleylinux GTK4 suite")
    set_row_icon(theme_row, "preferences-desktop-appearance-symbolic")
    theme_keys = ["default", "ryzen", "geforce", "intel", "arch", "saints", "noctua"]
    theme_labels = [
        "Adwaita Default",
        "Ryzen Red",
        "DLSS Green",
        "14nm+++ Blue",
        "Archbtw Blue",
        "Saints Purple",
        "Noctua Brown",
    ]
    theme_row.set_model(Gtk.StringList.new(theme_labels))
    cur_theme = (app.cfg.get("ui") or {}).get("theme", "default")
    theme_row.set_selected(theme_keys.index(cur_theme) if cur_theme in theme_keys else 0)

    def _on_theme_combo(row, _pspec):
        if app._syncing_ui:
            return
        idx = row.get_selected()
        if 0 <= idx < len(theme_keys):
            act = app.lookup_action("theme-color")
            if act:
                act.change_state(GLib.Variant.new_string(theme_keys[idx]))

    theme_row.connect("notify::selected", _on_theme_combo)
    btn_theme_reset = Gtk.Button(icon_name="edit-clear-symbolic")
    btn_theme_reset.add_css_class("flat")
    btn_theme_reset.set_valign(Gtk.Align.CENTER)
    btn_theme_reset.set_tooltip_text("Reset accent color to Adwaita Default")

    def _on_theme_reset(_b):
        act = app.lookup_action("theme-color")
        if act:
            act.change_state(GLib.Variant.new_string("default"))

    btn_theme_reset.connect("clicked", _on_theme_reset)
    theme_row.add_suffix(btn_theme_reset)
    app.setting_theme_row = theme_row
    app.setting_theme_keys = theme_keys
    gen_group.add(theme_row)

    row_log = Adw.ActionRow()
    row_log.set_title("Daemon Diagnostics Log")
    row_log.set_subtitle("Inspect live daemon output from ~/.cache/launcher-gtk/daemon.log")
    set_row_icon(row_log, "utilities-terminal-symbolic")
    btn_log = Gtk.Button(label="View Log")
    btn_log.add_css_class("filter-pill")
    btn_log.set_valign(Gtk.Align.CENTER)
    btn_log.connect("clicked", lambda _b: app.on_view_daemon_log())
    row_log.add_suffix(btn_log)
    gen_group.add(row_log)

    box.append(gen_group)

    # Backup
    box.append(_build_section_header("Configuration Backup", "document-save-symbolic"))
    bak_group = Adw.PreferencesGroup()

    row_cfg = Adw.ActionRow()
    row_cfg.set_use_markup(False)
    row_cfg.set_title("Configuration File")
    row_cfg.set_subtitle(CONFIG_PATH)
    set_row_icon(row_cfg, "folder-documents-symbolic")
    bak_group.add(row_cfg)

    row_backup = Adw.ActionRow()
    row_backup.set_use_markup(False)
    row_backup.set_title("Export & Import Configuration")
    row_backup.set_subtitle("Save or restore your drawer layout, pinned apps, and custom CSS as JSON")
    set_row_icon(row_backup, "document-save-as-symbolic")

    bak_btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    bak_btns.set_valign(Gtk.Align.CENTER)

    btn_exp = Gtk.Button(label="Export")
    btn_exp.add_css_class("filter-pill")
    btn_exp.connect("clicked", lambda _b: app.on_export_config())
    bak_btns.append(btn_exp)

    btn_imp = Gtk.Button(label="Import")
    btn_imp.add_css_class("filter-pill")
    btn_imp.connect("clicked", lambda _b: app.on_import_config())
    bak_btns.append(btn_imp)

    row_backup.add_suffix(bak_btns)
    bak_group.add(row_backup)
    box.append(bak_group)

    # About (matching bar-gtk / cpupower-gtk)
    box.append(_build_section_header("About", "help-about-symbolic"))
    about_group = Adw.PreferencesGroup()

    row_ver = Adw.ActionRow()
    row_ver.set_title("Version")
    row_ver.set_subtitle(APP_VER)
    set_row_icon(row_ver, "dialog-information-symbolic")
    about_group.add(row_ver)

    row_dev = Adw.ActionRow()
    row_dev.set_title("Developer")
    row_dev.set_subtitle("Marley (marleylinux)")
    set_row_icon(row_dev, "user-info-symbolic")
    about_group.add(row_dev)

    row_repo = Adw.ActionRow()
    row_repo.set_use_markup(False)
    row_repo.set_title("Repository")
    row_repo.set_subtitle(REPO_URL)
    set_row_icon(row_repo, "network-server-symbolic")
    btn_repo = Gtk.Button(icon_name="document-open-symbolic")
    btn_repo.add_css_class("flat")
    btn_repo.set_valign(Gtk.Align.CENTER)
    btn_repo.set_tooltip_text("Open GitHub Repo")
    btn_repo.connect("clicked", lambda _b: Gtk.UriLauncher.new(REPO_URL).launch(app.win, None, None))
    row_repo.add_suffix(btn_repo)
    about_group.add(row_repo)

    box.append(about_group)

    # Standalone centered Factory Reset button (matching bar-gtk / cpupower-gtk)
    reset_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
    reset_box.set_halign(Gtk.Align.CENTER)
    reset_box.set_margin_top(24)
    reset_box.set_margin_bottom(16)

    btn_reset = Gtk.Button()
    btn_reset.add_css_class("destructive-action")
    btn_reset.add_css_class("pill")
    btn_reset.set_tooltip_text("Wipe saved settings and restore defaults")
    reset_in = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    reset_in.append(Gtk.Image.new_from_icon_name("edit-clear-all-symbolic"))
    reset_in.append(Gtk.Label(label="Factory Reset"))
    btn_reset.set_child(reset_in)
    btn_reset.connect("clicked", app.on_factory_reset_clicked)
    reset_box.append(btn_reset)
    box.append(reset_box)
    return scroll
