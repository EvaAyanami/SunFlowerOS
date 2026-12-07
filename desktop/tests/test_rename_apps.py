import importlib.machinery
import importlib.util
import tempfile
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "bin" / "sunflower-rename-apps"
loader = importlib.machinery.SourceFileLoader("rename_apps", str(PATH))
mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("rename_apps", loader))
loader.exec_module(mod)

SRC = """[Desktop Entry]
Name=Dolphin
Name[fr]=Dolphin
Exec=dolphin %u
Keywords=files;
[Desktop Action new]
Name=New Window
"""


class RenameTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.src, self.dest = Path(self.tmp.name, "src"), Path(self.tmp.name, "dest")
        self.src.mkdir()
        (self.src / "org.kde.dolphin.desktop").write_text(SRC)
        self.out = self.dest / "org.kde.dolphin.desktop"

    def test_renames_only_the_entry(self):
        mod.main(self.src, self.dest)
        mod.main(self.src, self.dest)
        t = self.out.read_text()
        self.assertIn("Name=Files\nName[fr]=Fichiers\n", t)
        self.assertEqual(t.count("Name="), 2)            # l'action « New Window » est gardée
        self.assertIn("Name=New Window", t)
        self.assertIn("Exec=dolphin %u", t)
        self.assertIn("Keywords=files;Dolphin;", t)

    def test_settings_icon_and_hidden_app(self):
        (self.src / "systemsettings.desktop").write_text("[Desktop Entry]\nName=S\nIcon=preferences-system\nExec=s\n")
        (self.src / "kvantummanager.desktop").write_text("[Desktop Entry]\nName=K\nExec=k\n")
        mod.main(self.src, self.dest)
        self.assertIn("\nIcon=systemsettings\n", (self.dest / "systemsettings.desktop").read_text())
        self.assertIn("\nNoDisplay=true\n", (self.dest / "kvantummanager.desktop").read_text())
        self.assertNotIn("NoDisplay", self.out.read_text())

    def test_removed_app_and_admin_file(self):
        mod.main(self.src, self.dest)
        (self.src / "org.kde.dolphin.desktop").unlink()
        mod.main(self.src, self.dest)
        self.assertFalse(self.out.exists())
        self.out.write_text("[Desktop Entry]\nName=Perso\n")
        mod.main(self.src, self.dest)
        self.assertIn("Perso", self.out.read_text())


if __name__ == "__main__":
    unittest.main()
