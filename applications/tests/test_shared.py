"""sunflower_ui : jetons, chaînes, file de commandes, ponts partagés."""
import json
import re
import runpy
import unittest
from pathlib import Path
from unittest import mock

from tests import _helpers as H

from sunflower_ui import bridges, i18n, strings_fr, tokens
from sunflower_ui.tasks import ActionQueue, Step, as_step
from sunflower_core import hw, pkg


class Tokens(unittest.TestCase):
    def test_missing_file_falls_back(self):
        t, used = tokens.load([H.tmpdir() / "absent.json"])
        self.assertIsNone(used)
        self.assertEqual(t["colors"]["dark"]["bg"], "#16181D")
        self.assertEqual(t["colors"]["light"]["bg"], "#F7F6F2")
        self.assertEqual(t["colors"]["light"]["accent"], "#F5B700")

    def test_partial_file_is_merged(self):
        f = H.tmpdir() / "t.json"
        f.write_text(json.dumps({"color": {"dark": {"accent": "#123456", "bad": 3}}, "radius": 9}))
        t, used = tokens.load([f])
        self.assertEqual(used, str(f))
        self.assertEqual(t["colors"]["dark"]["accent"], "#123456")
        self.assertEqual(t["colors"]["dark"]["bg"], "#16181D")
        self.assertEqual(t["radius"]["md"], 9)

    def test_repo_tokens_complete(self):
        path = H.APPS.parent / "assets/branding/tokens.json"
        if not path.exists():
            self.skipTest("tokens.json pas encore livré")
        t, _ = tokens.load([path])
        for s in tokens.SCHEMES:
            for k in ("accent", "accent_fg", "bg", "surface", "surface_alt", "text", "text_muted", "border",
                      "success", "warning", "danger", "info"):
                self.assertRegex(t["colors"][s][k], r"^#[0-9A-Fa-f]{6}$", f"{s}.{k}")


class Strings(unittest.TestCase):
    def test_tr_params_and_fallback(self):
        i18n.load("fr")
        self.assertEqual(i18n.tr("unit_gb", "1.5"), "1.5 Go")
        self.assertEqual(i18n.tr("cle_inexistante"), "cle_inexistante")
        i18n.load("xx")                                  # langue absente → français
        self.assertEqual(i18n.tr("common_next"), "Suivant")

    def test_every_key_used_exists(self):
        keys = set(strings_fr.STRINGS)
        for f in H.APPS.glob("*/strings_fr.py"):          # chaînes propres à une application
            keys |= set(runpy.run_path(str(f))["STRINGS"])
        missing = set()
        for f in H.APPS.rglob("*.qml"):
            missing |= {k for k in re.findall(r"\bTr\.([A-Za-z0-9_]+)", f.read_text()) if k not in keys}
        for f in H.APPS.rglob("*.py"):
            if "tests" in f.parts:
                continue
            missing |= {k for k in re.findall(r"\btr\(\s*[f]?\"([a-z0-9_]+)\"", f.read_text()) if k not in keys}
        self.assertEqual(missing, set())

    def test_kcm_keys(self):
        from sunflower_core import kcm
        for key in kcm.KCMS:
            self.assertIn(f"kcm_{key}", strings_fr.STRINGS)
            self.assertIn(f"kcm_{key}_desc", strings_fr.STRINGS)


class Queue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        H.qapp()

    def test_step_from_core_command(self):
        s = as_step(pkg.service_command("start", "ollama"))
        self.assertTrue(s.privileged)
        self.assertEqual(s.text, "pkexec systemctl start ollama")
        self.assertFalse(as_step((["flatpak", "list"], "x")).privileged)

    def test_runs_only_after_confirm_and_streams_log(self):
        q = ActionQueue()
        done = []
        q.propose("Test", [Step(["sh", "-c", "echo bonjour; echo deux"], "écho", False)], done.append)
        self.assertEqual(q.state, "pending")
        self.assertTrue(q.canConfirm)
        H.wait_until(lambda: False, 100)
        self.assertEqual(q.log, "")                      # rien n'est lancé sans confirmation
        q.confirm()
        self.assertTrue(H.wait_until(lambda: q.state in ("done", "failed")))
        self.assertEqual(q.state, "done")
        self.assertIn("bonjour", q.log)
        self.assertEqual(done, [True])

    def test_failure_stops_queue(self):
        q = ActionQueue()
        q.propose("Test", [Step(["sh", "-c", "exit 3"], "échec", False), Step(["sh", "-c", "echo jamais"], "x", False)])
        q.confirm()
        self.assertTrue(H.wait_until(lambda: q.state in ("done", "failed")))
        self.assertEqual(q.state, "failed")
        self.assertNotIn("jamais", q.log)
        self.assertIn("3", q.message)

    def test_missing_program_cannot_confirm(self):
        q = ActionQueue()
        q.propose("Test", [Step(["programme-introuvable-xyz", "a"], "x", True)])
        self.assertFalse(q.canConfirm)
        self.assertIn("programme-introuvable-xyz", q.missingPrograms)
        q.cancel()
        self.assertEqual(q.state, "idle")


