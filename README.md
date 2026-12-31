<p align="center">
  <img src="src/assets/com.marley.launcher-gtk.png" width="128" height="128" alt="launcher-gtk logo" />
</p>

# launcher-gtk

GTK4 and Libadwaita Wayland application drawer with a visual studio. Lets you configure, style, pin, and hide apps in a clean native drawer without editing config files or CSS by hand (though you still can if you want to).

## What it does

- Native Wayland drawer overlay via `gtk4-layer-shell` with a resident daemon and cached app tiles for instant toggling and smooth search
- Switchable layout modes: Fullscreen Grid overlay, Centered Floating Panel, Corner Anchored Start Menu (to open right next to `bar-gtk`), or Compact Spotlight List view
- Fast fuzzy and acronym search (`ff` for Firefox, `vsc` for VS Code) with a built in math calculator (`= 1920/16*9`), direct command runner (`> cmd` or `>> btop` / `Shift+Enter` in terminal), dynamic non empty category tabs (`Tab` / `Shift+Tab`), quick launch (`Ctrl+1` to `Ctrl+9`), pinned favorites row, usage weighted search, and right click, `Menu`, or `Ctrl+Enter` Freedesktop Desktop Actions plus Pin and Hide
- Optional footer bar with quick Studio access and two click confirmed session power controls (Lock, Logout, Suspend, Reboot, Shutdown)
- Live GUI studio matching the rest of the suite: live Grid/List/Anchor drawer preview card, 4 layout presets, 6 color schemes with color swatches, one click Match `bar-gtk` Palette sync, native font picker, pinned and hidden apps manager, daemon log viewer, and a live custom CSS editor that locks conflicting GUI sliders so they never fight your overrides
- Export and import your whole config as JSON
- Same switchable accent colors as my other GTK4 apps (Adwaita Default, Ryzen Red, DLSS Green, 14nm+++ Blue, Archbtw Blue, Saints Purple, Noctua Brown)

## Requirements

Required:
- Python 3.11+
- `gtk4` >= 4.16 + `libadwaita` >= 1.6 + `python-gobject` + `python-cairo`
- `gtk4-layer-shell`

Optional:
- `wlr-randr` for monitor detection on wlroots compositors (River, Labwc, Wayfire, MangoWC, dwl)
- `hyprlock`, `swaylock`, `gtklock`, or `waylock` for the footer lock button

## Install

**Arch (AUR):**

```bash
yay -S launcher-gtk
```

Or build from this repo:

```bash
git clone https://github.com/marleylinux/launcher-gtk
cd launcher-gtk
makepkg -si
```

**Other distros:**

```bash
git clone https://github.com/marleylinux/launcher-gtk
cd launcher-gtk
sudo ./install.sh
```

## Usage & Keybinds

Run `launcher-gtk` to open the visual Studio GUI, or `launcher-gtk --toggle` (or `launcher-gtk --drawer`) to toggle the app drawer overlay. If the resident daemon is not running yet, `--toggle` starts it automatically.

For instant opening on the first keypress, toggle login autostart in Settings or add the resident daemon and keybind to your compositor config:

- **Hyprland:**
  ```ini
  exec-once = launcher-gtk --daemon
  bind = SUPER, D, exec, launcher-gtk --toggle
  ```
- **Sway:**
  ```ini
  exec launcher-gtk --daemon
  bindsym $mod+d exec launcher-gtk --toggle
  ```
- **Niri:**
  ```kdl
  spawn-at-startup "launcher-gtk" "--daemon"
  Mod+D { spawn "launcher-gtk" "--toggle"; }
  ```

## CLI & Config Files

Everything lives in standard XDG paths (`~/.config/launcher-gtk/config.json` and `~/.config/launcher-gtk/custom.css`, daemon logs at `~/.cache/launcher-gtk/daemon.log`). If you edit files by hand, reload live with:

```bash
launcher-gtk --reload
```

Other flags: `--toggle`, `--drawer`, `--open`, `--close`, `--daemon`, `--start`, `--restart`, `--status`, `--stop`. Inside the Studio GUI, `Ctrl+F` / `Ctrl+K` searches the sidebar and `F5` reloads apps and config from disk.

For running straight from the repo without installing, swap `launcher-gtk` for `python3 src/app.py`.

## Uninstall

```bash
sudo ./uninstall.sh
```

## License

GPL-3.0

---

### Check out my other repos:

| [<img src="https://raw.githubusercontent.com/marleylinux/cpupower-gtk/main/src/assets/com.marley.cpupower-gtk.png" width="48" height="48" /><br/>cpupower-gtk](https://github.com/marleylinux/cpupower-gtk) | [<img src="https://raw.githubusercontent.com/marleylinux/Ryzenadj-gtk/main/src/assets/com.marley.ryzenadj-gtk.png" width="48" height="48" /><br/>Ryzenadj-gtk](https://github.com/marleylinux/Ryzenadj-gtk) | [<img src="https://raw.githubusercontent.com/marleylinux/FastFlowLM-gtk/main/src/assets/com.marley.FastFlowLM-gtk.png" width="48" height="48" /><br/>FastFlowLM-gtk](https://github.com/marleylinux/FastFlowLM-gtk) | [<img src="https://raw.githubusercontent.com/marleylinux/arch-gtk/main/src/assets/com.marley.arch-gtk.png" width="48" height="48" /><br/>arch-gtk](https://github.com/marleylinux/arch-gtk) | [<img src="https://raw.githubusercontent.com/marleylinux/bar-gtk/main/src/assets/com.marley.bar-gtk.png" width="48" height="48" /><br/>bar-gtk](https://github.com/marleylinux/bar-gtk) | [<img src="https://raw.githubusercontent.com/marleylinux/launcher-gtk/main/src/assets/com.marley.launcher-gtk.png" width="48" height="48" /><br/>launcher-gtk](https://github.com/marleylinux/launcher-gtk) |
|---|---|---|---|---|---|
