"""Centre de jeu : powerprofilesctl list, gamemoded -s, bascule MangoHud (environment.d)."""
import sys
import unittest

from tests import _helpers as H

sys.path.insert(0, str(H.APPS / "gaming-center"))
import gaming_bridge as gb  # noqa: E402

PPD_LIST = """  performance:
    CpuDriver:\tamd_pstate
    PlatformDriver:\tplatform_profile
    Degraded:   no

* balanced:
    CpuDriver:\tamd_pstate
    PlatformDriver:\tplatform_profile

  power-saver:
    CpuDriver:\tamd_pstate
    PlatformDriver:\tplatform_profile
"""

PPD_NO_PERF = """* balanced:
    CpuDriver:\tintel_pstate
    PlatformDriver:\tplaceholder

  power-saver:
    CpuDriver:\tintel_pstate
    PlatformDriver:\tplaceholder
"""


class GamingLogic(unittest.TestCase):
    def test_ppd(self):
        self.assertEqual(gb.parse_ppd_list(PPD_LIST), ("balanced", ["power-saver", "balanced", "performance"]))
        self.assertEqual(gb.parse_ppd_list(PPD_NO_PERF), ("balanced", ["power-saver", "balanced"]))

    def test_gamemode(self):
        self.assertEqual(gb.parse_gamemode_status("gamemode is active\n"), "active")
        self.assertEqual(gb.parse_gamemode_status("gamemode is inactive\n"), "inactive")
        self.assertEqual(gb.parse_gamemode_status(""), "")

    def test_mangohud_toggle(self):
        H.qapp()
        b = gb.GamingBridge()
        f = gb.mangohud_env_file()
        self.assertTrue(str(f).startswith(H._TMP))                # jamais la vraie config
        self.assertEqual(b.setMangohudGlobal(True), "")
        self.assertIn("MANGOHUD=1", f.read_text())
        self.assertEqual(b.setMangohudGlobal(False), "")
        self.assertFalse(f.exists())


if __name__ == "__main__":
    unittest.main()
