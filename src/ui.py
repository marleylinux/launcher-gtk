"""Main application window layout for launcher-gtk Studio."""
from gi.repository import Adw, Gio, GObject, Gtk

from constants import APP_NAME
from pages import (
    _build_appearance_page,
    _build_apps_page,
    _build_custom_css_page,
    _build_layout_page,
    _build_overview_page,
    _build_settings_page,
)

SETTINGS_KEYWORDS = "settings autostart backup export import reset factory accent theme color about"

TOP_NAV_ITEMS: list[tuple[str, str, str, str]] = [
    ("overview", "Overview", "view-grid-symbolic", "overview status daemon start stop open drawer reload preset wayland monitors keybind"),
]

SIDEBAR_CATEGORIES: list[tuple[str, str, list[tuple[str, str, str, str]]]] = [
    (
        "Drawer",
        "view-app-grid-symbolic",
        [
            ("layout", "Layout & Behavior", "view-fullscreen-symbolic", "layout fullscreen floating panel spotlight monitor columns icon size spacing categories pinned labels power bar search sort"),
            ("apps", "Pinned & Hidden Apps", "starred-symbolic", "pinned favorites hidden apps applications reorder hide unhide"),
        ],
    ),
    (
        "Appearance",
        "preferences-color-symbolic",
        [
            ("appearance", "Colors & Fonts", "color-select-symbolic", "colors scheme schemes opacity backdrop background foreground border radius shadow accent font family size"),
            ("custom_css", "Custom CSS", "document-edit-symbolic", "custom css overrides stylesheet snippets glow hover"),
        ],
    ),
]


