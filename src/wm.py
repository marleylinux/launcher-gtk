"""Wayland window manager detection, monitor queries, and session actions."""
import json
import logging
import os
import pwd
import re
import shlex
import shutil
import socket
import subprocess
import threading

log = logging.getLogger(__name__)

_WM_ENV_CACHE_KEY: tuple[str, ...] | None = None
_NON_SOCKET_WM_TOKENS = (
    "river",
    "qtile",
    "wayfire",
    "labwc",
    "mangowc",
    "mango",
    "dwl",
    "gnome",
    "kde",
    "plasma",
    "cosmic",
)


def _is_unix_socket_live(path: str) -> bool:
    if not os.path.exists(path):
        return False
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(0.2)
            s.connect(path)
        return True
    except OSError:
        return False


def _wm_env_key() -> tuple[str, ...]:
    return (
        os.environ.get("XDG_RUNTIME_DIR", ""),
        os.environ.get("XDG_CURRENT_DESKTOP", ""),
        os.environ.get("DESKTOP_SESSION", ""),
        os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", ""),
        os.environ.get("SWAYSOCK", ""),
        os.environ.get("NIRI_SOCKET", ""),
        os.environ.get("WAYFIRE_CONFIG_FILE", ""),
        os.environ.get("LABWC_PID", ""),
    )


def _ensure_wm_env() -> None:
    """Auto discover live Wayland WM IPC sockets if launched from a minimal environment."""
    global _WM_ENV_CACHE_KEY
    key = _wm_env_key()
    if _WM_ENV_CACHE_KEY == key:
        return

    runtime = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    if not os.path.isdir(runtime):
        _WM_ENV_CACHE_KEY = key
        return
    if not os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        bus = os.path.join(runtime, "bus")
        if os.path.exists(bus):
            os.environ["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={bus}"

    if any(
        os.environ.get(v)
        for v in ("HYPRLAND_INSTANCE_SIGNATURE", "SWAYSOCK", "NIRI_SOCKET", "WAYFIRE_CONFIG_FILE", "LABWC_PID")
    ):
        _WM_ENV_CACHE_KEY = _wm_env_key()
        return

    desktop = (os.environ.get("XDG_CURRENT_DESKTOP") or os.environ.get("DESKTOP_SESSION") or "").lower()
    if any(tok in desktop for tok in _NON_SOCKET_WM_TOKENS):
        _WM_ENV_CACHE_KEY = _wm_env_key()
        return

    want_hypr = (not desktop) or ("hyprland" in desktop)
    want_sway = (not desktop) or ("sway" in desktop)
    want_niri = (not desktop) or ("niri" in desktop)

    if want_hypr and not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        hypr_dir = os.path.join(runtime, "hypr")
        if os.path.isdir(hypr_dir):
            try:
                entries: list[tuple[float, str]] = []
                for entry in os.listdir(hypr_dir):
                    full = os.path.join(hypr_dir, entry)
                    try:
                        mtime = os.stat(full).st_mtime
                    except OSError:
                        mtime = 0.0
                    entries.append((mtime, entry))
                entries.sort(key=lambda item: item[0], reverse=True)
                for _mtime, entry in entries:
                    sock_path = os.path.join(hypr_dir, entry, ".socket.sock")
                    if _is_unix_socket_live(sock_path):
                        os.environ["HYPRLAND_INSTANCE_SIGNATURE"] = entry
                        break
            except OSError:
                pass
    if want_sway and not os.environ.get("SWAYSOCK"):
        try:
            for name in os.listdir(runtime):
                if name.startswith("sway-ipc.") and name.endswith(".sock"):
                    sock_path = os.path.join(runtime, name)
                    if _is_unix_socket_live(sock_path):
                        os.environ["SWAYSOCK"] = sock_path
                        break
        except OSError:
            pass
    if want_niri and not os.environ.get("NIRI_SOCKET"):
        try:
            for name in os.listdir(runtime):
                if name.startswith("niri.") and name.endswith(".sock"):
                    sock_path = os.path.join(runtime, name)
                    if _is_unix_socket_live(sock_path):
                        os.environ["NIRI_SOCKET"] = sock_path
                        break
        except OSError:
            pass

    _WM_ENV_CACHE_KEY = _wm_env_key()


def clean_child_env() -> dict[str, str]:
    """Return process environment with libgtk4-layer-shell removed from LD_PRELOAD."""
    env = dict(os.environ)
    env.pop("LAUNCHER_GTK_PRELOADED", None)
    preload = env.get("LD_PRELOAD", "")
    if preload:
        parts = [p for p in preload.split(":") if p and "libgtk4-layer-shell" not in p]
        if parts:
            env["LD_PRELOAD"] = ":".join(parts)
        else:
            env.pop("LD_PRELOAD", None)
    return env


def _run_text(cmd: list[str], timeout: float = 1.5) -> str:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=clean_child_env())
        if res.returncode == 0:
            return (res.stdout or "").strip()
    except Exception:
        pass
    return ""


