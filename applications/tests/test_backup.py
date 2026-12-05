"""Centre de sauvegarde : restic snapshots --json, commandes (vérification obligatoire), mot de passe."""
import os
import stat
import sys
import unittest

from tests import _helpers as H

sys.path.insert(0, str(H.APPS / "backup-center"))
import backup_bridge as bb  # noqa: E402

SNAPSHOTS_JSON = """[{"time":"2026-11-28T09:02:11.20391+01:00","tree":"9d1f0c","paths":["/home/lei/Documents","/home/lei/Images"],"hostname":"sunflower","username":"lei","uid":1000,"gid":1000,"id":"1a2b3c4d5e6f708192a3b4c5d6e7f8091a2b3c4d5e6f708192a3b4c5d6e7f809","short_id":"1a2b3c4d","program_version":"restic 0.17.3"},
{"time":"2026-12-01T21:14:03.512903418+01:00","parent":"1a2b3c4d5e6f708192a3b4c5d6e7f8091a2b3c4d5e6f708192a3b4c5d6e7f809","tree":"77aa01","paths":["/home/lei/Documents"],"hostname":"sunflower","username":"lei","id":"4b1c7e2fa1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c","short_id":"4b1c7e2f","program_version":"restic 0.17.3"}]"""


class FakeSecrets:
    available = False

    def get(self, repo):
        return ""

    def delete(self, repo):
        pass


class BackupLogic(unittest.TestCase):
    def test_parse_snapshots_newest_first(self):
        s = bb.parse_snapshots(SNAPSHOTS_JSON)
        self.assertEqual([x["id"] for x in s], ["4b1c7e2f", "1a2b3c4d"])
        self.assertEqual(s[0]["time"], "2026-12-01 21:14")
        self.assertEqual(s[1]["paths"], "/home/lei/Documents, /home/lei/Images")
        self.assertEqual(bb.parse_snapshots("[]"), [])

    def test_backup_always_followed_by_check(self):
        cmds = bb.backup_commands("/mnt/usb/restic", "/run/user/1000/pw", ["/home/lei/Documents"])
        self.assertEqual(len(cmds), 2)
        self.assertIn("backup", cmds[0][0])
        self.assertEqual(cmds[1][0][-1], "check")
        self.assertIn("--password-file", cmds[0][0])
        for bad in ([], ["relatif/dossier"]):
            with self.assertRaises(ValueError):
                bb.backup_commands("/mnt/usb/restic", "/pw", bad)
        with self.assertRaises(ValueError):
            bb.backup_commands("relatif", "/pw", ["/home"])

    def test_restore_verifies(self):
        argv, _ = bb.restore_command("/r", "/pw", "4b1c7e2f", "/home/lei/restaure")
        self.assertEqual(argv[-1], "--verify")
        for snap in ("latest;rm", "--target", "xyz"):
            with self.assertRaises(ValueError):
                bb.restore_command("/r", "/pw", snap, "/tmp")

    def test_config_roundtrip(self):
        p = H.tmpdir() / "backup.json"
        bb.save_config({"repo": "/mnt/usb/restic", "sources": ["/home/lei/Documents"]}, p)
        self.assertEqual(bb.load_config(p), {"repo": "/mnt/usb/restic", "sources": ["/home/lei/Documents"]})
        self.assertEqual(bb.load_config(H.tmpdir() / "absent.json"), {"repo": "", "sources": []})


class BackupBridgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        H.qapp()

    def test_password_file_private_and_removed(self):
        from sunflower_ui.tasks import ActionQueue
        q = ActionQueue()
        b = bb.BackupBridge(q, cfg_path=H.tmpdir() / "b.json", secrets=FakeSecrets())
        b.setRepo(str(H.tmpdir()))
        self.assertNotEqual(b.initRepo(), "")                     # pas de mot de passe → refus
        self.assertEqual(q.state, "idle")
        self.assertNotEqual(b.setPassword("s3cret", True), "")    # trousseau absent → refus explicite
        self.assertEqual(b.setPassword("s3cret", False), "")
        self.assertEqual(b.initRepo(), "")
        self.assertEqual(q.state, "pending")
        pwfile = b._pwfile
        self.assertEqual(stat.S_IMODE(os.stat(pwfile).st_mode), 0o600)
        self.assertNotIn("s3cret", " ".join(c["text"] for c in q.commands))
        q.cancel()
        self.assertFalse(os.path.exists(pwfile))


if __name__ == "__main__":
    unittest.main()
