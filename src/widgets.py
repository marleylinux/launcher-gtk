"""Reusable UI components for launcher-gtk Studio."""
import itertools
import math

from gi.repository import Adw, Gdk, GLib, Gtk, Pango

from styles import (
    _hex_to_rgba,
    _sanitize_font_family,
    _sanitize_hex,
    resolve_drawer_accent,
)

_PREVIEW_SCOPE_COUNTER = itertools.count(1)

_SAMPLE_PREVIEW_APPS = (
    ("Files", "system-file-manager-symbolic", "Browse folders and drives"),
    ("Browser", "web-browser-symbolic", "Surf the web"),
    ("Terminal", "utilities-terminal-symbolic", "Command line shell"),
    ("Media", "applications-multimedia-symbolic", "Play music and video"),
    ("Graphics", "applications-graphics-symbolic", "Create and edit images"),
    ("Settings", "preferences-system-symbolic", "System preferences"),
)

_ANCHOR_ALIGN = {
    "center": (Gtk.Align.CENTER, Gtk.Align.CENTER, ""),
    "top-left": (Gtk.Align.START, Gtk.Align.START, "Top Left"),
    "top-center": (Gtk.Align.CENTER, Gtk.Align.START, "Top Center"),
    "top-right": (Gtk.Align.END, Gtk.Align.START, "Top Right"),
    "bottom-left": (Gtk.Align.START, Gtk.Align.END, "Bottom Left"),
    "bottom-center": (Gtk.Align.CENTER, Gtk.Align.END, "Bottom Center"),
    "bottom-right": (Gtk.Align.END, Gtk.Align.END, "Bottom Right"),
}


def set_row_conflict(row, base_subtitle: str, lock_reason: str | None) -> None:
    """Grey out a conflicting row and append a bold red lock reason."""
    if not hasattr(row, "_conflict_base_title"):
        row._conflict_base_title = row.get_title() or ""
    base_title = row._conflict_base_title
    if lock_reason:
        lock_color = "#ff7b63" if Adw.StyleManager.get_default().get_dark() else "#c01c28"
        row.set_sensitive(False)
        if hasattr(row, "set_use_markup") and hasattr(row, "set_subtitle"):
            esc_title = GLib.markup_escape_text(base_title)
            esc_sub = GLib.markup_escape_text(base_subtitle)
            esc_reason = GLib.markup_escape_text(lock_reason)
            prefix = f"{esc_sub} " if esc_sub else ""
            row.set_title(esc_title)
            row.set_subtitle(
                f"{prefix}<span color='{lock_color}' weight='bold' size='small'>(Locked: {esc_reason})</span>"
            )
            row.set_use_markup(True)
        elif hasattr(row, "set_use_markup"):
            esc_title = GLib.markup_escape_text(base_title)
            esc_reason = GLib.markup_escape_text(lock_reason)
            row.set_title(
                f"{esc_title} <span color='{lock_color}' weight='bold' size='small'>(Locked: {esc_reason})</span>"
            )
            row.set_use_markup(True)
        row.set_tooltip_text(f"Locked: {lock_reason}")
    else:
        row.set_sensitive(True)
        if hasattr(row, "set_use_markup") and hasattr(row, "set_subtitle"):
            row.set_use_markup(False)
            row.set_title(base_title)
            row.set_subtitle(base_subtitle)
        elif hasattr(row, "set_use_markup"):
            row.set_use_markup(False)
            row.set_title(base_title)
        row.set_tooltip_text(None)


def set_card_conflict(btn: Gtk.Button, desc_lbl: Gtk.Label, base_desc: str, lock_reason: str | None) -> None:
    """Grey out a conflicting preset or scheme card and annotate its description."""
    if lock_reason:
        lock_color = "#ff7b63" if Adw.StyleManager.get_default().get_dark() else "#c01c28"
        btn.set_sensitive(False)
        esc_desc = GLib.markup_escape_text(base_desc)
        esc_reason = GLib.markup_escape_text(lock_reason)
        desc_lbl.set_markup(
            f"{esc_desc} <span color='{lock_color}' weight='bold' size='small'>(Locked: {esc_reason})</span>"
        )
        btn.set_tooltip_text(f"Locked: {lock_reason}")
    else:
        btn.set_sensitive(True)
        desc_lbl.set_use_markup(False)
        desc_lbl.set_text(base_desc)
        btn.set_tooltip_text(None)


