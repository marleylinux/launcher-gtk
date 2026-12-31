"""Shared constants, defaults, presets, and theme palettes for launcher-gtk."""
import os
import threading

APP_ID = "com.marley.launcher-gtk"
DAEMON_APP_ID = "com.marley.launcher-gtk.daemon"
APP_NAME = "launcher-gtk"
APP_VER = "1.0.0"
REPO_URL = "https://github.com/marleylinux/launcher-gtk"
ISSUE_URL = f"{REPO_URL}/issues"

_XDG_CONFIG_HOME = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
_XDG_CACHE_HOME = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
CONFIG_DIR = os.path.join(_XDG_CONFIG_HOME, "launcher-gtk")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")
CUSTOM_CSS_PATH = os.path.join(CONFIG_DIR, "custom.css")
CACHE_DIR = os.path.join(_XDG_CACHE_HOME, "launcher-gtk")
USAGE_PATH = os.path.join(CACHE_DIR, "usage.json")
AUTOSTART_DIR = os.path.join(_XDG_CONFIG_HOME, "autostart")
AUTOSTART_PATH = os.path.join(AUTOSTART_DIR, "launcher-gtk.desktop")

THEME_PALETTES = {
    "default": {
        "accent": None,
        "accent_text": None,
        "cpu_fg": "#4cc9f0",
        "cpu_bg": "rgba(76, 201, 240, 0.14)",
        "gpu_fg": "#c77dff",
        "gpu_bg": "rgba(199, 125, 255, 0.14)",
        "thermal_fg": "#ff9f0a",
        "thermal_bg": "rgba(255, 159, 10, 0.14)",
        "voltage_fg": "#ffd60a",
        "voltage_bg": "rgba(255, 214, 10, 0.14)",
        "live_fg": "#30d158",
        "live_bg": "rgba(48, 209, 88, 0.14)",
        "memory_fg": "#5ac8fa",
        "memory_bg": "rgba(90, 200, 250, 0.14)",
    },
    "ryzen": {
        "accent": "#ed1c24",
        "accent_text": "#ed1c24",
        "cpu_fg": "#4cc9f0",
        "cpu_bg": "rgba(76, 201, 240, 0.14)",
        "gpu_fg": "#ed1c24",
        "gpu_bg": "rgba(237, 28, 36, 0.14)",
        "thermal_fg": "#ff9f0a",
        "thermal_bg": "rgba(255, 159, 10, 0.14)",
        "voltage_fg": "#ffd60a",
        "voltage_bg": "rgba(255, 214, 10, 0.14)",
        "live_fg": "#30d158",
        "live_bg": "rgba(48, 209, 88, 0.14)",
        "memory_fg": "#a78bfa",
        "memory_bg": "rgba(167, 139, 250, 0.14)",
    },
    "geforce": {
        "accent": "#76b900",
        "accent_text": "#76b900",
        "accent_fg": "#0b1400",
        "cpu_fg": "#4cc9f0",
        "cpu_bg": "rgba(76, 201, 240, 0.14)",
        "gpu_fg": "#76b900",
        "gpu_bg": "rgba(118, 185, 0, 0.14)",
        "thermal_fg": "#ff9f0a",
        "thermal_bg": "rgba(255, 159, 10, 0.14)",
        "voltage_fg": "#ffd60a",
        "voltage_bg": "rgba(255, 214, 10, 0.14)",
        "live_fg": "#30d158",
        "live_bg": "rgba(48, 209, 88, 0.14)",
        "memory_fg": "#5ac8fa",
        "memory_bg": "rgba(90, 200, 250, 0.14)",
    },
    "intel": {
        "accent": "#0071c5",
        "accent_text": "#1e90ff",
        "cpu_fg": "#00c7fd",
        "cpu_bg": "rgba(0, 199, 253, 0.14)",
        "gpu_fg": "#5ac8fa",
        "gpu_bg": "rgba(90, 200, 250, 0.14)",
        "thermal_fg": "#ff9f0a",
        "thermal_bg": "rgba(255, 159, 10, 0.14)",
        "voltage_fg": "#ffd60a",
        "voltage_bg": "rgba(255, 214, 10, 0.14)",
        "live_fg": "#30d158",
        "live_bg": "rgba(48, 209, 88, 0.14)",
        "memory_fg": "#a78bfa",
        "memory_bg": "rgba(167, 139, 250, 0.14)",
    },
    "arch": {
        "accent": "#1793d1",
        "accent_text": "#1793d1",
        "cpu_fg": "#4cc9f0",
        "cpu_bg": "rgba(76, 201, 240, 0.14)",
        "gpu_fg": "#38bdf8",
        "gpu_bg": "rgba(56, 189, 248, 0.14)",
        "thermal_fg": "#ff9f0a",
        "thermal_bg": "rgba(255, 159, 10, 0.14)",
        "voltage_fg": "#ffd60a",
        "voltage_bg": "rgba(255, 214, 10, 0.14)",
        "live_fg": "#30d158",
        "live_bg": "rgba(48, 209, 88, 0.14)",
        "memory_fg": "#c084fc",
        "memory_bg": "rgba(192, 132, 252, 0.14)",
    },
    "saints": {
        "accent": "#7c3aed",
        "accent_text": "#7c3aed",
        "cpu_fg": "#4cc9f0",
        "cpu_bg": "rgba(76, 201, 240, 0.14)",
        "gpu_fg": "#a855f7",
        "gpu_bg": "rgba(168, 85, 247, 0.14)",
        "thermal_fg": "#ff9f0a",
        "thermal_bg": "rgba(255, 159, 10, 0.14)",
        "voltage_fg": "#ffd60a",
        "voltage_bg": "rgba(255, 214, 10, 0.14)",
        "live_fg": "#30d158",
        "live_bg": "rgba(48, 209, 88, 0.14)",
        "memory_fg": "#5ac8fa",
        "memory_bg": "rgba(90, 200, 250, 0.14)",
    },
    "noctua": {
        "accent": "#653025",
        "accent_text": "#c68b59",
        "accent_fg": "#f5ebe0",
        "cpu_fg": "#e7ceb5",
        "cpu_bg": "rgba(231, 206, 181, 0.14)",
        "gpu_fg": "#d4a373",
        "gpu_bg": "rgba(212, 163, 115, 0.14)",
        "thermal_fg": "#ff9f0a",
        "thermal_bg": "rgba(255, 159, 10, 0.14)",
        "voltage_fg": "#ffd60a",
        "voltage_bg": "rgba(255, 214, 10, 0.14)",
        "live_fg": "#30d158",
        "live_bg": "rgba(48, 209, 88, 0.14)",
        "memory_fg": "#e7ceb5",
        "memory_bg": "rgba(231, 206, 181, 0.14)",
    },
}

