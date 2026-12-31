#!/usr/bin/env python3
"""Application entry point for launcher-gtk Studio GUI and Wayland app drawer daemon."""
import os
import sys


def _ensure_layer_shell_preload() -> None:
    """Reexec with LD_PRELOAD so libgtk4-layer-shell interposes libwayland before GTK starts."""
    if os.environ.get("LAUNCHER_GTK_PRELOADED") == "1":
        return
    cur = os.environ.get("LD_PRELOAD", "")
    if "libgtk4-layer-shell" in cur:
        return
    from ipc import _find_layer_shell_so
    so_path = _find_layer_shell_so()
    if not so_path:
        return
    env = dict(os.environ)
    env["LD_PRELOAD"] = f"{so_path}:{cur}" if cur else so_path
    env["LAUNCHER_GTK_PRELOADED"] = "1"
    os.execvpe(sys.executable, [sys.executable] + sys.argv, env)


def _strip_layer_shell_preload() -> None:
    """Remove libgtk4-layer-shell from LD_PRELOAD so child processes never inherit it."""
    os.environ.pop("LAUNCHER_GTK_PRELOADED", None)
    cur = os.environ.get("LD_PRELOAD", "")
    if cur:
        parts = [p for p in cur.split(":") if p and "libgtk4-layer-shell" not in p]
        if parts:
            os.environ["LD_PRELOAD"] = ":".join(parts)
        else:
            os.environ.pop("LD_PRELOAD", None)


_KNOWN_FLAGS = {
    "-h",
    "--help",
    "-V",
    "--version",
    "--toggle",
    "--drawer",
    "--open",
    "--close",
    "--daemon",
    "--start",
    "--restart",
    "--status",
    "--reload",
    "--stop",
}


def _print_help() -> None:
    from constants import APP_NAME, APP_VER
    print(
        f"{APP_NAME} {APP_VER}\n"
        "Native GTK4 and Libadwaita Wayland application drawer and visual studio.\n\n"
        "Usage: launcher-gtk [OPTION]\n\n"
        "Options:\n"
        "  --toggle, --drawer  Toggle the live app drawer overlay (starts daemon if needed)\n"
        "  --open              Open the app drawer overlay\n"
        "  --close             Close the app drawer overlay\n"
        "  --daemon            Run the resident Wayland app drawer daemon in foreground\n"
        "  --start             Start the resident drawer daemon in the background\n"
        "  --restart           Restart the running drawer daemon\n"
        "  --status            Show live status of the running drawer daemon\n"
        "  --reload            Reload config, apps, and CSS in the running daemon\n"
        "  --stop              Stop the running daemon\n"
        "  -V, --version       Show version and exit\n"
        "  -h, --help          Show this help message and exit\n"
    )


def main() -> int:
    args = sys.argv[1:]

    if "-h" in args or "--help" in args:
        _print_help()
        return 0

    if "-V" in args or "--version" in args:
        from constants import APP_NAME, APP_VER
        print(f"{APP_NAME} {APP_VER}")
        return 0

    unknown = [a for a in args if a.startswith("-") and a not in _KNOWN_FLAGS]
    if unknown:
        print(f"launcher-gtk: unknown option: {unknown[0]}\nTry 'launcher-gtk --help' for usage.", file=sys.stderr)
        return 2

    if "--daemon" in args:
        _ensure_layer_shell_preload()
        import init_gi  # noqa: F401
        _strip_layer_shell_preload()
        from drawer_daemon import run_daemon
        clean_argv = [sys.argv[0]] + [a for a in args if a != "--daemon"]
        return run_daemon(clean_argv, open_on_start=False)

    if "--toggle" in args or "--drawer" in args:
        import ipc
        ok, msg = ipc.toggle_drawer()
        if ok:
            return 0
        print(f"Failed to toggle launcher-gtk drawer: {msg}", file=sys.stderr)
        return 1

    if "--open" in args:
        import ipc
        ok, msg = ipc.open_drawer()
        if ok:
            return 0
        print(f"Failed to open launcher-gtk drawer: {msg}", file=sys.stderr)
        return 1

    if "--close" in args:
        import ipc
        return 0 if ipc.close_drawer() else 1

    if "--start" in args:
        import ipc
        ok, msg = ipc.start_daemon()
        if ok:
            print(msg)
            return 0
        print(f"Failed to start launcher-gtk daemon: {msg}", file=sys.stderr)
        return 1

    if "--restart" in args:
        import ipc
        ok, msg = ipc.restart_daemon()
        if ok:
            print(msg)
            return 0
        print(f"Failed to restart launcher-gtk daemon: {msg}", file=sys.stderr)
        return 1

    if "--status" in args:
        import ipc
        st = ipc.get_daemon_status()
        if not st or not st.get("ok"):
            print("launcher-gtk daemon is not running.", file=sys.stderr)
            return 1
        wm_name = st.get("wm", "unknown")
        layer = "yes" if st.get("layer_shell") else "no"
        mode = st.get("layout_mode", "fullscreen")
        apps_n = st.get("apps_count", 0)
        vis = "open" if st.get("visible") else "hidden"
        print(
            f"launcher-gtk daemon is running "
            f"(wm={wm_name}, layer-shell={layer}, mode={mode}, apps={apps_n}, drawer={vis})"
        )
        return 0

    if "--reload" in args:
        import ipc
        if ipc.reload_daemon():
            return 0
        print("launcher-gtk daemon is not running (cannot reload).", file=sys.stderr)
        return 1

    if "--stop" in args:
        import ipc
        if ipc.stop_daemon():
            return 0
        print("launcher-gtk daemon is not running.", file=sys.stderr)
        return 1

    import init_gi  # noqa: F401
    from main import LauncherGtkApp
    app = LauncherGtkApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
