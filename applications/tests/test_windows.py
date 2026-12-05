"""Centre Windows : préfixes Wine, commandes wine / winetricks."""
import sys
import unittest

from tests import _helpers as H

sys.path.insert(0, str(H.APPS / "windows-center"))
import windows_bridge as wb  # noqa: E402

SYSTEM_REG = """WINE REGISTRY Version 2
;; All keys relative to \\\\Machine

#arch=win64

[Software\\\\Classes] 1733212800
"""


class WindowsLogic(unittest.TestCase):
    def test_prefixes(self):
        home, root = H.tmpdir(), H.tmpdir()
        (home / ".wine").mkdir()
        (home / ".wine" / "system.reg").write_text(SYSTEM_REG)
        (root / "office").mkdir()
        (root / "jeu").mkdir()
        (root / "jeu" / "system.reg").write_text(SYSTEM_REG.replace("win64", "win32"))
        (root / "fichier.txt").write_text("x")
        ps = wb.list_prefixes(home, root)
        self.assertEqual([(p["name"], p["arch"], p["initialized"]) for p in ps],
                         [("~/.wine", "win64", True), ("jeu", "win32", True), ("office", "", False)])
        self.assertEqual(wb.list_prefixes(H.tmpdir(), H.tmpdir() / "absent"), [])

    def test_commands(self):
        self.assertEqual(wb.run_argv("/p", "/d/Setup.EXE"), ["env", "WINEPREFIX=/p", "wine", "/d/Setup.EXE"])
        self.assertEqual(wb.run_argv("/p", "/d/a.msi")[2:5], ["wine", "msiexec", "/i"])
        with self.assertRaises(ValueError):
            wb.run_argv("/p", "/d/script.sh")
        self.assertEqual(wb.winetricks_argv("/p", " vcrun2022  corefonts "),
                         ["env", "WINEPREFIX=/p", "winetricks", "-q", "vcrun2022", "corefonts"])
        for bad in ("", "--force", "a;b", "VCRUN"):
            with self.assertRaises(ValueError):
                wb.winetricks_argv("/p", bad)
        self.assertTrue(wb.NAME_RE.match("office2010"))
        self.assertFalse(wb.NAME_RE.match("../x"))
        self.assertFalse(wb.NAME_RE.match(".cache"))


if __name__ == "__main__":
    unittest.main()
