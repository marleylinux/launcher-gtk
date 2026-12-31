"""CSS styles for launcher-gtk Studio GUI and live Wayland drawer overlay."""
import re

from constants import THEME_PALETTES

GUI_CSS = """
:root {
    --semantic-green: #30d158;
    --semantic-yellow: #ffd60a;
    --semantic-red: #ed1c24;
    --arch-sidebar-bg: color-mix(in srgb, var(--window-bg-color) 98%, var(--window-fg-color));
    --cpu-badge-fg: #4cc9f0;
    --cpu-badge-bg: rgba(76, 201, 240, 0.14);
    --gpu-badge-fg: #c77dff;
    --gpu-badge-bg: rgba(199, 125, 255, 0.14);
    --thermal-badge-fg: #ff9f0a;
    --thermal-badge-bg: rgba(255, 159, 10, 0.14);
    --voltage-badge-fg: #ffd60a;
    --voltage-badge-bg: rgba(255, 214, 10, 0.14);
    --live-badge-fg: #30d158;
    --live-badge-bg: rgba(48, 209, 88, 0.14);
    --memory-badge-fg: #5ac8fa;
    --memory-badge-bg: rgba(90, 200, 250, 0.14);
}

window.launcher-gtk-win {
    background-color: var(--window-bg-color);
}

.main-header,
.sidebar-header {
    background-color: transparent;
    box-shadow: none;
    border-bottom: none;
}

.hero-box {
    padding: 24px;
    margin-bottom: 16px;
    background: radial-gradient(
        circle at top center,
        color-mix(in srgb, var(--accent-bg-color) 18%, transparent) 0%,
        color-mix(in srgb, var(--accent-bg-color) 5%, transparent) 40%,
        transparent 100%
    );
    border-radius: 24px;
    border: 1px solid color-mix(in srgb, var(--accent-bg-color) 15%, transparent);
}

.hero-icon {
    color: var(--accent-color);
    -gtk-icon-shadow: 0 0 20px color-mix(in srgb, var(--accent-bg-color) 50%, transparent);
}

.hero-title {
    font-size: 30px;
    font-weight: 900;
    letter-spacing: -1.2px;
    color: var(--window-fg-color);
    text-shadow: 0 2px 4px rgba(0, 0, 0, 0.15);
}

.hero-subtitle {
    font-size: 13px;
    font-weight: 700;
    color: color-mix(in srgb, var(--window-fg-color) 62%, transparent);
}

.live-status-pill {
    background-color: color-mix(in srgb, var(--semantic-green) 20%, transparent);
    color: var(--semantic-green);
    border: 1px solid color-mix(in srgb, var(--semantic-green) 40%, transparent);
    border-radius: 14px;
    padding: 4px 12px;
    font-size: 11px;
    font-weight: bold;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}

.live-status-pill.off {
    background-color: color-mix(in srgb, var(--window-fg-color) 8%, transparent);
    color: color-mix(in srgb, var(--window-fg-color) 55%, transparent);
    border-color: color-mix(in srgb, var(--window-fg-color) 16%, transparent);
}

.live-status-pill.failed {
    background-color: color-mix(in srgb, var(--semantic-red) 18%, transparent);
    color: var(--semantic-red);
    border-color: color-mix(in srgb, var(--semantic-red) 40%, transparent);
}

.live-status-pill.warn {
    background-color: color-mix(in srgb, var(--semantic-yellow) 16%, transparent);
    color: var(--semantic-yellow);
    border-color: color-mix(in srgb, var(--semantic-yellow) 38%, transparent);
}

.filter-pill {
    border-radius: 16px;
    padding: 4px 12px;
    min-height: 28px;
    font-size: 12px;
    font-weight: 700;
    background-color: color-mix(in srgb, var(--window-fg-color) 5%, transparent);
    color: color-mix(in srgb, var(--window-fg-color) 75%, transparent);
    border: 1px solid color-mix(in srgb, var(--window-fg-color) 10%, transparent);
    transition: all 0.2s ease;
}

.filter-pill:hover {
    background-color: color-mix(in srgb, var(--accent-bg-color) 12%, transparent);
    border-color: color-mix(in srgb, var(--accent-bg-color) 30%, transparent);
}

.filter-pill:checked {
    background-color: color-mix(in srgb, var(--accent-bg-color) 20%, transparent);
    border-color: var(--accent-bg-color);
    color: var(--accent-color);
}

.filter-pill.suggested-action {
    background-color: var(--accent-bg-color);
    border-color: var(--accent-bg-color);
    color: var(--accent-fg-color);
}

.filter-pill.suggested-action:hover {
    background-color: color-mix(in srgb, var(--accent-bg-color) 88%, var(--window-fg-color));
    border-color: var(--accent-bg-color);
    color: var(--accent-fg-color);
}

.filter-pill.destructive {
    background-color: color-mix(in srgb, var(--semantic-red) 8%, transparent);
    border-color: color-mix(in srgb, var(--semantic-red) 24%, transparent);
    color: var(--semantic-red);
}

.filter-pill.destructive:hover {
    background-color: color-mix(in srgb, var(--semantic-red) 16%, transparent);
    border-color: color-mix(in srgb, var(--semantic-red) 42%, transparent);
    color: var(--semantic-red);
}

.filter-pill.destructive:checked {
    background-color: color-mix(in srgb, var(--semantic-red) 22%, transparent);
    border-color: var(--semantic-red);
    color: var(--semantic-red);
}

.net-action-btn {
    padding: 4px 14px;
    font-size: 12px;
    font-weight: 700;
    background-color: color-mix(in srgb, var(--window-fg-color) 7%, transparent);
    border: 1px solid color-mix(in srgb, var(--window-fg-color) 10%, transparent);
    transition: all 0.2s ease;
}

.net-action-btn:hover {
    background-color: color-mix(in srgb, var(--accent-bg-color) 16%, transparent);
    border-color: color-mix(in srgb, var(--accent-bg-color) 35%, transparent);
    color: var(--accent-color);
}

.info-chip {
    background-color: color-mix(in srgb, var(--window-fg-color) 5%, transparent);
    color: color-mix(in srgb, var(--window-fg-color) 75%, transparent);
    border: 1px solid color-mix(in srgb, var(--window-fg-color) 8%, transparent);
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
}

.log-view {
    font-family: monospace;
    font-size: 12px;
    background-color: color-mix(in srgb, var(--window-fg-color) 2%, transparent);
    color: var(--window-fg-color);
}

.log-view text {
    background-color: transparent;
    color: var(--window-fg-color);
}

.section-title-box {
    margin-top: 24px;
    margin-bottom: 12px;
    padding: 0 4px;
}

.section-title-box:first-child,
.section-title-box.first-section {
    margin-top: 0;
}

.section-title-label {
    font-size: 15px;
    font-weight: bold;
    color: var(--window-fg-color);
}

.category-icon {
    color: var(--accent-color);
    margin-right: 8px;
    -gtk-icon-size: 18px;
}

.preview-frame-card {
    background-color: color-mix(in srgb, var(--window-fg-color) 3%, transparent);
    background-image: linear-gradient(
        145deg,
        color-mix(in srgb, var(--window-fg-color) 2%, transparent),
        transparent
    );
    border: 1px solid color-mix(in srgb, var(--window-fg-color) 8%, transparent);
    border-radius: 20px;
    padding: 16px;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.03);
}

.monitor-card {
    background-color: color-mix(in srgb, var(--window-fg-color) 3%, transparent);
    background-image: linear-gradient(
        145deg,
        color-mix(in srgb, var(--window-fg-color) 2%, transparent),
        transparent
    );
    border: 1px solid color-mix(in srgb, var(--window-fg-color) 8%, transparent);
    border-radius: 20px;
    padding: 16px;
    transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.03);
}

.monitor-card:hover {
    background-color: color-mix(in srgb, var(--window-fg-color) 6%, transparent);
    border-color: color-mix(in srgb, var(--accent-bg-color) 35%, transparent);
    transform: translateY(-4px);
    box-shadow: 0 8px 16px rgba(0, 0, 0, 0.08);
}

.monitor-name-label {
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.5px;
    text-transform: uppercase;
    color: color-mix(in srgb, var(--window-fg-color) 62%, transparent);
}

.monitor-tag-badge {
    font-size: 9.5px;
    font-weight: bold;
    border-radius: 8px;
    padding: 2px 6px;
}

.monitor-tag-badge.system,
.monitor-tag-badge.cpu {
    color: var(--cpu-badge-fg);
    background-color: var(--cpu-badge-bg);
    border: 1px solid color-mix(in srgb, var(--cpu-badge-fg) 40%, transparent);
}

.monitor-tag-badge.perf,
.monitor-tag-badge.gpu {
    color: var(--gpu-badge-fg);
    background-color: var(--gpu-badge-bg);
    border: 1px solid color-mix(in srgb, var(--gpu-badge-fg) 40%, transparent);
}

.monitor-tag-badge.live {
    color: var(--live-badge-fg);
    background-color: var(--live-badge-bg);
    border: 1px solid color-mix(in srgb, var(--live-badge-fg) 40%, transparent);
}

.monitor-value-label {
    font-size: 24px;
    font-weight: 900;
    color: var(--accent-color);
    font-variant-numeric: tabular-nums;
}

.monitor-unit-label {
    font-size: 12px;
    font-weight: bold;
    color: color-mix(in srgb, var(--window-fg-color) 58%, transparent);
    margin-bottom: 3px;
}

.monitor-icon {
    color: color-mix(in srgb, var(--window-fg-color) 58%, transparent);
    margin-right: 6px;
    -gtk-icon-size: 16px;
}

.preset-card-btn {
    border-radius: 16px;
    padding: 14px 16px;
    background-color: color-mix(in srgb, var(--window-fg-color) 3%, transparent);
    border: 1px solid color-mix(in srgb, var(--window-fg-color) 8%, transparent);
    transition: all 0.2s ease;
}

.preset-card-btn:hover {
    background-color: color-mix(in srgb, var(--accent-bg-color) 10%, transparent);
    border-color: color-mix(in srgb, var(--accent-bg-color) 45%, transparent);
}

.preset-card-btn.active-profile {
    border-width: 2px;
    border-color: var(--accent-bg-color);
    box-shadow: 0 0 20px color-mix(in srgb, var(--accent-bg-color) 28%, transparent);
}

.preset-card-btn:disabled {
    opacity: 0.52;
}

.sidebar-pane {
    background-color: var(--arch-sidebar-bg);
    border-right: 1px solid color-mix(in srgb, var(--window-fg-color) 5%, transparent);
}

.sidebar-search-wrap {
    padding: 4px 10px 8px 10px;
}

.sidebar-search-wrap entry {
    min-height: 32px;
    border-radius: 10px;
    font-size: 13px;
}

.sidebar-nav-list {
    padding: 2px 8px 8px 8px;
}

.sidebar-section-sep {
    background-color: color-mix(in srgb, var(--window-fg-color) 7%, transparent);
    margin: 6px 6px;
}

.sidebar-nav-btn,
.sidebar-cat-btn {
    border-radius: 10px;
    padding: 8px 10px;
    font-size: 13.5px;
    font-weight: 700;
    transition: all 0.2s ease;
}

.sidebar-nav-btn:hover,
.sidebar-cat-btn:hover {
    background-color: color-mix(in srgb, var(--accent-bg-color) 9%, transparent);
    color: var(--accent-color);
}

.sidebar-nav-btn:hover .sidebar-row-icon,
.sidebar-cat-btn:hover .sidebar-cat-icon {
    color: var(--accent-color);
    opacity: 1.0;
}

.sidebar-nav-btn.active {
    background-color: color-mix(in srgb, var(--accent-bg-color) 14%, transparent);
    color: var(--accent-color);
}

.sidebar-nav-btn.active .sidebar-row-icon {
    color: var(--accent-color);
    opacity: 1.0;
}

.sidebar-row-icon {
    -gtk-icon-size: 18px;
    opacity: 0.78;
}

.sidebar-cat-btn {
    margin-top: 2px;
    color: color-mix(in srgb, var(--window-fg-color) 88%, transparent);
}

.sidebar-cat-btn.has-active {
    color: var(--accent-color);
}

.sidebar-cat-icon {
    -gtk-icon-size: 18px;
    color: var(--accent-color);
    opacity: 0.85;
}

.sidebar-cat-label {
    font-size: 13.5px;
    font-weight: 800;
}

.sidebar-cat-dot {
    min-width: 6px;
    min-height: 6px;
    border-radius: 50%;
    background-color: var(--accent-bg-color);
}

.sidebar-chevron {
    -gtk-icon-size: 14px;
    opacity: 0.55;
}

.sidebar-children-box {
    margin-left: 14px;
    padding-left: 8px;
    margin-top: 2px;
    margin-bottom: 4px;
    border-left: 1px solid color-mix(in srgb, var(--window-fg-color) 9%, transparent);
}

.sidebar-child-btn {
    padding: 6px 10px;
    font-size: 13px;
    font-weight: 600;
}

.sidebar-footer-sep {
    background-color: color-mix(in srgb, var(--window-fg-color) 7%, transparent);
    margin: 4px 12px;
}

.sidebar-pinned-btn {
    border-radius: 10px;
    margin: 4px 8px 10px 8px;
    padding: 8px 10px;
    font-size: 13.5px;
    font-weight: 700;
    transition: all 0.2s ease;
}

.sidebar-pinned-btn:hover {
    background-color: color-mix(in srgb, var(--accent-bg-color) 9%, transparent);
    color: var(--accent-color);
}

.sidebar-pinned-btn:hover .sidebar-row-icon {
    color: var(--accent-color);
    opacity: 1.0;
}

.sidebar-pinned-btn.active {
    background-color: color-mix(in srgb, var(--accent-bg-color) 14%, transparent);
    color: var(--accent-color);
}

.sidebar-pinned-btn.active .sidebar-row-icon {
    color: var(--accent-color);
    opacity: 1.0;
}

.sidebar-pinned-btn.search-match {
    background-color: color-mix(in srgb, var(--accent-bg-color) 16%, transparent);
    border: 1px solid color-mix(in srgb, var(--accent-bg-color) 42%, transparent);
    color: var(--accent-color);
}

.sidebar-pinned-btn.search-match .sidebar-row-icon {
    color: var(--accent-color);
    opacity: 1.0;
}

.preset-btn {
    border-radius: 28px;
    padding: 10px 26px;
    font-weight: 900;
    font-size: 15px;
    transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
    min-height: 44px;
    border: 1px solid transparent;
}

.preset-btn:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.16);
}

.btn-power-saving {
    background-color: color-mix(in srgb, var(--semantic-green) 18%, transparent);
    color: var(--semantic-green);
    border-color: color-mix(in srgb, var(--semantic-green) 40%, transparent);
}

.preset-btn.btn-power-saving:hover {
    background-color: color-mix(in srgb, var(--semantic-green) 30%, transparent);
    border-color: var(--semantic-green);
}

.btn-balance {
    background-color: color-mix(in srgb, var(--semantic-yellow) 18%, transparent);
    color: var(--semantic-yellow);
    border-color: color-mix(in srgb, var(--semantic-yellow) 40%, transparent);
}

.preset-btn.btn-balance:hover {
    background-color: color-mix(in srgb, var(--semantic-yellow) 30%, transparent);
    border-color: var(--semantic-yellow);
}

.btn-max-performance {
    background-color: color-mix(in srgb, var(--semantic-red) 18%, transparent);
    color: var(--semantic-red);
    border-color: color-mix(in srgb, var(--semantic-red) 40%, transparent);
}

.preset-btn.btn-max-performance:hover {
    background-color: color-mix(in srgb, var(--semantic-red) 30%, transparent);
    border-color: var(--semantic-red);
}

.apply-btn {
    background-color: var(--accent-bg-color);
    color: var(--accent-fg-color);
    border-radius: 28px;
    padding: 10px 30px;
    font-weight: 900;
    font-size: 15px;
    min-height: 44px;
    transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    box-shadow: 0 6px 16px color-mix(in srgb, var(--accent-bg-color) 35%, transparent);
}

.apply-btn:hover {
    background-color: color-mix(in srgb, var(--accent-bg-color) 85%, white);
    transform: translateY(-2px);
    box-shadow: 0 10px 24px color-mix(in srgb, var(--accent-bg-color) 48%, transparent);
}
"""