class SharedBridges(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        H.qapp()

    def fake_hw(self):
        return hw.Hardware(
            gpus=[hw.GPU("00:02.0", "8086", "46a6", "intel", "Alder Lake-P GT2", "i915", True, True),
                  hw.GPU("01:00.0", "10de", "2520", "nvidia", "GA106M [GeForce RTX 3060 Mobile]", "nvidia", False, False)],
            cpu_model="12th Gen Intel Core i7-12700H", cpu_vendor="intel", cpu_threads=20,
            ram_bytes=32 * 10**9, virtualization="none")

    def test_hardware_snapshot(self):
        d = bridges.hardware_snapshot(self.fake_hw(), vram=6 * 10**9)
        self.assertTrue(d["hybrid"])
        self.assertEqual(len(d["gpus"]), 2)
        self.assertEqual(d["ram"], "32.0 Go")
        self.assertIn("nvidia-open-dkms", d["plan"]["packages"])
        self.assertTrue(all(v["ok"] for v in d["verify"]))

    def test_hardware_snapshot_nothing(self):
        d = bridges.hardware_snapshot(hw.Hardware(), vram=None)
        self.assertFalse(d["detected"])
        self.assertEqual(d["gpus"], [])
        self.assertEqual(d["plan"]["confidence"], "nulle")

    def test_modules_snapshot(self):
        with mock.patch("shutil.which", return_value=None):
            d = bridges.modules_snapshot()
        ids = {m["id"] for m in d["modules"]}
        self.assertIn("gaming", ids)
        self.assertFalse(d["pacman"])
        self.assertTrue(all(m["installed"] == "unknown" for m in d["modules"]))
        self.assertTrue(any(p["id"] == "gaming" for p in d["profiles"]))

    def test_module_sources_flag_aur(self):
        from sunflower_core.modules import Module
        src = bridges.module_sources(Module("x", "X", "d", repo=["a"], flatpak=["org.a.B"], aur=["c"]))
        self.assertEqual([s["kind"] for s in src], ["repo", "flathub", "aur"])
        self.assertIn("non vérifié", src[2]["label"])

    def test_modules_bridge_builds_core_commands(self):
        actions = ActionQueue()
        mb = bridges.ModulesBridge(actions)
        mb.refresh()
        self.assertTrue(H.wait_until(lambda: not mb.loading))
        mb.install("gaming", False)
        self.assertEqual(actions.state, "pending")
        texts = [c["text"] for c in actions.commands]
        self.assertTrue(texts[0].startswith("pkexec pacman -S --needed --noconfirm steam"))
        self.assertFalse(any(c["program"] in ("paru", "yay") for c in actions.commands))

    def test_appearance_commands(self):
        b = bridges.AppearanceBridge()
        cmds = b.build("dark", "left", 48, True, None)
        self.assertEqual(cmds[0], ["plasma-apply-colorscheme", "SunflowerDark"])
        self.assertIn("p.location = 'left';", cmds[2][-1])
        self.assertIn("plasma-apply-colorscheme SunflowerDark", b.commandText("dark", "", 0, None, None))
        self.assertIn("taille", b.commandText("", "", 500, None, None))

    def test_current_plasma_theme(self):
        d = H.tmpdir()
        (d / "kdeglobals").write_text("[General]\nColorScheme=SunflowerHighContrast\n")
        self.assertEqual(bridges.current_plasma_theme(str(d)), "high-contrast")
        self.assertIsNone(bridges.current_plasma_theme(str(H.tmpdir())))


if __name__ == "__main__":
    unittest.main()
