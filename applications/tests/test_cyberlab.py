"""Cybersecurity Lab : validation des cibles (locales uniquement), données d'entraînement, commandes."""
import hashlib
import sys
import unittest

from tests import _helpers as H

sys.path.insert(0, str(H.APPS / "cybersecurity-lab"))
import cyberlab_bridge as cl  # noqa: E402
from sunflower_ui.tasks import ActionQueue  # noqa: E402


class Targets(unittest.TestCase):
    def test_allowed(self):
        for t, norm in (("127.0.0.1", "127.0.0.1"), ("localhost", "127.0.0.1"), ("192.168.56.10", "192.168.56.10"),
                        ("192.168.56.0/24", "192.168.56.0/24"), ("10.0.2.15", "10.0.2.15"), ("::1", "::1"),
                        ("172.16.5.0/28", "172.16.5.0/28")):
            self.assertEqual(cl.validate_target(t), (norm, ""), t)

    def test_refused(self):
        for t, err in (("8.8.8.8", "public"), ("1.1.1.0/24", "public"), ("172.32.0.1", "public"),
                       ("10.0.0.0/16", "size"), ("example.org", "format"), ("-sS", "format"),
                       ("127.0.0.1 8.8.8.8", "format"), ("127.0.0.1,8.8.8.8", "format"), ("", "format"),
                       ("2001:db8::1", "public")):
            self.assertEqual(cl.validate_target(t), ("", f"cyber_err_target_{err}"), t)


class Labs(unittest.TestCase):
    def test_training_data(self):
        d = H.tmpdir()
        info = cl.make_hash_training(d)
        words = set((d / "john/wordlist.txt").read_text().split())
        lines = (d / "john/hashes.txt").read_text().splitlines()
        self.assertEqual(len(lines), info["count"])
        md5s = {hashlib.md5(w.encode()).hexdigest() for w in words}
        self.assertTrue(all(l.split(":")[1] in md5s for l in lines))      # toutes cassables avec la liste fournie
        s = cl.make_samples(d)
        data = (d / "samples/echantillon.bin").read_bytes()
        self.assertIn(b"PK\x03\x04", data)                                # ZIP incrusté pour binwalk
        self.assertIn(cl.MARKER, (d / "samples/marque.txt").read_text())
        self.assertNotIn(cl.MARKER, (d / "samples/propre.txt").read_text())
        self.assertTrue(s["binary"].endswith("echantillon.bin"))

    def test_commands(self):
        d = H.tmpdir()
        self.assertEqual(cl.commands("nmap", d, "localhost")[0][0], ["nmap", "-sT", "-Pn", "--top-ports", "100", "-T3", "127.0.0.1"])
        with self.assertRaises(ValueError):
            cl.commands("nmap", d, "8.8.8.8")
        j = cl.commands("john", d)
        self.assertIn(f"--pot={d / 'john/lab.pot'}", j[0][0])               # pot isolé de ~/.john
        self.assertEqual(cl.commands("yara", d)[0][0][:3], ["yara", "-s", "-r"])
        with self.assertRaises(ValueError):
            cl.commands("file", d, path=str(d / "absent"))
        f = d / "x.bin"; f.write_bytes(b"\0")
        self.assertEqual(cl.commands("binwalk", d, path=str(f))[0][0], ["binwalk", str(f)])

    def test_bridge_requires_ack_and_never_privileged(self):
        H.qapp()
        q = ActionQueue()
        d = H.tmpdir()
        b = cl.CyberLabBridge(q, directory=d, ack_file=d / "ack.json")
        b.run("nmap", "127.0.0.1", "", "")
        self.assertEqual(q.state, "idle")                                 # refusé sans acceptation des règles
        b.acknowledged = True
        self.assertTrue(cl.CyberLabBridge(q, directory=d, ack_file=d / "ack.json").acknowledged)
        b.run("nmap", "8.8.8.8", "", "")
        self.assertEqual(q.state, "idle")
        b.run("yara", "", "", "rule t { condition: true }")
        self.assertEqual(q.state, "pending")
        self.assertFalse(q.hasPrivileged)
        self.assertIn("condition: true", (d / "rule.yar").read_text())


class Modules(unittest.TestCase):
    def test_filtered_to_lab_modules(self):
        H.qapp()
        m = cl.CyberModules(ActionQueue())
        m.refresh()
        self.assertTrue(H.wait_until(lambda: not m.loading))
        self.assertEqual(sorted(x["id"] for x in m.items), ["cybersecurity", "network-tools"])
        self.assertEqual(m.profiles, [])


if __name__ == "__main__":
    unittest.main()
