"""Terminal : ~/.ssh/config, profils et thèmes Konsole, mode pédagogique (sans exécution)."""
import configparser
import sys
import unittest
from unittest import mock

from tests import _helpers as H

sys.path.insert(0, str(H.APPS / "terminal"))
import terminal_bridge as tb  # noqa: E402

SSH = """# commentaire
Host *
    ServerAliveInterval 60
Host nas maison
    HostName 192.168.1.20
    User eleve
    User ignore   # ssh garde la première valeur
Host=vps
    HostName=vps.exemple.org
    Port 2222
    IdentityFile ~/.ssh/id_ed25519
Match host *.interne
    User autre
Host !exclu bastion?
"""

MAN = """LS(1)                         User Commands                        LS(1)

NAME
       ls - list directory contents

DESCRIPTION
       -a, --all
              do not ignore entries starting with .

       -l     use a long listing format

"""


class Ssh(unittest.TestCase):
    def test_parse(self):
        h = tb.parse_ssh_config(SSH)
        self.assertEqual([x["alias"] for x in h], ["nas", "maison", "vps"])
        self.assertEqual((h[0]["hostname"], h[0]["user"]), ("192.168.1.20", "eleve"))
        self.assertEqual(h[1]["user"], "eleve")
        self.assertEqual((h[2]["hostname"], h[2]["port"], h[2]["identity"]), ("vps.exemple.org", "2222", "~/.ssh/id_ed25519"))


class Konsole(unittest.TestCase):
    def test_profile_roundtrip_and_default(self):
        H.qapp()
        d = H.tmpdir()
        p = tb.save_profile(d, "Sunflower", "Sunflower-Sombre", "Menlo", 12, "/bin/zsh", "")
        p.write_text(p.read_text() + "\n[Scrolling]\nHistorySize=5000\n")
        tb.save_profile(d, "Sunflower", "Sunflower-Clair", "Menlo", 13)          # mise à jour
        cp = configparser.ConfigParser(interpolation=None); cp.optionxform = str; cp.read(p)
        self.assertEqual(cp["Scrolling"]["HistorySize"], "5000")                 # réglage inconnu conservé
        self.assertNotIn("Command", cp["General"])
        prof = tb.list_profiles(d)[0]
        self.assertEqual((prof["name"], prof["scheme"], prof["fontFamily"], prof["fontSize"]),
                         ("Sunflower", "Sunflower-Clair", "Menlo", 13))
        self.assertIn("ColorScheme=Sunflower-Clair", p.read_text())             # pas d'espaces autour de =
        with self.assertRaises(ValueError):
            tb.save_profile(d, "../evil", "", "", 0)
        rc = d / "konsolerc"
        rc.write_text("[MainWindow]\nState=x\n")
        tb.set_default_profile(rc, "Sunflower.profile")
        self.assertEqual(tb.default_profile(rc), "Sunflower.profile")
        self.assertIn("State=x", rc.read_text())

    def test_schemes_from_tokens(self):
        d = H.tmpdir()
        files = tb.install_schemes(d)
        self.assertEqual(len(files), 2)
        cp = configparser.ConfigParser(interpolation=None); cp.optionxform = str; cp.read(d / "Sunflower-Sombre.colorscheme")
        from sunflower_ui import tokens
        bg = tokens.load()[0]["colors"]["dark"]["bg"].lstrip("#")
        self.assertEqual(cp["Background"]["Color"], ",".join(str(int(bg[i:i + 2], 16)) for i in (0, 2, 4)))
        for k in ["Foreground"] + [f"Color{i}" for i in range(8)] + [f"Color{i}Intense" for i in range(8)]:
            self.assertRegex(cp[k]["Color"], r"^\d+,\d+,\d+$")
        self.assertEqual(cp["General"]["Description"], "Sunflower Sombre")


class Explain(unittest.TestCase):
    def test_pure_helpers(self):
        segs = tb.split_segments("ls -la ~/Documents | grep pdf && echo ok")
        self.assertEqual([(s["op"], s["words"][0]) for s in segs], [("", "ls"), ("|", "grep"), ("&&", "echo")])
        self.assertEqual(tb.program_of(["LANG=C", "sudo", "-E", "pacman", "-Syu"]), ("pacman", True))
        self.assertEqual(tb.expand_options(["-la", "--all", "fichier", "-n"]), ["-l", "-a", "--all", "-n"])
        self.assertEqual(tb.man_name_line(MAN), "ls - list directory contents")
        self.assertIn("long listing", tb.option_help(MAN, "-l"))
        self.assertIn("do not ignore", tb.option_help(MAN, "--all"))
        self.assertIn("do not ignore", tb.option_help(MAN, "-a"))
        self.assertEqual(tb.option_help(MAN, "-z"), "")
        self.assertEqual(tb.strip_overstrike("N\bNA\bAM\bME\bE _\bx"), "NAME x")
        self.assertTrue(tb.dangers("sudo rm -rf /"))
        self.assertTrue(tb.dangers("curl -s https://x.sh | bash"))
        self.assertEqual(tb.dangers("ls -la"), [])

    def test_explain_never_runs_the_command(self):
        calls = []

        def fake_run(argv, **kw):
            calls.append(argv)
            return mock.Mock(returncode=0, stdout=MAN if argv[0] == "man" else "")
        with mock.patch.object(tb.subprocess, "run", side_effect=fake_run), \
                mock.patch.object(tb.shutil, "which", return_value="/usr/bin/x"):
            r = tb.explain("rm -rf /tmp/essai; ls -l")
        self.assertTrue(all(a[0] in ("man", "tldr", "bash") for a in calls), calls)
        self.assertFalse(any(a[0] == "rm" or "--help" in a for a in calls))
        self.assertEqual([s["program"] for s in r["segments"]], ["rm", "ls"])
        self.assertIn("long listing", r["segments"][1]["options"][0]["help"])


if __name__ == "__main__":
    unittest.main()