def _run_json(cmd: list[str], timeout: float = 1.5):
    out = _run_text(cmd, timeout=timeout)
    if not out:
        return None
    try:
        return json.loads(out)
    except Exception:
        return None


def run_detached(cmd: list[str], cwd: str | None = None) -> bool:
    """Spawn a detached process cleanly without zombies or layer shell preload."""
    if not cmd:
        return False
    env = clean_child_env()
    work_dir = cwd if (cwd and os.path.isdir(cwd)) else None
    try:
        from gi.repository import GLib
    except ImportError:
        GLib = None

    if GLib is not None:
        envp = [f"{k}={v}" for k, v in env.items()]
        flags = (
            GLib.SpawnFlags.SEARCH_PATH
            | GLib.SpawnFlags.STDIN_FROM_DEV_NULL
            | GLib.SpawnFlags.STDOUT_TO_DEV_NULL
            | GLib.SpawnFlags.STDERR_TO_DEV_NULL
        )
        try:
            GLib.spawn_async_with_pipes(
                work_dir,
                cmd,
                envp,
                flags,
                None,
                None,
            )
            return True
        except GLib.Error as e:
            log.warning("Failed to launch %s: %s", cmd, e)
            return False

    try:
        subprocess.Popen(
            cmd,
            cwd=work_dir,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
            start_new_session=True,
        )
        return True
    except OSError as e:
        log.warning("Failed to launch %s: %s", cmd, e)
        return False


def _run_fire_and_reap(cmd: list[str], timeout: float = 2.5) -> None:
    def worker():
        try:
            subprocess.run(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=timeout,
                env=clean_child_env(),
            )
        except Exception:
            pass

    threading.Thread(target=worker, daemon=True).start()


def detect_wm() -> str:
    """Return canonical lowercase WM identifier for the current Wayland session."""
    _ensure_wm_env()
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return "hyprland"
    if os.environ.get("SWAYSOCK"):
        return "sway"
    if os.environ.get("NIRI_SOCKET"):
        return "niri"
    if os.environ.get("WAYFIRE_CONFIG_FILE"):
        return "wayfire"
    if os.environ.get("LABWC_PID"):
        return "labwc"
    desktop = (os.environ.get("XDG_CURRENT_DESKTOP") or os.environ.get("DESKTOP_SESSION") or "").lower()
    for token, canonical in (
        ("hyprland", "hyprland"),
        ("swayfx", "sway"),
        ("sway", "sway"),
        ("niri", "niri"),
        ("river", "river"),
        ("wayfire", "wayfire"),
        ("labwc", "labwc"),
        ("mangowc", "mangowc"),
        ("mango", "mangowc"),
        ("dwl", "dwl"),
        ("qtile", "qtile"),
        ("cosmic", "cosmic"),
        ("gnome", "gnome"),
        ("kde", "kde"),
        ("plasma", "kde"),
    ):
        if token in desktop:
            return canonical
    if os.environ.get("WAYLAND_DISPLAY"):
        return "wayland"
    return "unknown"


def get_wm_display_name(wm_id: str | None = None) -> str:
    wm = wm_id or detect_wm()
    names = {
        "hyprland": "Hyprland",
        "sway": "Sway",
        "niri": "Niri",
        "river": "River",
        "wayfire": "Wayfire",
        "labwc": "Labwc",
        "mangowc": "MangoWC",
        "dwl": "dwl",
        "qtile": "Qtile Wayland",
        "cosmic": "COSMIC",
        "gnome": "GNOME",
        "kde": "KDE Plasma",
        "wayland": "Wayland",
        "unknown": "Unknown",
    }
    return names.get(wm, wm.capitalize())


def list_monitors(wm_id: str | None = None) -> list[dict]:
    """Return list of monitors with name, description, width, height, and focused flag."""
    wm = wm_id or detect_wm()
    monitors: list[dict] = []

    if wm == "hyprland" and shutil.which("hyprctl"):
        data = _run_json(["hyprctl", "monitors", "-j"])
        if isinstance(data, list):
            for idx, m in enumerate(data):
                if m.get("disabled"):
                    continue
                monitors.append({
                    "name": str(m.get("name", f"Monitor-{idx + 1}")),
                    "description": str(m.get("description", "")),
                    "width": int(m.get("width", 0)),
                    "height": int(m.get("height", 0)),
                    "focused": bool(m.get("focused", idx == 0)),
                })
            return monitors

    if wm == "sway" and shutil.which("swaymsg"):
        data = _run_json(["swaymsg", "-t", "get_outputs", "-r"])
        if isinstance(data, list):
            for idx, m in enumerate(data):
                if not m.get("active", True):
                    continue
                mode = m.get("current_mode") or {}
                monitors.append({
                    "name": str(m.get("name", f"Output-{idx + 1}")),
                    "description": str(m.get("model", "")),
                    "width": int(mode.get("width", 0)),
                    "height": int(mode.get("height", 0)),
                    "focused": bool(m.get("focused", idx == 0)),
                })
            return monitors

    if wm == "niri" and shutil.which("niri"):
        data = _run_json(["niri", "msg", "--json", "outputs"])
        if isinstance(data, dict):
            focused_out = _run_json(["niri", "msg", "--json", "focused-output"])
            focused_name = focused_out.get("name") if isinstance(focused_out, dict) else None
            for idx, (name, m) in enumerate(data.items()):
                logical = m.get("logical")
                if not isinstance(logical, dict):
                    continue
                monitors.append({
                    "name": str(name),
                    "description": str(m.get("model", "")),
                    "width": int(logical.get("width", 0)),
                    "height": int(logical.get("height", 0)),
                    "focused": (name == focused_name) if focused_name else (idx == 0),
                })
            return monitors

    if shutil.which("wlr-randr"):
        data = _run_json(["wlr-randr", "--json"])
        if isinstance(data, list):
            for idx, m in enumerate(data):
                if not m.get("enabled", True):
                    continue
                cur = next((md for md in (m.get("modes") or []) if md.get("current")), {})
                monitors.append({
                    "name": str(m.get("name", f"Output-{idx + 1}")),
                    "description": str(m.get("description", "")),
                    "width": int(cur.get("width", 0)),
                    "height": int(cur.get("height", 0)),
                    "focused": False,
                })
            return monitors

    return monitors