_HEX_RE = re.compile(r"^#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def _sanitize_hex(color: str | None, fallback: str) -> str:
    s = str(color or "").strip()
    if _HEX_RE.match(s):
        return s if s.startswith("#") else f"#{s}"
    return fallback


def _sanitize_font_family(font_family: str | None) -> str:
    return re.sub(r'["\'{};\\\r\n]', "", str(font_family or "")).strip()


def _contrast_fg(hex_color: str) -> str:
    s = _sanitize_hex(hex_color, "#3584e4").lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    channels = []
    for i in (0, 2, 4):
        c = int(s[i : i + 2], 16) / 255.0
        channels.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    lum = 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
    return "#111111" if lum > 0.32 else "#ffffff"


def _hex_to_rgba(hex_str: str, alpha: float) -> str:
    s = (hex_str or "#1a1b26").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return f"rgba(26, 27, 38, {alpha:.2f})"
    try:
        r = int(s[0:2], 16)
        g = int(s[2:4], 16)
        b = int(s[4:6], 16)
        return f"rgba({r}, {g}, {b}, {alpha:.2f})"
    except ValueError:
        return f"rgba(26, 27, 38, {alpha:.2f})"


def build_theme_css(theme_key: str) -> str:
    palette = THEME_PALETTES.get(theme_key, THEME_PALETTES["default"])
    accent = palette["accent"]

    root_vars = [
        f"--cpu-badge-fg: {palette['cpu_fg']};",
        f"--cpu-badge-bg: {palette['cpu_bg']};",
        f"--gpu-badge-fg: {palette['gpu_fg']};",
        f"--gpu-badge-bg: {palette['gpu_bg']};",
        f"--thermal-badge-fg: {palette['thermal_fg']};",
        f"--thermal-badge-bg: {palette['thermal_bg']};",
        f"--voltage-badge-fg: {palette['voltage_fg']};",
        f"--voltage-badge-bg: {palette['voltage_bg']};",
        f"--live-badge-fg: {palette['live_fg']};",
        f"--live-badge-bg: {palette['live_bg']};",
        f"--memory-badge-fg: {palette['memory_fg']};",
        f"--memory-badge-bg: {palette['memory_bg']};",
    ]
    extra_rules = []
    if theme_key != "default" and accent:
        accent_fg = palette.get("accent_fg", "#ffffff")
        accent_text = palette.get("accent_text") or accent
        root_vars.extend([
            f"--accent-bg-color: {accent};",
            f"--accent-fg-color: {accent_fg};",
            f"--accent-color: {accent_text};",
        ])
        extra_rules.extend([
            ".suggested-action { background-color: var(--accent-bg-color); color: var(--accent-fg-color); }",
            "selection { background-color: var(--accent-bg-color); color: var(--accent-fg-color); }",
        ])
    return ":root {\n    " + "\n    ".join(root_vars) + "\n}\n" + "\n".join(extra_rules)


def resolve_drawer_accent(dcfg: dict, theme_key: str) -> tuple[str, str]:
    if dcfg.get("sync_accent", True):
        pal = THEME_PALETTES.get(theme_key, THEME_PALETTES["default"])
        accent = pal.get("accent") or "#3584e4"
        accent_fg = pal.get("accent_fg") or _contrast_fg(accent)
        return accent, accent_fg
    accent = _sanitize_hex(dcfg.get("custom_accent"), "#3584e4")
    return accent, _contrast_fg(accent)


def build_drawer_css(dcfg: dict, theme_key: str = "default") -> str:
    """Generate GTK4 CSS for the live Wayland app drawer overlay."""
    layout_mode = str(dcfg.get("layout_mode", "fullscreen")).lower()
    is_floating = layout_mode == "floating"

    opacity = max(0.0, min(1.0, float(dcfg.get("opacity", 0.90))))
    backdrop_opacity = max(0.0, min(1.0, float(dcfg.get("backdrop_opacity", 0.42))))
    card_opacity = max(0.0, min(1.0, float(dcfg.get("card_opacity", 0.06))))
    border_opacity = max(0.0, min(1.0, float(dcfg.get("border_opacity", 0.14))))

    bg_rgba = _hex_to_rgba(dcfg.get("bg_color", "#1a1b26"), opacity)
    popover_bg = _hex_to_rgba(dcfg.get("bg_color", "#1a1b26"), max(0.95, opacity))
    is_light_bg = _contrast_fg(dcfg.get("bg_color", "#1a1b26")) == "#111111"
    destructive_fg = "#c01c28" if is_light_bg else "#ff6961"
    destructive_bg = "rgba(192, 28, 40, 0.16)" if is_light_bg else "rgba(255, 59, 48, 0.24)"
    destructive_border = "rgba(192, 28, 40, 0.55)" if is_light_bg else "rgba(255, 59, 48, 0.65)"
    fg_color = _sanitize_hex(dcfg.get("fg_color"), "#eceff4")
    fg_muted = _hex_to_rgba(fg_color, 0.72)
    fg_soft = _hex_to_rgba(fg_color, 0.84)
    fg_subtle = _hex_to_rgba(fg_color, 0.58)
    fg_faint = _hex_to_rgba(fg_color, 0.42)
    scroll_thumb = _hex_to_rgba(fg_color, 0.24)
    card_rgba = _hex_to_rgba(dcfg.get("card_bg_color", "#ffffff"), card_opacity)
    card_hover_rgba = _hex_to_rgba(dcfg.get("card_bg_color", "#ffffff"), min(1.0, card_opacity + 0.08))
    border_rgba = _hex_to_rgba(dcfg.get("border_color", "#ffffff"), border_opacity)

    accent, accent_fg = resolve_drawer_accent(dcfg, theme_key)
    accent_soft = _hex_to_rgba(accent, 0.22)
    accent_hover = _hex_to_rgba(accent, 0.32)
    accent_border = _hex_to_rgba(accent, 0.55)

    radius = max(0, int(dcfg.get("border_radius", 24 if is_floating else 0)))
    tile_radius = max(0, int(dcfg.get("tile_radius", 16)))
    border_w = max(0, int(dcfg.get("border_width", 1)))
    font_size = max(10, int(dcfg.get("font_size", 13)))
    font_family = _sanitize_font_family(dcfg.get("font_family", ""))
    font_rule = f'font-family: "{font_family}", sans-serif;' if font_family else ""

    raw_panel_border = str(dcfg.get("panel_border_color") or "").strip()
    panel_border_col = _sanitize_hex(raw_panel_border, border_rgba) if raw_panel_border else border_rgba

    shadow_css = "box-shadow: 0 22px 56px rgba(0, 0, 0, 0.48);" if (is_floating and dcfg.get("shadow", True)) else "box-shadow: none;"
    backdrop_bg = f"rgba(0, 0, 0, {backdrop_opacity:.2f})" if is_floating else "transparent"
    panel_pad = "24px 26px 20px 26px" if is_floating else "44px 48px 28px 48px"
    panel_border = f"{border_w}px solid {panel_border_col}" if border_w > 0 else "none"
    panel_radius = f"{radius}px" if is_floating else "0px"

    return f"""
:root {{
    --accent-bg-color: {accent};
    --accent-fg-color: {accent_fg};
    --accent-color: oklab(from var(--accent-bg-color) var(--standalone-color-oklab));
}}

window.launcher-gtk-surface {{
    background-color: transparent;
    color: {fg_color};
    {font_rule}
    font-size: {font_size}px;
}}

window.launcher-gtk-surface .drawer-backdrop {{
    background-color: {backdrop_bg};
}}

window.launcher-gtk-surface .drawer-panel {{
    background-color: {bg_rgba};
    color: {fg_color};
    border-radius: {panel_radius};
    border: {panel_border};
    padding: {panel_pad};
    {shadow_css}
}}

window.launcher-gtk-surface .drawer-search-entry {{
    background-color: {card_rgba};
    color: {fg_color};
    border: 1px solid {border_rgba};
    border-radius: 14px;
    padding: 10px 16px;
    min-height: 44px;
    font-size: {font_size + 2}px;
    font-weight: 600;
    transition: all 0.16s ease;
}}

window.launcher-gtk-surface .drawer-search-entry:focus-within {{
    border-color: {accent};
    box-shadow: 0 0 0 2px {accent_soft};
}}

window.launcher-gtk-surface .drawer-search-entry > text > placeholder {{
    color: {fg_subtle};
}}

window.launcher-gtk-surface .drawer-search-entry > image {{
    color: {fg_muted};
}}

window.launcher-gtk-surface .drawer-quick-action-btn {{
    background-color: {accent_soft};
    color: {fg_color};
    border: 1px solid {accent_border};
    border-radius: 14px;
    padding: 10px 14px;
    transition: all 0.15s ease;
}}

window.launcher-gtk-surface .drawer-quick-action-btn:hover {{
    background-color: {accent_hover};
    border-color: {accent};
}}

window.launcher-gtk-surface .drawer-qa-title {{
    color: {fg_color};
    font-size: {font_size + 2}px;
    font-weight: 800;
}}

window.launcher-gtk-surface .drawer-qa-sub {{
    color: {fg_muted};
    font-size: {max(10, font_size - 2)}px;
    font-weight: 600;
}}

window.launcher-gtk-surface .drawer-count-chip {{
    background-color: {card_rgba};
    color: {fg_muted};
    border: 1px solid {border_rgba};
    border-radius: 12px;
    padding: 6px 12px;
    font-size: {max(10, font_size - 1)}px;
    font-weight: 700;
}}

window.launcher-gtk-surface .drawer-cat-scroll,
window.launcher-gtk-surface .drawer-scroll {{
    background-color: transparent;
}}

window.launcher-gtk-surface .drawer-scroll scrollbar slider,
window.launcher-gtk-surface .drawer-cat-scroll scrollbar slider {{
    background-color: {scroll_thumb};
    border-radius: 999px;
    min-width: 6px;
    min-height: 6px;
}}

window.launcher-gtk-surface .drawer-cat-btn {{
    background-color: {card_rgba};
    color: {fg_soft};
    border: 1px solid {border_rgba};
    border-radius: 12px;
    padding: 6px 13px;
    font-size: {max(11, font_size - 1)}px;
    font-weight: 700;
    transition: all 0.15s ease;
}}

window.launcher-gtk-surface .drawer-cat-btn:hover {{
    background-color: {card_hover_rgba};
    border-color: {accent_border};
}}

window.launcher-gtk-surface .drawer-cat-btn:checked {{
    background-color: {accent};
    color: {accent_fg};
    border-color: {accent};
}}

window.launcher-gtk-surface .drawer-section-heading {{
    font-size: {max(11, font_size - 1)}px;
    font-weight: 800;
    letter-spacing: 0.6px;
    text-transform: uppercase;
    color: {fg_subtle};
    margin-left: 4px;
}}

window.launcher-gtk-surface .drawer-section-sep {{
    background-color: {border_rgba};
    margin-top: 4px;
}}

window.launcher-gtk-surface .drawer-app-grid {{
    background-color: transparent;
}}

window.launcher-gtk-surface .drawer-app-child {{
    background-color: transparent;
    border-radius: {tile_radius}px;
    padding: 0;
    outline: none;
}}

window.launcher-gtk-surface .drawer-app-tile {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: {tile_radius}px;
    padding: 12px 10px;
    transition: all 0.15s ease;
}}

window.launcher-gtk-surface .drawer-app-tile.list-tile {{
    padding: 9px 14px;
}}

window.launcher-gtk-surface .drawer-app-child:hover .drawer-app-tile {{
    background-color: {card_hover_rgba};
    border-color: {border_rgba};
}}

window.launcher-gtk-surface .drawer-app-child.primary-match .drawer-app-tile,
window.launcher-gtk-surface .drawer-app-child:selected .drawer-app-tile,
window.launcher-gtk-surface .drawer-app-child:focus .drawer-app-tile {{
    background-color: {accent_soft};
    border-color: {accent};
}}

window.launcher-gtk-surface .drawer-app-label {{
    color: {fg_color};
    font-size: {font_size}px;
    font-weight: 700;
}}

window.launcher-gtk-surface .drawer-app-desc {{
    color: {fg_muted};
    font-size: {max(10, font_size - 2)}px;
    font-weight: 500;
}}

window.launcher-gtk-surface .drawer-empty-icon {{
    color: {fg_faint};
}}

window.launcher-gtk-surface .drawer-empty-label {{
    color: {fg_muted};
    font-size: {font_size + 2}px;
    font-weight: 700;
}}

window.launcher-gtk-surface .drawer-footer {{
    border-top: 1px solid {border_rgba};
    padding-top: 12px;
    margin-top: 4px;
}}

window.launcher-gtk-surface .drawer-footer-btn {{
    background-color: {card_rgba};
    color: {fg_color};
    border: 1px solid {border_rgba};
    border-radius: 10px;
    padding: 6px 12px;
    font-size: {max(11, font_size - 1)}px;
    font-weight: 700;
    transition: all 0.15s ease;
}}

window.launcher-gtk-surface .drawer-footer-btn:hover {{
    background-color: {card_hover_rgba};
    border-color: {accent_border};
}}

window.launcher-gtk-surface .drawer-footer-btn.destructive:hover,
window.launcher-gtk-surface .drawer-footer-btn.confirm-armed {{
    background-color: {destructive_bg};
    border-color: {destructive_border};
    color: {destructive_fg};
}}

window.launcher-gtk-surface popover.drawer-context-popover > contents {{
    background-color: {popover_bg};
    color: {fg_color};
    border: 1px solid {border_rgba};
    border-radius: 14px;
    padding: 8px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.32);
}}

window.launcher-gtk-surface popover.drawer-context-popover > arrow {{
    background-color: {popover_bg};
    border: 1px solid {border_rgba};
}}

window.launcher-gtk-surface .drawer-ctx-btn {{
    color: {fg_color};
    border-radius: 8px;
    padding: 6px 12px;
    font-weight: 700;
}}

window.launcher-gtk-surface .drawer-ctx-btn:hover {{
    background-color: {accent_soft};
}}
"""
