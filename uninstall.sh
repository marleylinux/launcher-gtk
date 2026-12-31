#!/bin/bash
# launcher-gtk uninstaller
# run with: sudo ./uninstall.sh

set -e

if [ "$EUID" -ne 0 ]; then
  echo "Please run as root (sudo ./uninstall.sh)"
  exit 1
fi

echo "==> Removing launcher-gtk..."

if [ -n "${SUDO_USER:-}" ] && [ "$SUDO_USER" != "root" ] && command -v launcher-gtk &> /dev/null; then
    USER_UID="$(id -u "$SUDO_USER" 2>/dev/null || true)"
    USER_RUNTIME="/run/user/$USER_UID"
    if [ -n "$USER_UID" ]; then
        if command -v runuser &> /dev/null; then
            runuser -u "$SUDO_USER" -- env XDG_RUNTIME_DIR="$USER_RUNTIME" launcher-gtk --stop 2>/dev/null || true
        else
            su - "$SUDO_USER" -c "XDG_RUNTIME_DIR='$USER_RUNTIME' launcher-gtk --stop" 2>/dev/null || true
        fi
    fi
fi

rm -rf /usr/share/launcher-gtk
rm -f  /usr/bin/launcher-gtk
rm -f  /usr/share/applications/com.marley.launcher-gtk.desktop
for size in 16 24 32 48 64 128 256 512; do
    rm -f "/usr/share/icons/hicolor/${size}x${size}/apps/com.marley.launcher-gtk.png"
done

update-desktop-database -q 2>/dev/null || true
gtk-update-icon-cache -f -t /usr/share/icons/hicolor 2>/dev/null || true

echo "==> Uninstall complete."
echo "Note: User config (~/.config/launcher-gtk), cache (~/.cache/launcher-gtk), and autostart (~/.config/autostart/launcher-gtk.desktop) were preserved."