def get_focused_monitor_name() -> str | None:
    wm = detect_wm()
    if wm not in ("hyprland", "sway", "niri"):
        return None
    if wm == "niri" and shutil.which("niri"):
        focused_out = _run_json(["niri", "msg", "--json", "focused-output"])
        if isinstance(focused_out, dict) and focused_out.get("name"):
            return str(focused_out["name"])
        return None
    for m in list_monitors(wm):
        if m.get("focused") and m.get("name"):
            return str(m["name"])
    return None


def focus_app_window(app_id: str) -> bool:
    """Focus an existing top level window matching app_id on supported Wayland compositors."""
    if not app_id:
        return False
    wm = detect_wm()
    if wm == "hyprland" and shutil.which("hyprctl"):
        _run_fire_and_reap(["hyprctl", "dispatch", "focuswindow", f"class:^{re.escape(app_id)}$"])
        return True
    if wm == "sway" and shutil.which("swaymsg"):
        _run_fire_and_reap(["swaymsg", f'[app_id="{app_id}"]', "focus"])
        return True
    if wm == "niri" and shutil.which("niri"):
        windows = _run_json(["niri", "msg", "--json", "windows"], timeout=0.6)
        if isinstance(windows, list):
            for w in windows:
                if isinstance(w, dict) and w.get("app_id") == app_id and w.get("id") is not None:
                    _run_fire_and_reap(["niri", "msg", "action", "focus-window", "--id", str(w["id"])])
                    return True
    return False


def detect_color_scheme() -> str:
    """Read GNOME/XDG color scheme preference for GTK4/Libadwaita windows."""
    if shutil.which("gsettings"):
        out = _run_text(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"], timeout=1.0)
        if out:
            return out.strip().strip("'\"")
    return ""


def detect_default_locker() -> str:
    for binary in ("hyprlock", "swaylock", "gtklock", "waylock"):
        if shutil.which(binary):
            return binary
    if shutil.which("loginctl"):
        return "loginctl lock-session"
    return ""


def run_lock(custom_cmd: str = "") -> None:
    cmd_str = (custom_cmd or "").strip() or detect_default_locker()
    if not cmd_str:
        return
    try:
        argv = shlex.split(cmd_str)
    except ValueError:
        argv = cmd_str.split()
    if argv:
        run_detached(argv)


def run_logout(wm_id: str | None = None) -> None:
    wm = wm_id or detect_wm()
    if wm == "hyprland" and shutil.which("hyprctl"):
        _run_fire_and_reap(["hyprctl", "dispatch", "exit"])
        return
    if wm == "sway" and shutil.which("swaymsg"):
        _run_fire_and_reap(["swaymsg", "exit"])
        return
    if wm == "niri" and shutil.which("niri"):
        _run_fire_and_reap(["niri", "msg", "action", "quit", "--skip-confirmation"])
        return
    if wm == "river" and shutil.which("riverctl"):
        _run_fire_and_reap(["riverctl", "exit"])
        return
    if wm == "labwc" and shutil.which("labwc"):
        _run_fire_and_reap(["labwc", "--exit"])
        return
    if shutil.which("loginctl"):
        session_id = os.environ.get("XDG_SESSION_ID", "").strip()
        if session_id:
            _run_fire_and_reap(["loginctl", "terminate-session", session_id])
            return
        user = os.environ.get("USER", "").strip()
        if not user:
            try:
                user = pwd.getpwuid(os.getuid()).pw_name
            except KeyError:
                user = ""
        if user:
            _run_fire_and_reap(["loginctl", "terminate-user", user])


def run_suspend() -> None:
    if shutil.which("systemctl"):
        _run_fire_and_reap(["systemctl", "suspend"])


def run_reboot() -> None:
    if shutil.which("systemctl"):
        _run_fire_and_reap(["systemctl", "reboot"])


def run_shutdown() -> None:
    if shutil.which("systemctl"):
        _run_fire_and_reap(["systemctl", "poweroff"])