LAYOUT_PRESETS = {
    "fullscreen": {
        "label": "Fullscreen Grid",
        "description": "Full screen translucent app drawer with spacious icons and category tabs",
        "icon": "view-fullscreen-symbolic",
        "values": {
            "layout_mode": "fullscreen",
            "view_mode": "grid",
            "panel_anchor": "center",
            "columns": 6,
            "icon_size": 64,
            "tile_width": 132,
            "tile_spacing": 14,
            "content_max_width": 1060,
            "border_radius": 0,
            "border_width": 0,
            "tile_radius": 16,
            "opacity": 0.90,
            "backdrop_opacity": 0.0,
            "show_categories": True,
            "show_pinned": True,
            "show_labels": True,
            "show_descriptions": False,
            "show_power_bar": True,
        },
    },
    "floating": {
        "label": "Floating Panel",
        "description": "Centered rounded drawer card floating over a dimmed desktop backdrop",
        "icon": "window-maximize-symbolic",
        "values": {
            "layout_mode": "floating",
            "view_mode": "grid",
            "panel_anchor": "center",
            "panel_width": 860,
            "panel_height": 620,
            "columns": 5,
            "icon_size": 52,
            "tile_width": 124,
            "tile_spacing": 10,
            "border_radius": 24,
            "border_width": 1,
            "tile_radius": 14,
            "opacity": 0.94,
            "backdrop_opacity": 0.42,
            "show_categories": True,
            "show_pinned": True,
            "show_labels": True,
            "show_descriptions": False,
            "show_power_bar": True,
        },
    },
    "compact": {
        "label": "Compact Spotlight",
        "description": "Focused smaller floating launcher built for fast keyboard search",
        "icon": "edit-find-symbolic",
        "values": {
            "layout_mode": "floating",
            "view_mode": "grid",
            "panel_anchor": "center",
            "panel_width": 640,
            "panel_height": 480,
            "columns": 4,
            "icon_size": 44,
            "tile_width": 116,
            "tile_spacing": 8,
            "border_radius": 20,
            "border_width": 1,
            "tile_radius": 12,
            "opacity": 0.95,
            "backdrop_opacity": 0.35,
            "show_categories": False,
            "show_pinned": True,
            "show_labels": True,
            "show_descriptions": False,
            "show_power_bar": False,
        },
    },
    "spotlight_list": {
        "label": "Spotlight List",
        "description": "Keyboard first compact vertical list with inline descriptions",
        "icon": "view-list-symbolic",
        "values": {
            "layout_mode": "floating",
            "view_mode": "list",
            "panel_anchor": "center",
            "panel_width": 620,
            "panel_height": 500,
            "icon_size": 32,
            "tile_spacing": 6,
            "border_radius": 20,
            "border_width": 1,
            "tile_radius": 12,
            "opacity": 0.95,
            "backdrop_opacity": 0.38,
            "show_categories": False,
            "show_pinned": True,
            "show_labels": True,
            "show_descriptions": True,
            "show_power_bar": False,
        },
    },
}

