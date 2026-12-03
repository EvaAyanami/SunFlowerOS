"""Ajouts rétrocompatibles dans sunflower-core (pkg, hw, kcm, doctor)."""
import unittest
from pathlib import Path
from unittest import mock

from tests import _helpers as H

from sunflower_core import doctor, hw, kcm, pkg


class PkgParsers(unittest.TestCase):
    def test_pacman_ss(self):
        out = pkg.parse_pacman_ss(
            "extra/firefox 133.0-1 [installé]\n    Navigateur\n    sur deux lignes\n"
            "core/base-devel 1-2 (base-devel)\n    Outils\ncachyos-extra-v3/mesa 1:25.0-1 [installé : 24.3]\n    GL\n")
        self.assertEqual([r.name for r in out], ["firefox", "base-devel", "mesa"])
        self.assertTrue(out[0].installed)
        self.assertFalse(out[1].installed)
        self.assertEqual(out[0].description, "Navigateur sur deux lignes")
        self.assertEqual(out[2].source_label, "Dépôt CachyOS (officiel)")

    def test_flatpak_search(self):
        out = pkg.parse_flatpak_search("org.gimp.GIMP\tGIMP\tÉditeur\t3.0\tflathub\nAucune ligne\n")
        self.assertEqual(len(out), 1)
        self.assertEqual((out[0].app_id, out[0].kind, out[0].source), ("org.gimp.GIMP", "flatpak", "flathub"))

    def test_checkupdates(self):
        self.assertEqual(pkg.parse_checkupdates("linux 6.1-1 -> 6.2-1\nbruit\n"), [("linux", "6.1-1", "6.2-1")])

    def test_package_commands(self):
        c = pkg.package_install_command("gimp")
        self.assertEqual(c.argv, ["pkexec", "pacman", "-S", "--needed", "--noconfirm", "gimp"])
        self.assertTrue(c.privileged)
        f = pkg.package_install_command("org.gimp.GIMP", "flatpak")
        self.assertEqual(f.argv[:4], ["flatpak", "install", "--user", "-y"])
        self.assertFalse(f.privileged)
        self.assertEqual(pkg.package_remove_command("gimp").argv[:3], ["pkexec", "pacman", "-Rns"])
        with self.assertRaises(ValueError):
            pkg.package_install_command("--root=/")
        with self.assertRaises(ValueError):
            pkg.package_install_command("a;rm -rf")

    def test_update_and_service(self):
        self.assertEqual(pkg.update_command().argv, ["pkexec", "pacman", "-Syu", "--noconfirm"])
        self.assertEqual(pkg.service_command("start", "ollama").argv, ["pkexec", "systemctl", "start", "ollama"])
        with self.assertRaises(ValueError):
            pkg.service_command("mask", "ollama")


class HwVram(unittest.TestCase):
    def test_vram_from_sysfs(self):
        root = H.tmpdir()
        d = root / "class/drm/card1/device"
        d.mkdir(parents=True)
        (d / "mem_info_vram_total").write_text("17163091968\n")
        with mock.patch.object(hw, "_run", return_value=None):
            self.assertEqual(hw.detect_vram_bytes(str(root)), 17163091968)

    def test_vram_unknown(self):
        with mock.patch.object(hw, "_run", return_value=None):
            self.assertIsNone(hw.detect_vram_bytes(str(H.tmpdir())))

    def test_vram_nvidia(self):
        with mock.patch.object(hw, "_run", return_value="8192\n"):
            self.assertEqual(hw.detect_vram_bytes(str(H.tmpdir())), 8192 * 1024 * 1024)


class Kcm(unittest.TestCase):
    def test_names_and_installed(self):
        for key, (name, package) in kcm.KCMS.items():
            self.assertTrue(name.startswith("kcm_"), key)
        d = H.tmpdir()
        (d / "kcm_bluetooth.so").write_text("")
        self.assertTrue(kcm.is_installed("kcm_bluetooth", [d]))
        self.assertFalse(kcm.is_installed("kcm_kscreen", [d]))
        self.assertIsNone(kcm.is_installed("kcm_kscreen", [d / "absent"]))

    def test_open_command(self):
        with mock.patch("shutil.which", side_effect=lambda p: "/usr/bin/" + p if p == "systemsettings" else None):
            self.assertEqual(kcm.open_command("kcm_kscreen"), ["systemsettings", "kcm_kscreen"])
        with mock.patch("shutil.which", side_effect=lambda p: "/usr/bin/" + p if p == "kcmshell6" else None):
            self.assertEqual(kcm.open_command("kcm_kscreen"), ["kcmshell6", "kcm_kscreen"])
        with mock.patch("shutil.which", return_value=None):
            self.assertIsNone(kcm.open_command("kcm_kscreen"))
        with self.assertRaises(ValueError):
            kcm.open_command("rm -rf")


class DoctorProgress(unittest.TestCase):
    def test_progress_callback_and_compat(self):
        checks = [("A", ["sh", "-c", "echo ok"]), ("B", ["commande-inexistante-xyz"])]
        seen = []
        with mock.patch.object(doctor, "CHECKS", checks):
            secs, finds = doctor.collect(lambda i, n, s: seen.append((i, n, s.title)))
            secs2, _ = doctor.collect()          # appel historique sans argument
        self.assertEqual(seen, [(1, 2, "A"), (2, 2, "B")])
        self.assertTrue(secs[0].available)
        self.assertFalse(secs[1].available)
        self.assertEqual(len(secs2), 2)


if __name__ == "__main__":
    unittest.main()
