import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sunflower_core import ai, appearance, doctor, drivers, hw, modules, pkg  # noqa: E402

FIX = Path(__file__).parent / "fixtures"


def hw_from(name, ram_gb=16):
    h = hw.Hardware(gpus=hw.parse_lspci_mm((FIX / name).read_text()), ram_bytes=int(ram_gb * 2**30))
    return h


class TestHardware(unittest.TestCase):
    def test_hybrid_intel_nvidia(self):
        h = hw_from("lspci_hybrid_intel_nvidia.txt")
        self.assertEqual([g.vendor for g in h.gpus], ["intel", "nvidia"])  # host bridge ignored
        self.assertEqual(h.gpus[0].driver, "i915")
        self.assertTrue(h.gpus[0].integrated)
        self.assertFalse(h.gpus[1].integrated)
        self.assertTrue(h.hybrid)

    def test_amd_apu_plus_dgpu(self):
        h = hw_from("lspci_amd_apu_dgpu.txt")
        self.assertEqual([g.integrated for g in h.gpus], [False, True])
        self.assertTrue(h.hybrid)

    def test_vm(self):
        h = hw_from("lspci_qemu.txt")
        self.assertTrue(h.gpus[0].is_virtual)
        self.assertFalse(h.hybrid)

    def test_sysfs(self):
        with tempfile.TemporaryDirectory() as d:
            dev = Path(d, "bus/pci/devices/0000:01:00.0"); dev.mkdir(parents=True)
            (dev / "class").write_text("0x030000\n"); (dev / "vendor").write_text("0x10de\n")
            (dev / "device").write_text("0x2684\n"); (dev / "boot_vga").write_text("1\n")
            other = Path(d, "bus/pci/devices/0000:00:1f.3"); other.mkdir()
            (other / "class").write_text("0x040300\n")
            gpus = hw.detect_gpus_sysfs(d)
            self.assertEqual(len(gpus), 1)
            self.assertEqual((gpus[0].vendor, gpus[0].slot, gpus[0].boot_vga), ("nvidia", "01:00.0", True))

    def test_garbage_input(self):
        self.assertEqual(hw.parse_lspci_mm('broken "line\n\n'), [])


class TestDrivers(unittest.TestCase):
    def test_hybrid_plan(self):
        p = drivers.plan(hw_from("lspci_hybrid_intel_nvidia.txt"))
        self.assertIn("nvidia-open-dkms", p.packages)
        self.assertIn("nvidia-prime", p.packages)
        self.assertIn("vulkan-intel", p.packages)
        self.assertIn("hybride", p.summary)

    def test_pre_turing_not_open(self):
        p = drivers.plan(hw_from("lspci_gtx1060.txt"))
        self.assertNotIn("nvidia-open-dkms", p.packages)
        self.assertEqual(p.confidence, "moyenne")

    def test_vm_plan(self):
        self.assertIn("virtuelle", drivers.plan(hw_from("lspci_qemu.txt")).summary)

    def test_no_gpu(self):
        self.assertEqual(drivers.plan(hw.Hardware()).confidence, "nulle")

    def test_verify(self):
        res = drivers.verify(hw_from("lspci_gtx1060.txt"))
        self.assertTrue(res[0][1])  # nouveau est un pilote valide


class TestModules(unittest.TestCase):
    def setUp(self):
        self.mods = modules.load_all()
        self.profiles = modules.load_profiles()

    def test_profiles_reference_existing_modules(self):
        for p in self.profiles.values():
            for m in p.modules:
                self.assertIn(m, self.mods, f"profil {p.id} → module inconnu {m}")

    def test_all_profiles_include_required(self):
        req = [m.id for m in self.mods.values() if m.required]
        for p in self.profiles.values():
            for r in req:
                self.assertIn(r, p.modules)

    def test_package_names_valid(self):
        for m in self.mods.values():
            pkg._check(m.repo + m.flatpak + m.aur + sum(m.variants.values(), []))

    def test_required_not_removable(self):
        with self.assertRaises(ValueError):
            pkg.remove_commands(self.mods["base-desktop"])


