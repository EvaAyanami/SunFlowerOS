"""Lance le vrai sunflower-installer avec des commandes système factices."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "iso/airootfs/usr/local/bin/sunflower-installer"
STUBS = ["sudo", "kdialog", "qdbus6", "nm-online", "inxi", "pkexec-wrapper"]


class LauncherTest(unittest.TestCase):
    def run_launcher(self, failing: str = "") -> tuple[int, str]:
        """Renvoie (code, commandes appelées) ; toute commande contenant `failing` échoue."""
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "run/archiso").mkdir(parents=True)
            (root / "bin").mkdir()
            (root / "pacman.conf").write_text("[sunflower]\n")
            (root / "branding.desc").touch()
            for name in STUBS:
                stub = root / "bin" / name
                stub.write_text('#!/bin/sh\necho "${0##*/} $*" >> "$CALLS"\n'
                                'case "${0##*/} $*" in *--progressbar*) echo "svc /Progress";; esac\n'
                                '[ -n "$FAILING" ] || exit 0\n'
                                'case "${0##*/} $*" in kdialog*) ;; *"$FAILING"*) exit 1;; esac\n')
                stub.chmod(0o755)
            script = SCRIPT.read_text(encoding="utf-8")
            for old, new in (("/run/archiso", root / "run/archiso"), ("/etc/pacman.conf", root / "pacman.conf"),
                             ("/usr/share/calamares/branding/sunflower/branding.desc", root / "branding.desc")):
                self.assertIn(old, script)
                script = script.replace(old, str(new))
            env = {**os.environ, "HOME": d, "CALLS": str(root / "calls"), "FAILING": failing,
                   "PATH": f"{root / 'bin'}:{os.environ['PATH']}"}
            r = subprocess.run(["bash", "-c", script], env=env, capture_output=True, timeout=30)
            return r.returncode, (root / "calls").read_text(encoding="utf-8")

    def test_opens_calamares(self):
        code, calls = self.run_launcher()
        self.assertEqual(code, 0, calls)
        self.assertIn("pkexec-wrapper calamares", calls)
        self.assertNotIn("--error", calls)
        self.assertNotIn("rm -rf /etc/pacman.d/gnupg", calls)  # point de montage : échoue toujours

    def test_every_failure_is_shown(self):
        for failing in ("nm-online", "pacman-init", "archlinux-keyring", "--populate", "cachyos-calamares",
                        "sudo cp", "sunflower-calamares-setup", "pkexec-wrapper"):
            with self.subTest(failing):
                code, calls = self.run_launcher(failing)
                self.assertEqual(code, 1)
                self.assertIn("--error", calls)


if __name__ == "__main__":
    unittest.main()