def build_main_window(app) -> Adw.ApplicationWindow:
    """Build the Studio window with collapsible sidebar, search, and Refresh pill."""
    win = Adw.ApplicationWindow(application=app)
    win.set_default_size(1120, 800)
    win.set_title(APP_NAME)
    win.add_css_class("launcher-gtk-win")

    app.btn_refresh = Gtk.Button()
    refresh_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    refresh_box.append(Gtk.Image.new_from_icon_name("view-refresh-symbolic"))
    refresh_box.append(Gtk.Label(label="Refresh"))
    app.btn_refresh.set_child(refresh_box)
    app.btn_refresh.add_css_class("net-action-btn")
    app.btn_refresh.add_css_class("pill")
    app.btn_refresh.set_valign(Gtk.Align.CENTER)
    app.btn_refresh.set_tooltip_text("Refresh apps, status, and reload daemon (F5)")
    app.btn_refresh.connect("clicked", app.on_refresh_clicked)

    app.menu_btn = Gtk.MenuButton(icon_name="open-menu-symbolic")
    app.menu_btn.set_tooltip_text("Main Menu")

    view_stack = Adw.ViewStack()
    view_stack.set_vexpand(True)
    app.view_stack = view_stack

    view_stack.add_named(_build_overview_page(app), "overview")
    view_stack.add_named(_build_layout_page(app), "layout")
    view_stack.add_named(_build_apps_page(app), "apps")
    view_stack.add_named(_build_appearance_page(app), "appearance")
    view_stack.add_named(_build_custom_css_page(app), "custom_css")
    view_stack.add_named(_build_settings_page(app), "settings")

    split_view = Adw.OverlaySplitView()
    split_view.set_sidebar_position(Gtk.PackType.START)
    split_view.set_min_sidebar_width(220)
    split_view.set_max_sidebar_width(275)
    split_view.set_sidebar_width_fraction(0.22)
    split_view.set_show_sidebar(True)

    bp = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 780sp"))
    bp.add_setter(split_view, "collapsed", True)
    win.add_breakpoint(bp)

    sidebar_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    sidebar_box.add_css_class("sidebar-pane")

    sidebar_header = Adw.HeaderBar()
    sidebar_header.add_css_class("sidebar-header")
    sidebar_header.set_show_end_title_buttons(False)

    sidebar_title = Gtk.Label(label=APP_NAME)
    sidebar_title.add_css_class("title")
    sidebar_header.set_title_widget(sidebar_title)
    sidebar_header.pack_end(app.menu_btn)
    sidebar_box.append(sidebar_header)

    search_wrap = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
    search_wrap.add_css_class("sidebar-search-wrap")
    sidebar_search = Gtk.SearchEntry()
    sidebar_search.set_hexpand(True)
    sidebar_search.set_placeholder_text("Search controls…")
    sidebar_search.set_tooltip_text("Filter sidebar by name or keyword (Ctrl+F)")
    search_wrap.append(sidebar_search)
    sidebar_box.append(search_wrap)
    app.sidebar_search = sidebar_search

    nav_scroll = Gtk.ScrolledWindow()
    nav_scroll.set_vexpand(True)
    nav_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

    nav_container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    nav_container.add_css_class("sidebar-nav-list")
    nav_scroll.set_child(nav_container)
    sidebar_box.append(nav_scroll)

    nav_buttons: dict[str, Gtk.Button] = {}
    nav_keywords: dict[str, str] = {}
    nav_parent_cat: dict[str, str] = {}
    cat_widgets: dict[str, dict] = {}

    raw_exp = (app.cfg.get("ui") or {}).get("sidebar_expanded")
    saved_expanded = set(raw_exp if isinstance(raw_exp, list) else ["Drawer", "Appearance"])

    def _make_nav_button(page_id: str, label: str, icon_name: str, is_child: bool = False) -> Gtk.Button:
        btn = Gtk.Button()
        btn.add_css_class("flat")
        btn.add_css_class("sidebar-nav-btn")
        if is_child:
            btn.add_css_class("sidebar-child-btn")

        inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        ic = Gtk.Image.new_from_icon_name(icon_name)
        ic.add_css_class("sidebar-row-icon")
        inner.append(ic)

        lbl = Gtk.Label(label=label)
        lbl.set_halign(Gtk.Align.START)
        lbl.set_hexpand(True)
        inner.append(lbl)

        btn.set_child(inner)
        btn.connect("clicked", lambda _b, pid=page_id: _select_page(pid))
        nav_buttons[page_id] = btn
        return btn

    for page_id, label, icon_name, keywords in TOP_NAV_ITEMS:
        btn = _make_nav_button(page_id, label, icon_name, is_child=False)
        nav_keywords[page_id] = f"{label.lower()} {keywords}"
        nav_container.append(btn)

    top_sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
    top_sep.add_css_class("sidebar-section-sep")
    nav_container.append(top_sep)

    def _set_category_expanded(cat_name: str, expanded: bool, persist: bool = True) -> None:
        info = cat_widgets.get(cat_name)
        if not info:
            return
        info["revealer"].set_reveal_child(expanded)
        info["chevron"].set_from_icon_name("pan-down-symbolic" if expanded else "pan-end-symbolic")
        if expanded:
            info["header_btn"].add_css_class("expanded")
        else:
            info["header_btn"].remove_css_class("expanded")
        if persist:
            info["user_expanded"] = expanded
            cur = [k for k, v in cat_widgets.items() if v["user_expanded"]]
            app.cfg.setdefault("ui", {})["sidebar_expanded"] = cur
            app.save_config_only()

    for cat_title, cat_icon, entries in SIDEBAR_CATEGORIES:
        cat_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        hdr_btn = Gtk.Button()
        hdr_btn.add_css_class("flat")
        hdr_btn.add_css_class("sidebar-cat-btn")

        hdr_inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        ic = Gtk.Image.new_from_icon_name(cat_icon)
        ic.add_css_class("sidebar-cat-icon")
        hdr_inner.append(ic)

        lbl = Gtk.Label(label=cat_title)
        lbl.add_css_class("sidebar-cat-label")
        lbl.set_halign(Gtk.Align.START)
        lbl.set_hexpand(True)
        hdr_inner.append(lbl)

        active_dot = Gtk.Box()
        active_dot.add_css_class("sidebar-cat-dot")
        active_dot.set_valign(Gtk.Align.CENTER)
        active_dot.set_visible(False)
        hdr_inner.append(active_dot)

        is_open = cat_title in saved_expanded
        chevron = Gtk.Image.new_from_icon_name("pan-down-symbolic" if is_open else "pan-end-symbolic")
        chevron.add_css_class("sidebar-chevron")
        hdr_inner.append(chevron)

        hdr_btn.set_child(hdr_inner)
        cat_wrap.append(hdr_btn)

        revealer = Gtk.Revealer()
        revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        revealer.set_transition_duration(180)
        revealer.set_reveal_child(is_open)

        children_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        children_box.add_css_class("sidebar-children-box")

        child_ids: list[str] = []
        for page_id, label, icon_name, keywords in entries:
            cbtn = _make_nav_button(page_id, label, icon_name, is_child=True)
            nav_keywords[page_id] = f"{label.lower()} {cat_title.lower()} {keywords}"
            nav_parent_cat[page_id] = cat_title
            children_box.append(cbtn)
            child_ids.append(page_id)

        revealer.set_child(children_box)
        cat_wrap.append(revealer)
        nav_container.append(cat_wrap)

        if is_open:
            hdr_btn.add_css_class("expanded")

        cat_widgets[cat_title] = {
            "wrap": cat_wrap,
            "header_btn": hdr_btn,
            "chevron": chevron,
            "active_dot": active_dot,
            "revealer": revealer,
            "child_ids": child_ids,
            "user_expanded": is_open,
        }

        hdr_btn.connect(
            "clicked",
            lambda _b, cname=cat_title: _set_category_expanded(
                cname, not cat_widgets[cname]["revealer"].get_reveal_child(), persist=True
            ),
        )

    empty_search = Adw.StatusPage()
    empty_search.set_icon_name("edit-find-symbolic")
    empty_search.set_title("No Match")
    empty_search.set_description("Try another keyword")
    empty_search.add_css_class("compact")
    empty_search.set_visible(False)
    nav_container.append(empty_search)

    footer_sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
    footer_sep.add_css_class("sidebar-footer-sep")
    sidebar_box.append(footer_sep)

    btn_settings = Gtk.Button()
    btn_settings.add_css_class("flat")
    btn_settings.add_css_class("sidebar-pinned-btn")
    set_inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    set_ic = Gtk.Image.new_from_icon_name("preferences-system-symbolic")
    set_ic.add_css_class("sidebar-row-icon")
    set_inner.append(set_ic)
    set_lbl = Gtk.Label(label="Settings")
    set_lbl.set_halign(Gtk.Align.START)
    set_lbl.set_hexpand(True)
    set_inner.append(set_lbl)
    btn_settings.set_child(set_inner)
    sidebar_box.append(btn_settings)
    nav_buttons["settings"] = btn_settings

    def _select_page(page_id: str) -> None:
        view_stack.set_visible_child_name(page_id)
        if page_id == "custom_css" and hasattr(app, "refresh_custom_css_page"):
            app.refresh_custom_css_page(force=False)
        for pid, btn in nav_buttons.items():
            if pid == page_id:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")

        parent_cat = nav_parent_cat.get(page_id)
        for cname, info in cat_widgets.items():
            is_owner = cname == parent_cat
            info["active_dot"].set_visible(is_owner)
            if is_owner:
                info["header_btn"].add_css_class("has-active")
            else:
                info["header_btn"].remove_css_class("has-active")

        if split_view.get_collapsed():
            split_view.set_show_sidebar(False)

    btn_settings.connect("clicked", lambda _b: _select_page("settings"))

    def _on_search_changed(entry: Gtk.SearchEntry) -> None:
        q = entry.get_text().strip().lower()
        tokens = q.split() if q else []
        any_visible = False

        for page_id, _lbl, _ic, _kw in TOP_NAV_ITEMS:
            match = (not tokens) or all(t in nav_keywords[page_id] for t in tokens)
            nav_buttons[page_id].set_visible(match)
            if match:
                any_visible = True

        top_sep.set_visible(not tokens)

        for cname, info in cat_widgets.items():
            cat_has_match = False
            for pid in info["child_ids"]:
                match = (not tokens) or all(t in nav_keywords[pid] for t in tokens)
                nav_buttons[pid].set_visible(match)
                if match:
                    cat_has_match = True
                    any_visible = True

            if tokens:
                info["wrap"].set_visible(cat_has_match)
                if cat_has_match:
                    _set_category_expanded(cname, True, persist=False)
            else:
                info["wrap"].set_visible(True)
                _set_category_expanded(cname, info["user_expanded"], persist=False)

        settings_match = (not tokens) or all(t in SETTINGS_KEYWORDS for t in tokens)
        if settings_match and tokens:
            any_visible = True
            btn_settings.add_css_class("search-match")
        else:
            btn_settings.remove_css_class("search-match")

        empty_search.set_visible(bool(tokens) and not any_visible)

    def _on_search_activate(entry: Gtk.SearchEntry) -> None:
        q = entry.get_text().strip().lower()
        if not q:
            return
        tokens = q.split()
        for page_id, kw in nav_keywords.items():
            if all(t in kw for t in tokens):
                parent = nav_parent_cat.get(page_id)
                if parent:
                    _set_category_expanded(parent, True, persist=True)
                _select_page(page_id)
                return
        if all(t in SETTINGS_KEYWORDS for t in tokens):
            _select_page("settings")

    sidebar_search.connect("search-changed", _on_search_changed)
    sidebar_search.connect("activate", _on_search_activate)
    app.select_page = _select_page

    split_view.set_sidebar(sidebar_box)

    content_toolbar_view = Adw.ToolbarView()
    content_header = Adw.HeaderBar()
    content_header.add_css_class("main-header")

    app.btn_sidebar = Gtk.ToggleButton(icon_name="sidebar-show-symbolic")
    app.btn_sidebar.set_tooltip_text("Toggle Sidebar")
    content_header.pack_start(app.btn_sidebar)

    split_view.bind_property(
        "show-sidebar",
        app.btn_sidebar,
        "active",
        GObject.BindingFlags.BIDIRECTIONAL | GObject.BindingFlags.SYNC_CREATE,
    )

    app.window_title = Adw.WindowTitle()
    app.window_title.set_title("Overview")
    app.window_title.set_subtitle("Wayland App Drawer Studio")
    content_header.set_title_widget(app.window_title)

    content_header.pack_end(app.btn_refresh)
    content_toolbar_view.add_top_bar(content_header)

    stopped_banner = Adw.Banner.new("Resident drawer daemon is stopped. Start it for instant keybind toggling.")
    stopped_banner.set_button_label("Start Daemon")
    stopped_banner.set_revealed(False)
    stopped_banner.connect("button-clicked", lambda _b: app.on_start_daemon())
    app.stopped_banner = stopped_banner
    content_toolbar_view.add_top_bar(stopped_banner)

    layer_shell_banner = Adw.Banner.new("gtk4-layer-shell is not active. Drawer is running in fallback window mode.")
    layer_shell_banner.set_revealed(False)
    app.layer_shell_banner = layer_shell_banner
    content_toolbar_view.add_top_bar(layer_shell_banner)

    content_toolbar_view.set_content(view_stack)
    split_view.set_content(content_toolbar_view)

    page_titles = {
        "overview": "Overview",
        "layout": "Layout & Behavior",
        "apps": "Pinned & Hidden Apps",
        "appearance": "Colors & Fonts",
        "custom_css": "Custom CSS",
        "settings": "Settings",
    }

    def update_header_title(stack, _paramspec):
        name = stack.get_visible_child_name() or "overview"
        app.window_title.set_title(page_titles.get(name, APP_NAME))

    view_stack.connect("notify::visible-child-name", update_header_title)
    _select_page("overview")
    update_header_title(view_stack, None)

    toast_overlay = Adw.ToastOverlay()
    toast_overlay.set_child(split_view)
    win.set_content(toast_overlay)
    app.toast_overlay = toast_overlay

    gmenu = Gio.Menu.new()

    theme_menu = Gio.Menu.new()
    theme_menu.append("Adwaita Default", "app.theme-color::default")
    theme_menu.append("Ryzen Red", "app.theme-color::ryzen")
    theme_menu.append("DLSS Green", "app.theme-color::geforce")
    theme_menu.append("14nm+++ Blue", "app.theme-color::intel")
    theme_menu.append("Archbtw Blue", "app.theme-color::arch")
    theme_menu.append("Saints Purple", "app.theme-color::saints")
    theme_menu.append("Noctua Brown", "app.theme-color::noctua")

    section_theme = Gio.Menu.new()
    section_theme.append_submenu("Accent Color", theme_menu)
    gmenu.append_section(None, section_theme)

    section_about = Gio.Menu.new()
    section_about.append(f"About {APP_NAME}", "app.about")
    gmenu.append_section(None, section_about)

    app.menu_btn.set_menu_model(gmenu)
    return win
