"""Configuration loading, saving, preset helpers, and autostart management."""
import copy
import json
import logging
import os
import shutil
import sys

from constants import (
    AUTOSTART_PATH,
    CONFIG_PATH,
    CUSTOM_CSS_PATH,
    DRAWER_COLOR_SCHEMES,
    LAYOUT_PRESETS,
    THEME_PALETTES,
    atomic_write,
    make_default_config,
    make_default_drawer_config,
)

log = logging.getLogger(__name__)


def _merge_drawer(raw: dict) -> dict:
    base = make_default_drawer_config()
    if not isinstance(raw, dict):
        return base
    for key, default_val in base.items():
        if key in ("pinned_apps", "hidden_apps"):
            val = raw.get(key)
            if isinstance(val, list):
                cleaned: list[str] = []
                for item in val:
                    s = str(item or "").strip()
                    if s and s not in cleaned:
                        cleaned.append(s)
                base[key] = cleaned
        elif (
            key in ("opacity", "backdrop_opacity", "card_opacity", "border_opacity")
            and isinstance(raw.get(key), (int, float))
            and not isinstance(raw.get(key), bool)
        ):
            base[key] = max(0.0, min(1.0, float(raw[key])))
        elif key in raw and type(raw[key]) is type(default_val):
            base[key] = raw[key]

    if base.get("layout_mode") not in ("fullscreen", "floating"):
        base["layout_mode"] = "fullscreen"
    if base.get("view_mode") not in ("grid", "list"):
        base["view_mode"] = "grid"
    if base.get("panel_anchor") not in (
        "center",
        "top-left",
        "top-center",
        "top-right",
        "bottom-left",
        "bottom-center",
        "bottom-right",
    ):
        base["panel_anchor"] = "center"
    base["edge_margin"] = max(0, min(96, int(base.get("edge_margin", 14))))
    if base.get("layer") not in ("top", "overlay"):
        base["layer"] = "overlay"
    if base.get("sort_mode") not in ("alpha", "usage"):
        base["sort_mode"] = "alpha"

    base["opacity"] = max(0.2, min(1.0, float(base.get("opacity", 0.90))))
    base["panel_width"] = max(420, min(1600, int(base.get("panel_width", 860))))
    base["panel_height"] = max(320, min(1100, int(base.get("panel_height", 620))))
    base["content_max_width"] = max(540, min(1600, int(base.get("content_max_width", 1060))))
    base["columns"] = max(2, min(12, int(base.get("columns", 6))))
    base["icon_size"] = max(24, min(128, int(base.get("icon_size", 64))))
    base["tile_width"] = max(84, min(220, int(base.get("tile_width", 132))))
    base["tile_spacing"] = max(4, min(36, int(base.get("tile_spacing", 14))))
    base["border_radius"] = max(0, min(48, int(base.get("border_radius", 0))))
    base["tile_radius"] = max(0, min(36, int(base.get("tile_radius", 16))))
    base["border_width"] = max(0, min(12, int(base.get("border_width", 1))))
    base["font_size"] = max(10, min(22, int(base.get("font_size", 13))))
    return base


def _merge_config_dict(loaded: dict) -> dict:
    cfg = make_default_config()
    if isinstance(loaded.get("ui"), dict):
        ui_raw = loaded["ui"]
        theme = ui_raw.get("theme")
        if isinstance(theme, str) and theme in THEME_PALETTES:
            cfg["ui"]["theme"] = theme
        expanded = ui_raw.get("sidebar_expanded")
        if isinstance(expanded, list):
            cfg["ui"]["sidebar_expanded"] = [s for s in expanded if isinstance(s, str)]
    if isinstance(loaded.get("autostart"), bool):
        cfg["autostart"] = loaded["autostart"]
    if isinstance(loaded.get("custom_css"), str):
        cfg["custom_css"] = loaded["custom_css"]
    if isinstance(loaded.get("drawer"), dict):
        cfg["drawer"] = _merge_drawer(loaded["drawer"])
    return cfg


def load_custom_css_file(css_path: str | None = None) -> str | None:
    path = CUSTOM_CSS_PATH if css_path is None else css_path
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError as e:
        log.warning("Failed to read custom CSS from %s: %s", path, e)
        return None


def load_config(path: str = CONFIG_PATH) -> dict:
    cfg = make_default_config()
    had_external_css = False
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                had_external_css = bool(loaded.get("custom_css_file", False))
                cfg = _merge_config_dict(loaded)
        except Exception as e:
            log.warning("Failed to load config from %s: %s", path, e)
            if os.path.abspath(path) == os.path.abspath(CONFIG_PATH):
                try:
                    shutil.copy2(path, f"{path}.bak")
                except OSError:
                    pass

    if os.path.abspath(path) == os.path.abspath(CONFIG_PATH):
        ext_css = load_custom_css_file()
        if ext_css is not None:
            cfg["custom_css"] = ext_css
        elif had_external_css:
            cfg["custom_css"] = ""
    return cfg


def save_config(cfg: dict, path: str = CONFIG_PATH, write_custom_css: bool = False) -> None:
    is_main = os.path.abspath(path) == os.path.abspath(CONFIG_PATH)
    if is_main:
        css_text = str(cfg.get("custom_css", "") or "")
        if write_custom_css or (css_text and not os.path.exists(CUSTOM_CSS_PATH)):
            atomic_write(CUSTOM_CSS_PATH, css_text)
        to_write = copy.deepcopy(cfg)
        to_write["custom_css"] = ""
        to_write["custom_css_file"] = True
    else:
        to_write = copy.deepcopy(cfg)
    atomic_write(path, json.dumps(to_write, indent=2) + "\n")


