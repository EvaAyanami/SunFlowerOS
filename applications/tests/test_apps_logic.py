"""Logique des ponts propres à chaque application (sans interface)."""
import configparser
import datetime as dt
import unittest
from pathlib import Path
from unittest import mock

from tests import _helpers as H

import debug_bridge
import software_bridge
import system_bridge
import welcome_bridge
from sunflower_core import doctor


class Welcome(unittest.TestCase):
    def test_settings_roundtrip_and_first_run(self):
        p = H.tmpdir() / "sunflower" / "welcome.toml"
        self.assertTrue(welcome_bridge.load_settings(p)["show_at_startup"])      # défaut
        self.assertTrue(welcome_bridge.should_start(True, p))
        welcome_bridge.save_settings(False, p)
        self.assertIn("show_at_startup = false", p.read_text())
        self.assertFalse(welcome_bridge.should_start(True, p))                   # autostart : ne s'ouvre pas
        self.assertTrue(welcome_bridge.should_start(False, p))                   # lancement manuel : toujours
        p.write_text("cassé = = =")
        self.assertTrue(welcome_bridge.load_settings(p)["show_at_startup"])

    def test_bridge_writes_setting(self):
        H.qapp()
        p = H.tmpdir() / "welcome.toml"
        b = welcome_bridge.WelcomeBridge(p)
        b.showAtStartup = False
        self.assertFalse(welcome_bridge.load_settings(p)["show_at_startup"])

    def test_main_first_run_exits_silently(self):
        m = H.load_main("welcome-center")
        p = welcome_bridge.settings_path()
        welcome_bridge.save_settings(False, p)
        try:
            self.assertEqual(m.pre(m.parser().parse_args(["--first-run"])), 0)
            self.assertIsNone(m.pre(m.parser().parse_args([])))
        finally:
            p.unlink()


class System(unittest.TestCase):
    def test_kcm_entries(self):
        e = system_bridge.kcm_entries()
        self.assertEqual(len(e), len(system_bridge.KCM_ORDER))
        self.assertTrue(all(x["label"] and not x["label"].startswith("kcm_") for x in e))
        for k in system_bridge.SIDEBAR_KCMS:
            self.assertIn(k, {x["id"] for x in e})

    def test_check_updates_absent(self):
        with mock.patch("shutil.which", return_value=None):
            self.assertEqual(system_bridge.check_updates(), {"available": False, "items": [], "error": ""})

    def test_check_updates_parsing(self):
        fake = mock.Mock(returncode=0, stdout="mesa 1-1 -> 1-2\n", stderr="")
        with mock.patch("shutil.which", return_value="/usr/bin/checkupdates"), \
             mock.patch("subprocess.run", return_value=fake):
            r = system_bridge.check_updates()
        self.assertEqual(r["items"], [{"name": "mesa", "old": "1-1", "new": "1-2"}])
        none = mock.Mock(returncode=2, stdout="", stderr="")
        with mock.patch("shutil.which", return_value="/usr/bin/checkupdates"), \
             mock.patch("subprocess.run", return_value=none):
            self.assertEqual(system_bridge.check_updates()["items"], [])

    def test_system_info_rows(self):
        rows = system_bridge.system_info()
        self.assertTrue(all(r["value"] for r in rows))

    def test_update_goes_through_preview(self):
        H.qapp()
        from sunflower_ui.tasks import ActionQueue
        q = ActionQueue()
        system_bridge.SystemBridge(q).update()
        self.assertEqual(q.state, "pending")
        self.assertEqual(q.commands[0]["text"], "pkexec /usr/lib/sunflower/sunflower-system-update --noconfirm")