def set_row_icon(row, icon_name: str) -> None:
    """Attach a prefix icon to an Adw row using add_prefix."""
    if not icon_name:
        return
    img = Gtk.Image.new_from_icon_name(icon_name)
    img.set_valign(Gtk.Align.CENTER)
    row.add_prefix(img)


def _build_section_header(title: str, icon_name: str) -> Gtk.Box:
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
    box.add_css_class("section-title-box")

    icon = Gtk.Image.new_from_icon_name(icon_name)
    icon.add_css_class("category-icon")
    box.append(icon)

    label = Gtk.Label(label=title)
    label.add_css_class("section-title-label")
    box.append(label)
    return box


def _build_monitor_card(
    label: str,
    unit: str,
    icon_name: str,
    initial_value: str = "...",
    tag_text: str | None = None,
    tag_class: str | None = None,
) -> Gtk.Box:
    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    card.add_css_class("monitor-card")
    card.set_hexpand(True)

    top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    top_row.set_hexpand(True)

    icon = Gtk.Image.new_from_icon_name(icon_name)
    icon.add_css_class("monitor-icon")
    top_row.append(icon)

    name_lbl = Gtk.Label(label=label)
    name_lbl.add_css_class("monitor-name-label")
    name_lbl.set_halign(Gtk.Align.START)
    name_lbl.set_hexpand(True)
    top_row.append(name_lbl)

    if tag_text and tag_class:
        tag_lbl = Gtk.Label(label=tag_text)
        tag_lbl.add_css_class("monitor-tag-badge")
        tag_lbl.add_css_class(tag_class)
        tag_lbl.set_halign(Gtk.Align.END)
        top_row.append(tag_lbl)

    card.append(top_row)

    val_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    val_row.set_halign(Gtk.Align.START)
    val_row.set_margin_top(8)

    val_lbl = Gtk.Label(label=initial_value)
    val_lbl.add_css_class("monitor-value-label")
    val_lbl.set_ellipsize(Pango.EllipsizeMode.END)
    val_lbl.set_halign(Gtk.Align.START)
    val_row.append(val_lbl)

    unit_lbl = None
    if unit:
        unit_lbl = Gtk.Label(label=unit)
        unit_lbl.add_css_class("monitor-unit-label")
        unit_lbl.set_valign(Gtk.Align.END)
        unit_lbl.set_margin_bottom(6)
        val_row.append(unit_lbl)
    card.append(val_row)

    card._val_lbl = val_lbl
    card._unit_lbl = unit_lbl
    return card


def prevent_scroll_hijack(scale: Gtk.Scale) -> None:
    """Disable Gtk.Scale wheel scrolling so page scrolling passes cleanly to Gtk.ScrolledWindow."""
    disabled = False
    controllers = scale.observe_controllers()
    if controllers is not None:
        for i in range(controllers.get_n_items()):
            ctrl = controllers.get_item(i)
            if isinstance(ctrl, Gtk.EventControllerScroll):
                ctrl.set_propagation_phase(Gtk.PropagationPhase.NONE)
                disabled = True
        del controllers
    if not disabled:
        ctrl = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.BOTH_AXES)
        ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        ctrl.connect("scroll", lambda *_args: True)
        scale.add_controller(ctrl)