class TestPkg(unittest.TestCase):
    def test_ai_variant_and_privileges(self):
        m = modules.load_all()["ai-local"]
        cmds = pkg.install_commands(m, {"nvidia"})
        self.assertIn("ollama-cuda", cmds[0].argv)
        self.assertEqual(cmds[0].argv[0], "pkexec")
        self.assertTrue(any("enable" in c.argv for c in cmds))
        self.assertIn("ollama-vulkan", pkg.install_commands(m, {"intel"})[0].argv)

    def test_aur_opt_in(self):
        m = modules.load_all()["cybersecurity"]
        self.assertFalse(any("burpsuite" in c.argv for c in pkg.install_commands(m)))
        self.assertTrue(any("burpsuite" in c.argv for c in pkg.install_commands(m, include_aur=True)))

    def test_injection_rejected(self):
        bad = modules.Module("x", "x", "x", repo=["--overwrite=*"])
        with self.assertRaises(ValueError):
            pkg.install_commands(bad)

    def test_parse_si(self):
        info = pkg.parse_pacman_si("Dépôt          : extra\nNom            : vlc\nDescription    : Lecteur\n  multimédia\n")
        self.assertEqual(info["Dépôt"], "extra")
        self.assertEqual(info["Description"], "Lecteur multimédia")
        self.assertIn("NON vérifié", pkg.source_label("aur"))


class TestAI(unittest.TestCase):
    def test_estimate_monotonic(self):
        sizes = [ai.estimate_bytes(m) for m in ai.CATALOG]
        self.assertEqual(sizes, sorted(sizes))
        self.assertGreater(ai.estimate_bytes(ai.CATALOG[1], "q8_0"), ai.estimate_bytes(ai.CATALOG[1]))

    def test_targets(self):
        h = hw.Hardware(ram_bytes=32 * 2**30)
        rec = {r.model.tag: r.target for r in ai.recommend(h, vram_bytes=8 * 10**9)}
        self.assertEqual(rec["qwen2.5:7b"], "GPU")
        self.assertEqual(rec["qwen2.5:14b"], "CPU")
        self.assertEqual(rec["llama3.3:70b"], "trop gros")


class TestDoctor(unittest.TestCase):
    def test_rules_probable_only(self):
        f = doctor.analyse("foo\n[  3.1] i915 0000:00:02.0: Direct firmware load for i915/adlp_dmc.bin failed with error -2\n")
        self.assertEqual(f[0].title, "Firmware manquant")
        self.assertIn("adlp_dmc", f[0].evidence)
        self.assertEqual(doctor.analyse("tout va bien"), [])

    def test_missing_command_honest(self):
        s = doctor.run_check("x", ["commande-qui-nexiste-pas"])
        self.assertFalse(s.available)

    def test_secret_masking(self):
        s = doctor.run_check("x", ["echo", "OPENAI_API_KEY=sk-123"])
        self.assertNotIn("sk-123", s.output)


class TestAppearance(unittest.TestCase):
    def test_commands(self):
        cmds = appearance.commands(theme="dark", dock_edge="left", dock_size=56, reduce_motion=True)
        self.assertEqual(cmds[0], ["plasma-apply-colorscheme", "SunflowerDark"])
        self.assertEqual(cmds[1][-1], "kvantum-dark")
        self.assertIn("p.location = 'left';", cmds[2][-1])
        self.assertTrue(any("AnimationDurationFactor" in c for c in cmds))
        self.assertIn("__aurorae__svg__Sunflower-Dark", cmds[-2])

    def test_validation(self):
        for kw in ({"theme": "pink"}, {"dock_edge": "top"}, {"dock_size": 9}, {"accent": "red"}):
            with self.assertRaises(ValueError):
                appearance.commands(**kw)


class TestUpdate(unittest.TestCase):
    def test_commands(self):
        from sunflower_core import update
        sys_cmd = update.commands(gui=True)[0]
        self.assertEqual(sys_cmd.argv, ["pkexec", update.HELPER, "--noconfirm"])
        self.assertNotIn("--noconfirm", update.commands(gui=False)[0].argv)

    def test_reboot_required(self):
        import tempfile, os
        from sunflower_core import update
        with tempfile.TemporaryDirectory() as d:
            os.mkdir(os.path.join(d, "6.18.1-cachyos"))
            self.assertFalse(update.reboot_required("6.18.1-cachyos", d))
            self.assertTrue(update.reboot_required("6.17.0-cachyos", d))


class TestGuard(unittest.TestCase):
    def test_status_and_command(self):
        from sunflower_core import guard
        self.assertEqual(guard.parse_status("encrypted=yes\nguard=on\nmax=7\n"),
                         {"encrypted": True, "enabled": True, "max": 7})
        self.assertEqual(guard.parse_status("encrypted=no\nguard=off\n"),
                         {"encrypted": False, "enabled": False, "max": 5})
        self.assertEqual(guard.command(True, 5).argv[-2:], ["enable", "5"])
        self.assertEqual(guard.command(False).argv[-1], "disable")
        with self.assertRaises(ValueError):
            guard.command(True, 1)


if __name__ == "__main__":
    unittest.main()