DRAWER_COLOR_SCHEMES = {
    "midnight_rice": {
        "label": "3AM Rice",
        "description": "Deep indigo slate with crisp snow text and electric blue accent",
        "values": {
            "bg_color": "#1a1b26",
            "fg_color": "#eceff4",
            "card_bg_color": "#ffffff",
            "border_color": "#ffffff",
            "opacity": 0.92,
            "card_opacity": 0.06,
            "border_opacity": 0.14,
            "sync_accent": False,
            "custom_accent": "#7aa2f7",
        },
    },
    "dotfile_lavender": {
        "label": "Dotfile Lavender",
        "description": "Warm dark base with pastel lavender highlight",
        "values": {
            "bg_color": "#1e1e2e",
            "fg_color": "#cdd6f4",
            "card_bg_color": "#cdd6f4",
            "border_color": "#cba6f7",
            "opacity": 0.93,
            "card_opacity": 0.07,
            "border_opacity": 0.18,
            "sync_accent": False,
            "custom_accent": "#cba6f7",
        },
    },
    "frosty_kernel": {
        "label": "Frosty Kernel",
        "description": "Cool arctic slate surfaces with frost cyan accent",
        "values": {
            "bg_color": "#2e3440",
            "fg_color": "#eceff4",
            "card_bg_color": "#d8dee9",
            "border_color": "#88c0d0",
            "opacity": 0.93,
            "card_opacity": 0.08,
            "border_opacity": 0.16,
            "sync_accent": False,
            "custom_accent": "#88c0d0",
        },
    },
    "retro_crt": {
        "label": "Retro CRT",
        "description": "Retro warm charcoal with cream text and bright orange accent",
        "values": {
            "bg_color": "#282828",
            "fg_color": "#ebdbb2",
            "card_bg_color": "#ebdbb2",
            "border_color": "#d5c4a1",
            "opacity": 0.94,
            "card_opacity": 0.07,
            "border_opacity": 0.16,
            "sync_accent": False,
            "custom_accent": "#fe8019",
        },
    },
    "flashbang_light": {
        "label": "Flashbang Light",
        "description": "Clean bright drawer with dark ink text for light wallpapers",
        "values": {
            "bg_color": "#f6f5f4",
            "fg_color": "#241f31",
            "card_bg_color": "#000000",
            "border_color": "#000000",
            "opacity": 0.94,
            "card_opacity": 0.05,
            "border_opacity": 0.12,
            "sync_accent": False,
            "custom_accent": "#3584e4",
        },
    },
    "frosted_glass": {
        "label": "Frosted Glass",
        "description": "Airy translucent dark glass that blends with any wallpaper",
        "values": {
            "bg_color": "#11131a",
            "fg_color": "#ffffff",
            "card_bg_color": "#ffffff",
            "border_color": "#ffffff",
            "opacity": 0.72,
            "card_opacity": 0.08,
            "border_opacity": 0.22,
            "sync_accent": True,
            "custom_accent": "#3584e4",
        },
    },
}