def build_slider_row(
    title: str,
    subtitle: str,
    icon_name: str,
    min_val: float,
    max_val: float,
    step: float,
    value: float,
    fmt,
    on_changed,
) -> tuple[Adw.ActionRow, Gtk.Scale, Gtk.Label]:
    row = Adw.ActionRow()
    row.set_use_markup(False)
    row.set_title(title)
    row.set_subtitle(subtitle)
    set_row_icon(row, icon_name)

    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    box.set_valign(Gtk.Align.CENTER)

    scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, min_val, max_val, step)
    scale.set_size_request(180, -1)
    scale.set_draw_value(False)
    scale.set_value(value)
    prevent_scroll_hijack(scale)

    val_lbl = Gtk.Label(label=fmt(value))
    val_lbl.add_css_class("info-chip")
    val_lbl.set_size_request(56, -1)

    def _on_val_changed(s: Gtk.Scale) -> None:
        v = s.get_value()
        val_lbl.set_text(fmt(v))
        on_changed(v)

    scale.connect("value-changed", _on_val_changed)
    box.append(scale)
    box.append(val_lbl)
    row.add_suffix(box)
    return row, scale, val_lbl


def build_color_row(
    title: str,
    subtitle: str,
    icon_name: str,
    hex_color: str,
    on_changed,
) -> tuple[Adw.ActionRow, Gtk.ColorDialogButton]:
    row = Adw.ActionRow()
    row.set_use_markup(False)
    row.set_title(title)
    row.set_subtitle(subtitle)
    set_row_icon(row, icon_name)

    dialog = Gtk.ColorDialog()
    dialog.set_with_alpha(False)
    btn = Gtk.ColorDialogButton.new(dialog)
    btn.set_valign(Gtk.Align.CENTER)

    rgba = Gdk.RGBA()
    if not rgba.parse(hex_color or "#1a1b26"):
        rgba.parse("#1a1b26")
    btn.set_rgba(rgba)

    def _on_rgba_notify(b: Gtk.ColorDialogButton, _pspec) -> None:
        c = b.get_rgba()
        r = max(0, min(255, int(round(c.red * 255))))
        g = max(0, min(255, int(round(c.green * 255))))
        bl = max(0, min(255, int(round(c.blue * 255))))
        on_changed(f"#{r:02x}{g:02x}{bl:02x}")

    btn.connect("notify::rgba", _on_rgba_notify)
    row.add_suffix(btn)
    return row, btn


def set_color_button_hex(btn: Gtk.ColorDialogButton, hex_color: str) -> None:
    rgba = Gdk.RGBA()
    if rgba.parse(hex_color or "#1a1b26"):
        btn.set_rgba(rgba)


def set_font_button_family(btn: Gtk.FontDialogButton, family: str) -> None:
    """Update a Gtk.FontDialogButton family cleanly without emitting change callbacks."""
    clean = _sanitize_font_family(family)
    btn._syncing_font = True
    try:
        desc = Pango.FontDescription()
        if clean:
            desc.set_family(clean)
        btn.set_font_desc(desc)
    finally:
        btn._syncing_font = False
    clear_btn = getattr(btn, "_clear_btn", None)
    if clear_btn is not None:
        clear_btn.set_sensitive(bool(clean))


def build_font_row(
    title: str,
    subtitle: str,
    icon_name: str,
    initial_family: str,
    on_changed,
) -> tuple[Adw.ActionRow, Gtk.FontDialogButton, Gtk.Button]:
    """Build an ActionRow with a native Gtk.FontDialogButton family picker and clear button."""
    row = Adw.ActionRow()
    row.set_use_markup(False)
    row.set_title(title)
    row.set_subtitle(subtitle)
    set_row_icon(row, icon_name)

    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    box.set_valign(Gtk.Align.CENTER)

    dialog = Gtk.FontDialog()
    btn = Gtk.FontDialogButton.new(dialog)
    btn.set_level(Gtk.FontLevel.FAMILY)
    btn.set_use_font(True)
    btn.set_use_size(False)
    btn.set_valign(Gtk.Align.CENTER)

    clear_btn = Gtk.Button(icon_name="edit-clear-symbolic")
    clear_btn.add_css_class("flat")
    clear_btn.set_valign(Gtk.Align.CENTER)
    clear_btn.set_tooltip_text("Use system default font")

    btn._clear_btn = clear_btn
    set_font_button_family(btn, initial_family)

    def _on_font_desc_notify(b: Gtk.FontDialogButton, _pspec) -> None:
        if getattr(b, "_syncing_font", False):
            return
        desc = b.get_font_desc()
        fam = _sanitize_font_family(desc.get_family() if desc is not None else "")
        clear_btn.set_sensitive(bool(fam))
        on_changed(fam)

    def _on_clear_clicked(_b: Gtk.Button) -> None:
        set_font_button_family(btn, "")
        on_changed("")

    btn.connect("notify::font-desc", _on_font_desc_notify)
    clear_btn.connect("clicked", _on_clear_clicked)

    box.append(btn)
    box.append(clear_btn)
    row.add_suffix(box)
    return row, btn, clear_btn


