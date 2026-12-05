"""sunflower-calamares-setup : un seul bureau installable (celui de Sunflower OS)."""
import importlib.machinery
import importlib.util
import tempfile
import unittest
from pathlib import Path

_loader = importlib.machinery.SourceFileLoader(
    "setup_mod", str(Path(__file__).resolve().parents[1] / "calamares" / "sunflower-calamares-setup"))
_spec = importlib.util.spec_from_loader("setup_mod", _loader)
S = importlib.util.module_from_spec(_spec)
_loader.exec_module(S)

SETTINGS = """instances:
- id: online
  module: packages
  config: packages_online.conf
sequence:
- show:
  - welcome@online
  - partition
  - packagechooser@desktop
  - netinstall
  - users
  - summary
- exec:
  - shellprocess@before-online
  - pacstrap
branding: cachyos
"""
CHOOSER = """items:
    - id: ""
    - id: KDE-Desktop
    - id: GNOME-Desktop
    - id: Hyprland
"""
GROUPS = """- name: "CachyOS required (hidden)"
  hidden: true
  selected: true
- name: "KDE-Desktop"
  hidden: false
  selected: false
  packages:
    - plasma-desktop
- name: "GNOME-Desktop"
  hidden: false
  selected: false
- name: "Hyprland"
  hidden: false
  selected: false
- name: "Printing-Support"
  hidden: false
  selected: false
"""


class DesktopLock(unittest.TestCase):
    def test_only_sunflower_desktop(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "src").mkdir()
            (d / "src" / "packagechooser_desktop.conf").write_text(CHOOSER)
            (d / "src" / "netinstall.yaml").write_text(GROUPS)
            (d / "settings.conf").write_text(SETTINGS)
            S.MODULE_DIRS = (str(d / "src"),)
            self.assertEqual(S.main(["x", str(d / "settings.conf")]), 0)
            self.assertEqual(S.main(["x", str(d / "settings.conf")]), 0)  # idempotent
            show = (d / "settings.conf").read_text().split("- exec:")[0]
            self.assertNotIn("packagechooser@desktop", show)
            groups = (d / "modules" / "netinstall-cachyos-locked.yaml").read_text()
            self.assertNotIn("GNOME", groups)
            self.assertNotIn("Hyprland", groups)
            self.assertIn("Printing-Support", groups)
            self.assertNotIn("CachyOS", groups)
            kde = groups.split('- name: "KDE-Desktop"')[1].split("- name:")[0]
            self.assertIn("  hidden: true", kde)
            self.assertIn("  selected: true", kde)
            self.assertIn("netinstall-cachyos-locked.yaml", (d / "modules" / "netinstall.conf").read_text())
            self.assertIn("plymouth_theme: sunflower", (d / "modules" / "plymouthcfg.conf").read_text())

    def test_missing_kde_group_refuses(self):
        with self.assertRaises(S.SetupError):
            S.lock_groups('- name: "Printing-Support"\n  hidden: false\n', {"KDE-Desktop", "GNOME-Desktop"})


if __name__ == "__main__":
    unittest.main()