CATEGORY_DEFS = [
    ("all", "All", "view-app-grid-symbolic"),
    ("development", "Development", "applications-engineering-symbolic"),
    ("games", "Games", "applications-games-symbolic"),
    ("graphics", "Graphics", "applications-graphics-symbolic"),
    ("internet", "Internet", "web-browser-symbolic"),
    ("multimedia", "Multimedia", "applications-multimedia-symbolic"),
    ("office", "Office", "x-office-document-symbolic"),
    ("system", "System", "applications-system-symbolic"),
    ("utilities", "Utilities", "applications-utilities-symbolic"),
    ("other", "Other", "application-x-executable-symbolic"),
]

CSS_SNIPPETS = [
    (
        "Neon Search Glow",
        ".drawer-search-entry:focus-within {\n"
        "    box-shadow: 0 0 0 2px color-mix(in srgb, var(--accent-bg-color) 55%, transparent),\n"
        "                0 0 18px color-mix(in srgb, var(--accent-bg-color) 28%, transparent);\n"
        "}\n",
    ),
    (
        "Hover Lift on App Tiles",
        ".drawer-app-tile:hover {\n"
        "    transform: translateY(-3px);\n"
        "    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.28);\n"
        "}\n",
    ),
    (
        "Pill Category Tabs",
        ".drawer-cat-btn {\n"
        "    border-radius: 999px;\n"
        "    padding: 6px 16px;\n"
        "}\n",
    ),
]


def make_default_drawer_config() -> dict:
    return {
        "layout_mode": "fullscreen",
        "view_mode": "grid",
        "panel_anchor": "center",
        "edge_margin": 14,
        "monitor": "focused",
        "layer": "overlay",
        "panel_width": 860,
        "panel_height": 620,
        "content_max_width": 1060,
        "columns": 6,
        "icon_size": 64,
        "tile_width": 132,
        "tile_spacing": 14,
        "border_radius": 0,
        "tile_radius": 16,
        "border_width": 1,
        "border_opacity": 0.14,
        "shadow": True,
        "opacity": 0.90,
        "backdrop_opacity": 0.42,
        "card_opacity": 0.06,
        "bg_color": "#1a1b26",
        "fg_color": "#eceff4",
        "card_bg_color": "#ffffff",
        "border_color": "#ffffff",
        "panel_border_color": "",
        "sync_accent": True,
        "custom_accent": "#3584e4",
        "font_family": "",
        "font_size": 13,
        "search_placeholder": "Search applications...",
        "sort_mode": "alpha",
        "show_categories": True,
        "show_pinned": True,
        "show_labels": True,
        "show_descriptions": False,
        "show_power_bar": True,
        "confirm_power_actions": True,
        "show_settings_btn": True,
        "close_on_click_outside": True,
        "close_on_unfocus": False,
        "close_on_launch": True,
        "enable_calculator": True,
        "enable_run_command": True,
        "show_desktop_actions": True,
        "lock_cmd": "",
        "pinned_apps": [],
        "hidden_apps": [],
    }


def make_default_config() -> dict:
    return {
        "version": 1,
        "autostart": False,
        "ui": {
            "theme": "default",
            "sidebar_expanded": ["Drawer", "Appearance"],
        },
        "drawer": make_default_drawer_config(),
        "custom_css": "",
    }


def atomic_write(path: str, content: str) -> None:
    """Write text atomically using a unique temp file and os.replace."""
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = f"{path}.tmp.{os.getpid()}.{threading.get_ident()}"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        raise
