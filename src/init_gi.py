"""Initialize GI versions and preload gtk4 layer shell when available."""
import ctypes
import ctypes.util
import gi


def preload_layer_shell() -> bool:
    """Load libgtk4-layer-shell before GTK initializes Wayland."""
    for name in ("libgtk4-layer-shell.so.0", "libgtk4-layer-shell.so"):
        try:
            ctypes.CDLL(name, mode=ctypes.RTLD_GLOBAL)
            return True
        except OSError:
            continue
    found = ctypes.util.find_library("gtk4-layer-shell")
    if found:
        try:
            ctypes.CDLL(found, mode=ctypes.RTLD_GLOBAL)
            return True
        except OSError:
            pass
    return False


preload_layer_shell()

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Adw", "1")
gi.require_version("Pango", "1.0")
gi.require_version("Graphene", "1.0")

HAS_LAYER_SHELL = False
try:
    gi.require_version("Gtk4LayerShell", "1.0")
    from gi.repository import Gtk4LayerShell  # noqa: F401
    HAS_LAYER_SHELL = True
except (ValueError, ImportError):
    HAS_LAYER_SHELL = False