def import_config_from_file(path: str) -> dict | None:
    try:
        with open(path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        if not isinstance(loaded, dict) or not isinstance(loaded.get("drawer"), dict):
            return None
        merged = _merge_config_dict(loaded)
        # Never import arbitrary lock commands from untrusted external config files
        merged["drawer"]["lock_cmd"] = ""
        return merged
    except Exception as e:
        log.warning("Failed to import config from %s: %s", path, e)
        return None


def apply_layout_preset(drawer_cfg: dict, preset_key: str) -> bool:
    preset = LAYOUT_PRESETS.get(preset_key)
    if not preset:
        return False
    drawer_cfg.update(copy.deepcopy(preset["values"]))
    return True


def apply_color_scheme(drawer_cfg: dict, scheme_key: str) -> bool:
    scheme = DRAWER_COLOR_SCHEMES.get(scheme_key)
    if not scheme:
        return False
    drawer_cfg.update(copy.deepcopy(scheme["values"]))
    drawer_cfg["panel_border_color"] = ""
    return True


def load_bar_gtk_palette(bar_cfg_path: str | None = None, current_theme: str | None = None) -> dict | None:
    """Read colors, opacity, and font from ~/.config/bar-gtk/config.json if available."""
    if bar_cfg_path is None:
        xdg = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
        bar_cfg_path = os.path.join(xdg, "bar-gtk", "config.json")
    if not os.path.isfile(bar_cfg_path):
        return None
    try:
        with open(bar_cfg_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return None
        bars = data.get("bars")
        if not isinstance(bars, list) or not bars:
            return None
        sel_id = (data.get("ui") or {}).get("selected_bar_id")
        bar = next((b for b in bars if isinstance(b, dict) and b.get("id") == sel_id), None)
        if bar is None:
            bar = next((b for b in bars if isinstance(b, dict)), None)
        if not isinstance(bar, dict):
            return None
        out: dict = {}
        for key in ("bg_color", "fg_color", "border_color", "font_family", "custom_accent"):
            if isinstance(bar.get(key), str):
                out[key] = bar[key]
        if isinstance(bar.get("module_bg_color"), str):
            out["card_bg_color"] = bar["module_bg_color"]
        if isinstance(bar.get("opacity"), (int, float)) and not isinstance(bar.get("opacity"), bool):
            out["opacity"] = max(0.2, min(1.0, float(bar["opacity"])))
        if isinstance(bar.get("border_opacity"), (int, float)) and not isinstance(bar.get("border_opacity"), bool):
            out["border_opacity"] = max(0.0, min(1.0, float(bar["border_opacity"])))
        if isinstance(bar.get("sync_accent"), bool):
            out["sync_accent"] = bar["sync_accent"]
            if bar["sync_accent"]:
                bar_theme = (data.get("ui") or {}).get("theme")
                if (
                    isinstance(bar_theme, str)
                    and bar_theme != "default"
                    and bar_theme != current_theme
                    and bar_theme in THEME_PALETTES
                ):
                    bar_acc = THEME_PALETTES[bar_theme].get("accent")
                    if bar_acc:
                        out["custom_accent"] = bar_acc
                        out["sync_accent"] = False
        if out:
            out["panel_border_color"] = ""
        return out or None
    except Exception as e:
        log.debug("Could not load bar-gtk palette: %s", e)
        return None


def get_exec_command_for_daemon() -> list[str]:
    """Return command to spawn the resident drawer daemon (installed binary or local repo)."""
    curr_dir = os.path.dirname(os.path.abspath(__file__))
    app_py = os.path.join(curr_dir, "app.py")
    installed = shutil.which("launcher-gtk")
    if installed and os.path.abspath(curr_dir) == "/usr/share/launcher-gtk":
        return [installed, "--daemon"]
    return [sys.executable, app_py, "--daemon"]


def get_exec_command_for_studio() -> list[str]:
    """Return command to open the launcher-gtk Studio GUI."""
    curr_dir = os.path.dirname(os.path.abspath(__file__))
    app_py = os.path.join(curr_dir, "app.py")
    installed = shutil.which("launcher-gtk")
    if installed and os.path.abspath(curr_dir) == "/usr/share/launcher-gtk":
        return [installed]
    return [sys.executable, app_py]


def is_autostart_enabled() -> bool:
    return os.path.isfile(AUTOSTART_PATH)


_DESKTOP_EXEC_SPECIAL = set(' \t\n"\'\\><~|&;$*?#()`')


def _quote_desktop_exec_arg(arg: str) -> str:
    """Quote an Exec argument according to the Freedesktop Desktop Entry Spec."""
    if not arg or any(ch in _DESKTOP_EXEC_SPECIAL for ch in arg):
        escaped = (
            arg.replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("`", "\\`")
            .replace("$", "\\$")
        )
        return f'"{escaped}"'
    return arg


def set_autostart_enabled(enabled: bool) -> tuple[bool, str]:
    try:
        if enabled:
            os.makedirs(os.path.dirname(AUTOSTART_PATH), exist_ok=True)
            cmd = get_exec_command_for_daemon()
            exec_line = " ".join(_quote_desktop_exec_arg(part) for part in cmd)
            content = (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=launcher-gtk Drawer Daemon\n"
                "Comment=Resident GTK4 Wayland application drawer daemon\n"
                f"Exec={exec_line}\n"
                "Icon=com.marley.launcher-gtk\n"
                "Terminal=false\n"
                "Categories=Utility;GTK;\n"
                "X-GNOME-Autostart-enabled=true\n"
            )
            atomic_write(AUTOSTART_PATH, content)
        else:
            if os.path.exists(AUTOSTART_PATH):
                os.remove(AUTOSTART_PATH)
        return True, ""
    except OSError as e:
        log.error("Autostart toggle failed: %s", e)
        return False, str(e)