def build_preset_card(title: str, description: str, icon_name: str, on_clicked) -> Gtk.Button:
    btn = Gtk.Button()
    btn.add_css_class("preset-card-btn")
    btn.set_hexpand(True)

    vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    vbox.set_halign(Gtk.Align.FILL)

    hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    ic = Gtk.Image.new_from_icon_name(icon_name)
    ic.add_css_class("category-icon")
    hdr.append(ic)

    title_lbl = Gtk.Label(label=title)
    title_lbl.add_css_class("heading")
    title_lbl.set_halign(Gtk.Align.START)
    hdr.append(title_lbl)
    vbox.append(hdr)

    desc_lbl = Gtk.Label(label=description)
    desc_lbl.add_css_class("dimmed")
    desc_lbl.set_halign(Gtk.Align.START)
    desc_lbl.set_wrap(True)
    desc_lbl.set_xalign(0)
    vbox.append(desc_lbl)

    btn.set_child(vbox)
    btn.connect("clicked", lambda _b: on_clicked())
    btn._desc_lbl = desc_lbl
    btn._base_desc = description
    return btn


def _hex_to_rgb_unit(hex_color: str) -> tuple[float, float, float]:
    s = hex_color.lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    return (int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0)


def build_color_scheme_card(
    title: str,
    description: str,
    swatch_colors: tuple[str, str, str],
    on_clicked,
) -> Gtk.Button:
    """Build a color scheme preset card with right aligned 3 dot swatch preview."""
    btn = Gtk.Button()
    btn.add_css_class("preset-card-btn")
    btn.set_hexpand(True)

    fallbacks = ("#1a1b26", "#eceff4", "#3584e4")
    rgb_colors = [
        _hex_to_rgb_unit(_sanitize_hex(swatch_colors[i] if i < len(swatch_colors) else None, fallbacks[i]))
        for i in range(3)
    ]

    vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    vbox.set_halign(Gtk.Align.FILL)

    hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    title_lbl = Gtk.Label(label=title)
    title_lbl.add_css_class("heading")
    title_lbl.set_halign(Gtk.Align.START)
    title_lbl.set_hexpand(True)
    hdr.append(title_lbl)

    swatch = Gtk.DrawingArea()
    swatch.set_content_width(48)
    swatch.set_content_height(16)
    swatch.set_valign(Gtk.Align.CENTER)

    def _draw_swatch(_area, cr, _w, h, cols=rgb_colors):
        r = 6.0
        cy = h / 2.0
        stroke_rgba = (1.0, 1.0, 1.0, 0.28) if Adw.StyleManager.get_default().get_dark() else (0.0, 0.0, 0.0, 0.22)
        for idx, (red, green, blue) in enumerate(cols):
            cx = 8.0 + idx * 16.0
            cr.arc(cx, cy, r, 0, 2 * math.pi)
            cr.set_source_rgb(red, green, blue)
            cr.fill_preserve()
            cr.set_source_rgba(*stroke_rgba)
            cr.set_line_width(1.0)
            cr.stroke()

    swatch.set_draw_func(_draw_swatch)
    hdr.append(swatch)
    vbox.append(hdr)

    desc_lbl = Gtk.Label(label=description)
    desc_lbl.add_css_class("dimmed")
    desc_lbl.set_halign(Gtk.Align.START)
    desc_lbl.set_wrap(True)
    desc_lbl.set_xalign(0)
    vbox.append(desc_lbl)

    btn.set_child(vbox)
    btn.connect("clicked", lambda _b: on_clicked())
    btn._desc_lbl = desc_lbl
    btn._base_desc = description
    return btn