class Software(unittest.TestCase):
    def test_term_validation(self):
        self.assertTrue(software_bridge.valid_term("gimp"))
        for bad in ("", "a", "-Syu", "x" * 81, "a\nb"):
            self.assertFalse(software_bridge.valid_term(bad))

    def test_search_without_tools_is_honest(self):
        with mock.patch("shutil.which", return_value=None):
            r = software_bridge.search("gimp")
        self.assertEqual(r["results"], [])
        self.assertFalse(r["pacman"])
        self.assertFalse(r["flatpak"])

    def test_search_parses_real_formats(self):
        def fake_run(argv, timeout=60):
            if argv[0] == "pacman":
                return 0, "extra/gimp 3.0-1 [installé]\n    Images\naur/x 1-1\n    y\n", ""
            return 0, "org.gimp.GIMP\tGIMP\tImages\t3.0\tflathub\n", ""
        with mock.patch("shutil.which", return_value="/x"), mock.patch.object(software_bridge, "_run", fake_run):
            r = software_bridge.search("gimp")
        prov = [(x["name"], x["provenance"]) for x in r["results"]]
        self.assertEqual(prov, [("gimp", "repo"), ("x", "aur"), ("GIMP", "flathub")])
        self.assertTrue(r["results"][0]["installed"])

    def test_flatpak_info(self):
        info = software_bridge.parse_flatpak_info("        ID: org.gimp.GIMP\n       Ref: app/org.gimp.GIMP/x86_64/stable\n")
        self.assertEqual(info["ID"], "org.gimp.GIMP")

    def test_install_uses_core_command(self):
        H.qapp()
        from sunflower_ui.tasks import ActionQueue
        q = ActionQueue()
        b = software_bridge.SoftwareBridge(q)
        b.install("gimp", "pacman", "extra")
        self.assertEqual(q.commands[0]["text"], "pkexec pacman -S --needed --noconfirm gimp")
        q.cancel()
        b.install("org.gimp.GIMP", "flatpak", "flathub")
        self.assertEqual(q.commands[0]["text"], "flatpak install --user -y flathub org.gimp.GIMP")
        self.assertFalse(q.commands[0]["privileged"])
        q.cancel()
        b.install("--evil", "pacman", "")
        self.assertEqual(q.state, "idle")


class Debug(unittest.TestCase):
    def test_report_path_and_write(self):
        p = debug_bridge.default_report_path(dt.datetime(2026, 12, 3, 9, 5), Path("/home/x"))
        self.assertEqual(str(p), "/home/x/sunflower-diagnostic-20261203-0905.md")
        out = debug_bridge.write_report(H.tmpdir() / "r.md", "# ok")
        self.assertEqual(out.read_text(), "# ok")

    def test_bridge_runs_in_background(self):
        H.qapp()
        b = debug_bridge.DebugBridge()
        checks = [("Écho", ["sh", "-c", "printf 'token=%s%s\\n' abc 123"]), ("Absent", ["outil-absent-xyz"])]
        with mock.patch.object(doctor, "CHECKS", checks):
            b.run()
            self.assertTrue(b.running)
            self.assertTrue(H.wait_until(lambda: not b.running))
        self.assertEqual(len(b.sections), 2)
        self.assertIn("<masqué>", b.sections[0]["output"])        # secrets masqués par core.doctor
        self.assertNotIn("abc123", b.markdown)
        self.assertFalse(b.sections[1]["available"])
        target = H.tmpdir() / "rapport.md"
        self.assertEqual(b.exportTo(str(target)), str(target))
        self.assertIn("# Rapport de diagnostic", target.read_text())


class DesktopFiles(unittest.TestCase):
    EXPECTED = {"welcome-center": "welcome", "system-center": "system", "software-center": "software",
                "debug-center": "debug", "ai-center": "ai", "toolbox": "toolbox"}

    def test_desktop_entries(self):
        for d, short in self.EXPECTED.items():
            f = H.APPS / d / f"org.sunflower.{short}.desktop"
            self.assertTrue(f.exists(), f)
            cp = configparser.ConfigParser(interpolation=None)
            cp.optionxform = str
            cp.read(f, encoding="utf-8")
            e = cp["Desktop Entry"]
            self.assertEqual(e["Type"], "Application")
            self.assertEqual(e["Icon"], f"sunflower-{short}")
            self.assertTrue(e["Exec"].startswith(f"sunflower-{short}"))
            self.assertTrue(e["Categories"].endswith(";"))
            self.assertTrue((H.APPS / "bin" / f"sunflower-{short}").exists())
            m = H.load_main(d)
            self.assertEqual(m.APP_ID, f"org.sunflower.{short}")


if __name__ == "__main__":
    unittest.main()
