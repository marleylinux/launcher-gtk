"""Unit tests for launcher-gtk config, app indexing, quick actions, CSS, IPC, and WM helpers."""
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import apps_index
import config as config_mod
import css_conflicts
import ipc
import quick_actions
import styles
import wm
from constants import make_default_config


class TestConfig(unittest.TestCase):
    def test_merge_clamps_values_and_rejects_bool_numbers(self):
        loaded = {
            "ui": {
                "theme": "nonexistent_theme",
                "sidebar_expanded": ["Drawer", 123, ["bad"], "Appearance"],
            },
            "drawer": {
                "layout_mode": "invalid",
                "columns": 99,
                "icon_size": 4,
                "opacity": 3.5,
                "panel_width": True,
                "pinned_apps": ["a.desktop", "a.desktop", ""],
            }
        }
        cfg = config_mod._merge_config_dict(loaded)
        self.assertEqual(cfg["ui"]["theme"], "default")
        self.assertEqual(cfg["ui"]["sidebar_expanded"], ["Drawer", "Appearance"])
        d = cfg["drawer"]
        self.assertEqual(d["layout_mode"], "fullscreen")
        self.assertEqual(d["columns"], 12)
        self.assertEqual(d["icon_size"], 24)
        self.assertEqual(d["opacity"], 1.0)
        self.assertEqual(d["panel_width"], 860)
        self.assertEqual(d["pinned_apps"], ["a.desktop"])

    def test_autostart_quotes_paths_with_spaces(self):
        with tempfile.TemporaryDirectory() as td:
            apath = os.path.join(td, "launcher-gtk.desktop")
            with mock.patch.object(config_mod, "AUTOSTART_PATH", apath), mock.patch.object(
                config_mod, "get_exec_command_for_daemon", return_value=["/usr/bin/python3", "/my dir/app.py", "--daemon"]
            ):
                ok, err = config_mod.set_autostart_enabled(True)
                self.assertTrue(ok, err)
                with open(apath, "r", encoding="utf-8") as f:
                    text = f.read()
                self.assertIn('Exec=/usr/bin/python3 "/my dir/app.py" --daemon', text)

    def test_save_and_import_roundtrip_strips_lock_cmd(self):
        cfg = make_default_config()
        config_mod.apply_layout_preset(cfg["drawer"], "floating")
        config_mod.apply_color_scheme(cfg["drawer"], "dotfile_lavender")
        cfg["drawer"]["lock_cmd"] = "hyprlock --immediate"
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "export.json")
            config_mod.save_config(cfg, path)
            loaded = config_mod.import_config_from_file(path)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded["drawer"]["layout_mode"], "floating")
            self.assertEqual(loaded["drawer"]["bg_color"], "#1e1e2e")
            self.assertEqual(loaded["drawer"]["lock_cmd"], "")

    def test_import_preserves_custom_css_over_existing_file(self):
        with tempfile.TemporaryDirectory() as td:
            cfg_path = os.path.join(td, "config.json")
            css_path = os.path.join(td, "custom.css")
            export_path = os.path.join(td, "export.json")
            with open(css_path, "w", encoding="utf-8") as f:
                f.write(".drawer-panel { color: red; }\n")

            exported = make_default_config()
            exported["custom_css"] = ".drawer-panel { border-radius: 32px; }\n"
            config_mod.save_config(exported, export_path)

            with mock.patch.object(config_mod, "CONFIG_PATH", cfg_path), mock.patch.object(
                config_mod, "CUSTOM_CSS_PATH", css_path
            ):
                loaded = config_mod.import_config_from_file(export_path)
                self.assertIsNotNone(loaded)
                self.assertEqual(loaded["custom_css"], ".drawer-panel { border-radius: 32px; }\n")
                config_mod.save_config(loaded, cfg_path, write_custom_css=True)
                with open(css_path, "r", encoding="utf-8") as f:
                    self.assertEqual(f.read(), ".drawer-panel { border-radius: 32px; }\n")


    def test_bar_gtk_palette_import(self):
        sample = {
            "ui": {"selected_bar_id": "main"},
            "bars": [
                {
                    "id": "main",
                    "bg_color": "#11121a",
                    "fg_color": "#f5f5f5",
                    "border_color": "#7aa2f7",
                    "module_bg_color": "#ffffff",
                    "opacity": 0.85,
                    "font_family": "JetBrainsMono",
                    "sync_accent": False,
                    "custom_accent": "#7aa2f7",
                }
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "config.json")
            with open(p, "w", encoding="utf-8") as f:
                import json
                json.dump(sample, f)
            pal = config_mod.load_bar_gtk_palette(p)
            self.assertIsNotNone(pal)
            self.assertEqual(pal["bg_color"], "#11121a")
            self.assertEqual(pal["font_family"], "JetBrainsMono")
            self.assertEqual(pal["opacity"], 0.85)


class TestAppsIndex(unittest.TestCase):
    def _sample_apps(self):
        return [
            apps_index.DesktopApp(
                app_id="firefox.desktop",
                name="Firefox",
                generic_name="Web Browser",
                description="Browse the World Wide Web",
                executable="firefox",
                commandline="firefox %u",
                icon=None,
                icon_name="firefox",
                categories=("internet",),
                keywords=("web", "browser"),
                terminal=False,
                actions=(apps_index.DesktopAction("new-private-window", "New Private Window"),),
            ),
            apps_index.DesktopApp(
                app_id="kitty.desktop",
                name="Kitty",
                generic_name="Terminal Emulator",
                description="Fast GPU terminal",
                executable="kitty",
                commandline="kitty",
                icon=None,
                icon_name="kitty",
                categories=("system",),
                keywords=("shell", "term"),
                terminal=False,
            ),
        ]

    def test_classify_categories(self):
        self.assertEqual(apps_index.classify_categories("Network;WebBrowser;"), ("internet",))
        self.assertEqual(apps_index.classify_categories("UnknownCat;"), ("other",))

    def test_filter_and_sort(self):
        apps = self._sample_apps()
        res = apps_index.filter_and_sort_apps(apps, query="fire")
        self.assertEqual([a.app_id for a in res], ["firefox.desktop"])

        res_cat = apps_index.filter_and_sort_apps(apps, category="system")
        self.assertEqual([a.app_id for a in res_cat], ["kitty.desktop"])

        res_hidden = apps_index.filter_and_sort_apps(apps, hidden_ids={"firefox.desktop"})
        self.assertEqual([a.app_id for a in res_hidden], ["kitty.desktop"])

        res_usage = apps_index.filter_and_sort_apps(
            apps, sort_mode="usage", usage_counts={"kitty.desktop": 9, "firefox.desktop": 1}
        )
        self.assertEqual([a.app_id for a in res_usage], ["kitty.desktop", "firefox.desktop"])

        # Fuzzy subsequence and desktop action search
        res_fuzzy = apps_index.filter_and_sort_apps(apps, query="frefox")
        self.assertEqual([a.app_id for a in res_fuzzy], ["firefox.desktop"])
        res_act = apps_index.filter_and_sort_apps(apps, query="private")
        self.assertEqual([a.app_id for a in res_act], ["firefox.desktop"])
        matched = apps_index.find_matching_action(apps[0], "private")
        self.assertIsNotNone(matched)
        self.assertEqual(matched.action_id, "new-private-window")

    def test_strip_field_codes_and_percent_escape(self):
        self.assertEqual(apps_index._strip_exec_field_codes("firefox --new-window %U"), ["firefox", "--new-window"])
        self.assertEqual(apps_index._strip_exec_field_codes("app --fmt %%s %f"), ["app", "--fmt", "%s"])
        self.assertEqual(apps_index._strip_exec_field_codes("app --url=%u --file=%F --pct=100%%"), ["app", "--url=", "--file=", "--pct=100%"])

    def test_find_matching_action_with_acronym_and_executable(self):
        apps = self._sample_apps()
        vscode = apps_index.DesktopApp(
            app_id="code.desktop",
            name="Visual Studio Code",
            generic_name="Text Editor",
            description="Code editor",
            executable="/usr/bin/code",
            commandline="code %F",
            icon=None,
            icon_name="code",
            categories=("development",),
            keywords=("ide",),
            terminal=False,
            actions=(apps_index.DesktopAction("new-empty-window", "New Empty Window"),),
        )
        m_ff = apps_index.find_matching_action(apps[0], "ff priv")
        self.assertIsNotNone(m_ff)
        self.assertEqual(m_ff.action_id, "new-private-window")

        m_vsc = apps_index.find_matching_action(vscode, "vsc new")
        self.assertIsNotNone(m_vsc)
        self.assertEqual(m_vsc.action_id, "new-empty-window")

    def test_usage_counts_record_and_clear(self):
        with tempfile.TemporaryDirectory() as td:
            upath = os.path.join(td, "usage.json")
            apps_index.record_app_launch("kitty.desktop", upath)
            apps_index.record_app_launch("kitty.desktop", upath)
            self.assertEqual(apps_index.load_usage_counts(upath), {"kitty.desktop": 2})
            self.assertTrue(apps_index.clear_usage_counts(upath))
            self.assertEqual(apps_index.load_usage_counts(upath), {})

    def test_usage_counts_ignores_bool_and_non_finite_values(self):
        with tempfile.TemporaryDirectory() as td:
            upath = os.path.join(td, "usage.json")
            with open(upath, "w", encoding="utf-8") as f:
                f.write('{"good.desktop": 5, "bool.desktop": true, "nan.desktop": NaN, "inf.desktop": Infinity}\n')
            self.assertEqual(apps_index.load_usage_counts(upath), {"good.desktop": 5})

    def test_detect_terminal_respects_env_terminal_flags(self):
        with mock.patch("apps_index.shutil.which", side_effect=lambda name: f"/usr/bin/{name}"):
            with mock.patch.dict(os.environ, {"TERMINAL": "wezterm"}):
                self.assertEqual(apps_index._detect_terminal(), ["wezterm", "start", "--"])
            with mock.patch.dict(os.environ, {"TERMINAL": "gnome-terminal"}):
                self.assertEqual(apps_index._detect_terminal(), ["gnome-terminal", "--"])
            with mock.patch.dict(os.environ, {"TERMINAL": "xfce4-terminal"}):
                self.assertEqual(apps_index._detect_terminal(), ["xfce4-terminal", "-x"])
            with mock.patch.dict(os.environ, {"TERMINAL": "xdg-terminal-exec"}):
                self.assertEqual(apps_index._detect_terminal(), ["xdg-terminal-exec"])
            with mock.patch.dict(os.environ, {"TERMINAL": "kitty --single-instance"}):
                self.assertEqual(apps_index._detect_terminal(), ["kitty", "--single-instance", "-e"])
            with mock.patch.dict(os.environ, {"TERMINAL": "kitty -e"}):
                self.assertEqual(apps_index._detect_terminal(), ["kitty", "-e"])

    def test_fuzzy_subsequence_fallback_matches_across_boundaries(self):
        self.assertGreater(apps_index._fuzzy_subsequence_score("alacritty term", "cty"), 0)
        self.assertGreater(apps_index._fuzzy_subsequence_score("gparted prefs", "pd"), 0)
        self.assertEqual(apps_index._fuzzy_subsequence_score("firefox", "xyz"), 0)


class TestQuickActions(unittest.TestCase):
    def test_evaluate_math_valid(self):
        self.assertEqual(quick_actions.evaluate_math("= 2 + 2"), "4")
        self.assertEqual(quick_actions.evaluate_math("1920/16*9"), "1080")
        self.assertEqual(quick_actions.evaluate_math("sqrt(81)"), "9")
        self.assertEqual(quick_actions.evaluate_math("= round(pi, 2)"), "3.14")

    def test_evaluate_math_safety_and_non_math(self):
        self.assertIsNone(quick_actions.evaluate_math("2048"))
        self.assertIsNone(quick_actions.evaluate_math("firefox"))
        self.assertIsNone(quick_actions.evaluate_math("1 / 0"))
        self.assertIsNone(quick_actions.evaluate_math("9 ** 9999"))
        self.assertIsNone(quick_actions.evaluate_math("10**1000 * 10**1000 * 10**1000 * 10**1000 * 10**1000"))
        self.assertIsNone(quick_actions.evaluate_math("= 1 + 1\x00"))
        self.assertIsNone(quick_actions.evaluate_math("__import__('os').system('id')"))

    def test_run_command_parsing(self):
        self.assertEqual(quick_actions.parse_run_command("> kitty -e htop"), ("kitty -e htop", ["kitty", "-e", "htop"], False))
        self.assertEqual(quick_actions.parse_run_command(">> btop"), ("btop", ["btop"], True))
        self.assertIsNone(quick_actions.parse_run_command(">   "))
        self.assertIsNone(quick_actions.parse_run_command(">>  "))
        self.assertIsNone(quick_actions.parse_run_command("firefox"))
        self.assertEqual(quick_actions.can_run_direct_command("sh -c true"), ["sh", "-c", "true"])
        self.assertIsNone(quick_actions.can_run_direct_command("definitely_not_a_real_binary_xyz"))
        with mock.patch("quick_actions.os.path.expanduser", side_effect=lambda p: p.replace("~", "/home/test")), mock.patch(
            "quick_actions.shutil.which", side_effect=lambda cmd: cmd if cmd == "/home/test/bin/mytool" else None
        ):
            self.assertEqual(
                quick_actions.can_run_direct_command("~/bin/mytool ~/doc"),
                ["/home/test/bin/mytool", "/home/test/doc"],
            )


class TestCssConflictsAndStyles(unittest.TestCase):
    def test_drawer_css_builds_without_deprecated_alpha(self):
        cfg = make_default_config()["drawer"]
        css_full = styles.build_drawer_css(cfg, "arch")
        self.assertIn("window.launcher-gtk-surface", css_full)
        self.assertIn("#1793d1", css_full)
        self.assertNotIn("alpha(", css_full)

        cfg["layout_mode"] = "floating"
        css_float = styles.build_drawer_css(cfg, "ryzen")
        self.assertIn("box-shadow:", css_float)
        self.assertIn("#ed1c24", css_float)
        self.assertIn("popover.drawer-context-popover > arrow", css_float)

        cfg["bg_color"] = "#f6f5f4"
        css_light = styles.build_drawer_css(cfg, "default")
        self.assertIn("#c01c28", css_light)
        self.assertEqual(styles._contrast_fg("#7aa2f7"), "#111111")
        self.assertEqual(styles._contrast_fg("#fe8019"), "#111111")
        self.assertEqual(styles._contrast_fg("#3584e4"), "#ffffff")

        cfg["layout_mode"] = "fullscreen"
        cfg["panel_border_color"] = "#1793d1"
        cfg["border_width"] = 4
        css_panel_border = styles.build_drawer_css(cfg, "default")
        self.assertIn("border: 4px solid #1793d1;", css_panel_border)

    def test_conflict_detection_ignores_hover_and_comments(self):
        css = """
        /* .drawer-panel { background-color: red; } */
        .drawer-app-tile:hover { border-radius: 99px; }
        .drawer-panel { background-color: #000000; border-radius: 30px; }
        .drawer-search-entry { background-color: #111111; }
        """
        conflicts = css_conflicts.detect_custom_css_conflicts(css)
        self.assertIn("bg_color", conflicts)
        self.assertIn("opacity", conflicts)
        self.assertIn("border_radius", conflicts)
        self.assertIn("card_bg_color", conflicts)
        self.assertIn("card_opacity", conflicts)
        self.assertNotIn("tile_radius", conflicts)

    def test_font_button_clears_without_type_error(self):
        import init_gi  # noqa: F401
        from gi.repository import Gdk, Gtk

        if not Gtk.init_check() or Gdk.Display.get_default() is None:
            self.skipTest("No graphical display available")
        import widgets

        row, btn, clear_btn = widgets.build_font_row("Font", "Sub", "font-x-generic-symbolic", "", lambda _f: None)
        self.assertIsNotNone(row)
        self.assertFalse(clear_btn.get_sensitive())
        widgets.set_font_button_family(btn, "Inter")
        self.assertTrue(clear_btn.get_sensitive())
        self.assertEqual(btn.get_font_desc().get_family(), "Inter")
        widgets.set_font_button_family(btn, "")
        self.assertFalse(clear_btn.get_sensitive())
        self.assertIsNone(btn.get_font_desc().get_family())


class TestIpcAndWm(unittest.TestCase):
    def test_ipc_roundtrip(self):
        old_xdg = os.environ.get("XDG_RUNTIME_DIR")
        with tempfile.TemporaryDirectory() as td:
            os.environ["XDG_RUNTIME_DIR"] = td
            srv = ipc.IpcServer(lambda cmd: {"ok": True, "echo": cmd})
            try:
                srv.start()
                self.assertEqual(ipc.send_ipc_command("ping"), {"ok": True, "echo": "ping"})
                self.assertEqual(ipc.send_ipc_command("status"), {"ok": True, "echo": "status"})
            finally:
                srv.stop()
                if old_xdg is None:
                    os.environ.pop("XDG_RUNTIME_DIR", None)
                else:
                    os.environ["XDG_RUNTIME_DIR"] = old_xdg

    def test_clean_child_env_strips_only_layer_shell(self):
        old = os.environ.get("LD_PRELOAD")
        try:
            os.environ["LD_PRELOAD"] = "/usr/lib/libgtk4-layer-shell.so.0:/usr/lib/libfoo.so"
            cleaned = wm.clean_child_env()
            self.assertEqual(cleaned.get("LD_PRELOAD"), "/usr/lib/libfoo.so")
        finally:
            if old is None:
                os.environ.pop("LD_PRELOAD", None)
            else:
                os.environ["LD_PRELOAD"] = old

    def test_duplicate_ipc_server_does_not_unlink_live_socket(self):
        old_xdg = os.environ.get("XDG_RUNTIME_DIR")
        with tempfile.TemporaryDirectory() as td:
            os.environ["XDG_RUNTIME_DIR"] = td
            srv1 = ipc.IpcServer(lambda cmd: {"ok": True, "echo": cmd})
            srv2 = ipc.IpcServer(lambda cmd: {"ok": True, "echo": "srv2"})
            try:
                srv1.start()
                with self.assertRaises(RuntimeError):
                    srv2.start()
                srv2.stop()
                self.assertEqual(ipc.send_ipc_command("ping"), {"ok": True, "echo": "ping"})
            finally:
                srv1.stop()
                if old_xdg is None:
                    os.environ.pop("XDG_RUNTIME_DIR", None)
                else:
                    os.environ["XDG_RUNTIME_DIR"] = old_xdg

    def test_ipc_server_rapid_stop_and_restart(self):
        old_xdg = os.environ.get("XDG_RUNTIME_DIR")
        with tempfile.TemporaryDirectory() as td:
            os.environ["XDG_RUNTIME_DIR"] = td
            srv1 = ipc.IpcServer(lambda cmd: {"ok": True, "srv": 1})
            srv2 = ipc.IpcServer(lambda cmd: {"ok": True, "srv": 2})
            try:
                srv1.start()
                self.assertEqual(ipc.send_ipc_command("ping"), {"ok": True, "srv": 1})
                srv1.stop()
                srv2.start()
                self.assertEqual(ipc.send_ipc_command("ping"), {"ok": True, "srv": 2})
            finally:
                srv2.stop()
                if old_xdg is None:
                    os.environ.pop("XDG_RUNTIME_DIR", None)
                else:
                    os.environ["XDG_RUNTIME_DIR"] = old_xdg

    def test_wlr_randr_does_not_force_focused_monitor(self):
        fake_outputs = [
            {"name": "DP-1", "description": "Primary", "enabled": True, "modes": [{"width": 2560, "height": 1440, "current": True}]},
            {"name": "DP-2", "description": "Secondary", "enabled": True, "modes": [{"width": 1920, "height": 1080, "current": True}]},
        ]
        with mock.patch("wm.detect_wm", return_value="river"), mock.patch(
            "wm.shutil.which", side_effect=lambda name: "/usr/bin/wlr-randr" if name == "wlr-randr" else None
        ), mock.patch("wm._run_json", return_value=fake_outputs):
            mons = wm.list_monitors("river")
            self.assertEqual(len(mons), 2)
            self.assertTrue(all(not m["focused"] for m in mons))
            self.assertIsNone(wm.get_focused_monitor_name())

    def test_run_logout_prefers_xdg_session_id(self):
        with mock.patch("wm.detect_wm", return_value="wayland"), mock.patch(
            "wm.shutil.which", side_effect=lambda name: "/usr/bin/loginctl" if name == "loginctl" else None
        ), mock.patch("wm._run_fire_and_reap") as mock_run, mock.patch.dict(
            os.environ, {"XDG_SESSION_ID": "42"}, clear=False
        ):
            wm.run_logout()
            mock_run.assert_called_once_with(["loginctl", "terminate-session", "42"])

    def test_run_detached_spawns_and_handles_missing_binary(self):
        self.assertTrue(wm.run_detached(["true"]))
        self.assertFalse(wm.run_detached(["definitely_missing_binary_launcher_gtk_xyz"]))

    def test_cli_help_version_and_unknown_flag(self):
        app_py = os.path.join(os.path.dirname(__file__), "..", "src", "app.py")
        res_ver = subprocess.run([sys.executable, app_py, "--version"], capture_output=True, text=True)
        self.assertEqual(res_ver.returncode, 0)
        self.assertIn("launcher-gtk", res_ver.stdout)

        res_help = subprocess.run([sys.executable, app_py, "--help"], capture_output=True, text=True)
        self.assertEqual(res_help.returncode, 0)
        self.assertIn("--toggle", res_help.stdout)

        res_bad = subprocess.run([sys.executable, app_py, "--definitely-unknown"], capture_output=True, text=True)
        self.assertEqual(res_bad.returncode, 2)
        self.assertIn("unknown option", res_bad.stderr)


if __name__ == "__main__":
    unittest.main()