class DrawerPreviewCard(Gtk.Box):
    """Compact live GTK preview of the drawer appearance and framing."""

    def __init__(self, initial_dcfg: dict | None = None, theme_key: str = "default") -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add_css_class("preview-frame-card")
        self.add_css_class("drawer-preview-card")
        self.set_hexpand(True)

        self._scope_class = f"drawer-preview-scope-{next(_PREVIEW_SCOPE_COUNTER)}"
        self.add_css_class(self._scope_class)

        self._css_provider = Gtk.CssProvider()
        self._attached_display: Gdk.Display | None = None
        self.connect("map", self._on_map)
        self.connect("unmap", self._on_unmap)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        header.set_hexpand(True)

        self._mode_icon = Gtk.Image.new_from_icon_name("view-fullscreen-symbolic")
        self._mode_icon.add_css_class("monitor-icon")
        header.append(self._mode_icon)

        title_lbl = Gtk.Label(label="Live Drawer Preview")
        title_lbl.add_css_class("monitor-name-label")
        title_lbl.set_halign(Gtk.Align.START)
        title_lbl.set_hexpand(True)
        header.append(title_lbl)

        self._mode_chip = Gtk.Label(label="Fullscreen")
        self._mode_chip.add_css_class("info-chip")
        header.append(self._mode_chip)

        self._meta_chip = Gtk.Label(label="90% opacity")
        self._meta_chip.add_css_class("info-chip")
        header.append(self._meta_chip)

        self.append(header)

        self._stage = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._stage.add_css_class("drawer-preview-stage")
        self._stage.set_overflow(Gtk.Overflow.HIDDEN)
        self._stage.set_hexpand(True)
        self._stage.set_size_request(-1, 240)

        self._backdrop = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._backdrop.add_css_class("drawer-preview-backdrop")
        self._backdrop.set_hexpand(True)
        self._backdrop.set_vexpand(True)

        self._panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self._panel.add_css_class("drawer-preview-panel")
        self._panel.set_hexpand(True)
        self._panel.set_vexpand(True)

        self._search_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._search_box.add_css_class("drawer-preview-search")
        self._search_box.set_halign(Gtk.Align.CENTER)
        self._search_box.set_size_request(260, -1)

        search_icon = Gtk.Image.new_from_icon_name("system-search-symbolic")
        search_icon.set_pixel_size(13)
        search_icon.add_css_class("drawer-preview-search-icon")
        self._search_box.append(search_icon)

        self._search_lbl = Gtk.Label(label="Search applications...")
        self._search_lbl.add_css_class("drawer-preview-search-text")
        self._search_lbl.set_halign(Gtk.Align.START)
        self._search_lbl.set_hexpand(True)
        self._search_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        self._search_box.append(self._search_lbl)

        count_lbl = Gtk.Label(label="24")
        count_lbl.add_css_class("drawer-preview-count")
        self._search_box.append(count_lbl)

        self._panel.append(self._search_box)

        self._cat_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._cat_box.set_halign(Gtk.Align.CENTER)
        for idx, cat_name in enumerate(("All", "Internet", "Games", "Utilities")):
            pill = Gtk.Label(label=cat_name)
            pill.add_css_class("drawer-preview-cat")
            if idx == 0:
                pill.add_css_class("active")
            self._cat_box.append(pill)
        self._panel.append(self._cat_box)

        self._grid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._grid.set_halign(Gtk.Align.CENTER)
        self._grid.set_vexpand(True)
        self._grid.set_valign(Gtk.Align.CENTER)

        self._tiles: list[tuple[Gtk.Box, Gtk.Image, Gtk.Label]] = []
        for idx, (app_name, icon_name, _app_desc) in enumerate(_SAMPLE_PREVIEW_APPS):
            tile = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            tile.add_css_class("drawer-preview-tile")
            tile.set_size_request(54, -1)
            if idx == 0:
                tile.add_css_class("selected")

            img = Gtk.Image.new_from_icon_name(icon_name)
            img.set_pixel_size(24)
            img.add_css_class("drawer-preview-app-icon")
            tile.append(img)

            lbl = Gtk.Label(label=app_name)
            lbl.add_css_class("drawer-preview-app-label")
            lbl.set_ellipsize(Pango.EllipsizeMode.END)
            tile.append(lbl)

            self._grid.append(tile)
            self._tiles.append((tile, img, lbl))

        self._panel.append(self._grid)

        self._list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        self._list_box.set_halign(Gtk.Align.FILL)
        self._list_box.set_vexpand(True)
        self._list_box.set_valign(Gtk.Align.CENTER)
        self._list_box.set_visible(False)

        self._list_descs: list[Gtk.Label] = []
        for idx, (app_name, icon_name, app_desc) in enumerate(_SAMPLE_PREVIEW_APPS[:4]):
            lrow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            lrow.add_css_class("drawer-preview-list-row")
            if idx == 0:
                lrow.add_css_class("selected")

            limg = Gtk.Image.new_from_icon_name(icon_name)
            limg.set_pixel_size(15)
            limg.add_css_class("drawer-preview-app-icon")
            lrow.append(limg)

            ltext = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
            ltext.set_hexpand(True)
            ltext.set_valign(Gtk.Align.CENTER)

            ltitle = Gtk.Label(label=app_name)
            ltitle.add_css_class("drawer-preview-list-title")
            ltitle.set_halign(Gtk.Align.START)
            ltitle.set_ellipsize(Pango.EllipsizeMode.END)
            ltext.append(ltitle)

            ldesc = Gtk.Label(label=app_desc)
            ldesc.add_css_class("drawer-preview-list-desc")
            ldesc.set_halign(Gtk.Align.START)
            ldesc.set_ellipsize(Pango.EllipsizeMode.END)
            ltext.append(ldesc)
            self._list_descs.append(ldesc)

            lrow.append(ltext)
            self._list_box.append(lrow)

        self._panel.append(self._list_box)

        self._footer_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._footer_box.add_css_class("drawer-preview-footer")

        self._settings_btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self._settings_btn_box.add_css_class("drawer-preview-footer-btn")
        settings_ic = Gtk.Image.new_from_icon_name("preferences-system-symbolic")
        settings_ic.set_pixel_size(11)
        self._settings_btn_box.append(settings_ic)
        self._footer_box.append(self._settings_btn_box)

        spacer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        spacer.set_hexpand(True)
        self._footer_box.append(spacer)

        self._power_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        for p_icon in (
            "system-lock-screen-symbolic",
            "system-reboot-symbolic",
            "system-shutdown-symbolic",
        ):
            chip = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
            chip.add_css_class("drawer-preview-footer-btn")
            ic = Gtk.Image.new_from_icon_name(p_icon)
            ic.set_pixel_size(11)
            chip.append(ic)
            self._power_box.append(chip)
        self._footer_box.append(self._power_box)

        self._panel.append(self._footer_box)
        self._backdrop.append(self._panel)
        self._stage.append(self._backdrop)
        self.append(self._stage)

        if initial_dcfg is not None:
            self.update_preview(initial_dcfg, theme_key)

    def _on_map(self, _widget) -> None:
        if self._attached_display is not None:
            return
        display = self.get_display() or Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(
                display,
                self._css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 10,
            )
            self._attached_display = display

    def _on_unmap(self, _widget) -> None:
        if self._attached_display is not None:
            Gtk.StyleContext.remove_provider_for_display(self._attached_display, self._css_provider)
            self._attached_display = None

    def update_preview(self, dcfg: dict, theme_key: str = "default") -> None:
        """Refresh preview framing, colors, typography, and visible sections."""
        cfg = dcfg or {}
        layout_mode = str(cfg.get("layout_mode", "fullscreen")).lower()
        is_floating = layout_mode == "floating"
        view_mode = str(cfg.get("view_mode", "grid")).lower()
        is_list = view_mode == "list"
        anchor = str(cfg.get("panel_anchor", "center")).lower()
        anchor_halign, anchor_valign, anchor_label = _ANCHOR_ALIGN.get(
            anchor,
            (Gtk.Align.CENTER, Gtk.Align.CENTER, ""),
        )

        opacity = max(0.0, min(1.0, float(cfg.get("opacity", 0.90))))
        backdrop_opacity = max(0.0, min(1.0, float(cfg.get("backdrop_opacity", 0.42))))
        card_opacity = max(0.0, min(1.0, float(cfg.get("card_opacity", 0.06))))
        border_opacity = max(0.0, min(1.0, float(cfg.get("border_opacity", 0.14))))

        bg_rgba = _hex_to_rgba(cfg.get("bg_color", "#1a1b26"), opacity)
        fg_color = _sanitize_hex(cfg.get("fg_color"), "#eceff4")
        fg_muted = _hex_to_rgba(fg_color, 0.72)
        fg_soft = _hex_to_rgba(fg_color, 0.85)
        card_rgba = _hex_to_rgba(cfg.get("card_bg_color", "#ffffff"), card_opacity)
        border_rgba = _hex_to_rgba(cfg.get("border_color", "#ffffff"), border_opacity)

        accent, accent_fg = resolve_drawer_accent(cfg, theme_key)
        accent_soft = _hex_to_rgba(accent, 0.22)

        radius = max(0, min(24, int(cfg.get("border_radius", 24 if is_floating else 0))))
        tile_radius = max(0, min(16, int(cfg.get("tile_radius", 16))))
        border_w = max(0, min(12, int(cfg.get("border_width", 1))))
        font_size = max(10, min(24, int(cfg.get("font_size", 13))))
        preview_font_px = max(9, min(13, font_size - 2))
        font_family = _sanitize_font_family(cfg.get("font_family", ""))
        font_rule = f'font-family: "{font_family}", sans-serif;' if font_family else ""

        raw_panel_border = str(cfg.get("panel_border_color") or "").strip()
        panel_border_col = _sanitize_hex(raw_panel_border, border_rgba) if raw_panel_border else border_rgba

        backdrop_bg = f"rgba(0, 0, 0, {backdrop_opacity:.2f})" if is_floating else "transparent"
        backdrop_pad = "10px 14px" if is_floating else "0px"
        panel_radius = f"{radius}px" if is_floating else "0px"
        panel_border = f"{border_w}px solid {panel_border_col}" if border_w > 0 else "none"
        panel_pad = "10px 14px 8px 14px" if is_floating else "14px 22px 10px 22px"
        shadow_css = (
            "box-shadow: 0 12px 28px rgba(0, 0, 0, 0.45);"
            if (is_floating and cfg.get("shadow", True))
            else "box-shadow: none;"
        )

        if is_floating:
            self._panel.set_halign(anchor_halign)
            self._panel.set_valign(anchor_valign)
            self._panel.set_size_request(320 if is_list else 360, 168)
            self._search_box.set_size_request(240, -1)
        else:
            self._panel.set_halign(Gtk.Align.FILL)
            self._panel.set_valign(Gtk.Align.FILL)
            self._panel.set_size_request(-1, -1)
            self._search_box.set_size_request(320, -1)

        self._mode_icon.set_from_icon_name(
            "window-maximize-symbolic" if is_floating else "view-fullscreen-symbolic"
        )
        if is_floating:
            mode_text = f"Floating ({anchor_label})" if anchor_label else "Floating Panel"
        else:
            mode_text = "Fullscreen Overlay"
        self._mode_chip.set_text(mode_text)

        cols = max(2, min(12, int(cfg.get("columns", 6))))
        if is_list:
            self._meta_chip.set_text(f"{int(round(opacity * 100))}% opacity  |  List view")
        else:
            self._meta_chip.set_text(f"{int(round(opacity * 100))}% opacity  |  {cols} cols")

        placeholder = str(cfg.get("search_placeholder") or "Search applications...").strip()
        self._search_lbl.set_text(placeholder or "Search applications...")

        self._cat_box.set_visible(bool(cfg.get("show_categories", True)))
        self._grid.set_visible(not is_list)
        self._list_box.set_visible(is_list)

        show_labels = bool(cfg.get("show_labels", True))
        show_descs = bool(cfg.get("show_descriptions", False))
        raw_icon = max(24, min(128, int(cfg.get("icon_size", 64))))
        preview_icon_px = max(16, min(30, int(round(raw_icon * 0.36))))
        max_tiles = 4 if is_floating else len(self._tiles)
        visible_tiles = max(2, min(max_tiles, cols))

        for idx, (tile, img, lbl) in enumerate(self._tiles):
            tile.set_visible(idx < visible_tiles)
            img.set_pixel_size(preview_icon_px)
            lbl.set_visible(show_labels)

        for ldesc in self._list_descs:
            ldesc.set_visible(show_descs)

        show_power = bool(cfg.get("show_power_bar", True))
        show_settings = bool(cfg.get("show_settings_btn", True))
        self._power_box.set_visible(show_power)
        self._settings_btn_box.set_visible(show_settings)
        self._footer_box.set_visible(show_power or show_settings)

        scope = f".{self._scope_class}"
        css = f"""
{scope} .drawer-preview-stage {{
    border-radius: 14px;
    border: 1px solid color-mix(in srgb, var(--window-fg-color) 12%, transparent);
    background-image: linear-gradient(135deg, #25334a 0%, #392b58 52%, #1d3c45 100%);
}}

{scope} .drawer-preview-backdrop {{
    background-color: {backdrop_bg};
    padding: {backdrop_pad};
}}

{scope} .drawer-preview-panel {{
    background-color: {bg_rgba};
    color: {fg_color};
    border-radius: {panel_radius};
    border: {panel_border};
    padding: {panel_pad};
    {shadow_css}
    {font_rule}
    font-size: {preview_font_px}px;
}}

{scope} .drawer-preview-search {{
    background-color: {card_rgba};
    color: {fg_color};
    border: 1px solid {accent};
    border-radius: 10px;
    padding: 5px 10px;
    box-shadow: 0 0 0 2px {accent_soft};
}}

{scope} .drawer-preview-search-icon {{
    color: {fg_muted};
}}

{scope} .drawer-preview-search-text {{
    color: {fg_muted};
    font-size: {preview_font_px}px;
    font-weight: 600;
}}

{scope} .drawer-preview-count {{
    background-color: {card_rgba};
    color: {fg_muted};
    border: 1px solid {border_rgba};
    border-radius: 7px;
    padding: 1px 6px;
    font-size: {max(8, preview_font_px - 2)}px;
    font-weight: 700;
}}

{scope} .drawer-preview-cat {{
    background-color: {card_rgba};
    color: {fg_soft};
    border: 1px solid {border_rgba};
    border-radius: 8px;
    padding: 2px 8px;
    font-size: {max(8, preview_font_px - 1)}px;
    font-weight: 700;
}}

{scope} .drawer-preview-cat.active {{
    background-color: {accent};
    color: {accent_fg};
    border-color: {accent};
}}

{scope} .drawer-preview-tile {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: {tile_radius}px;
    padding: 6px 5px;
}}

{scope} .drawer-preview-tile.selected {{
    background-color: {accent_soft};
    border-color: {accent};
}}

{scope} .drawer-preview-app-icon {{
    color: {fg_color};
}}

{scope} .drawer-preview-app-label {{
    color: {fg_color};
    font-size: {max(8, preview_font_px - 1)}px;
    font-weight: 700;
}}

{scope} .drawer-preview-list-row {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: {tile_radius}px;
    padding: 4px 8px;
}}

{scope} .drawer-preview-list-row.selected {{
    background-color: {accent_soft};
    border-color: {accent};
}}

{scope} .drawer-preview-list-title {{
    color: {fg_color};
    font-size: {preview_font_px}px;
    font-weight: 700;
}}

{scope} .drawer-preview-list-desc {{
    color: {fg_muted};
    font-size: {max(8, preview_font_px - 1)}px;
    font-weight: 500;
}}

{scope} .drawer-preview-footer {{
    border-top: 1px solid {border_rgba};
    padding-top: 6px;
}}

{scope} .drawer-preview-footer-btn {{
    background-color: {card_rgba};
    color: {fg_color};
    border: 1px solid {border_rgba};
    border-radius: 6px;
    padding: 3px 6px;
}}
"""
        self._css_provider.load_from_string(css)
