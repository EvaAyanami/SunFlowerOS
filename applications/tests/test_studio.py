"""Project Studio : détection, commandes explicites, git status, résumé local, création via aperçu."""
import shutil
import subprocess
import sys
import unittest

from tests import _helpers as H

sys.path[:0] = [str(H.APPS / "project-studio"), str(H.APPS / "ai-center")]
import studio_bridge as sb  # noqa: E402
from sunflower_ui.tasks import ActionQueue  # noqa: E402


class Logic(unittest.TestCase):
    def test_detect_and_commands(self):
        d = H.tmpdir()
        (d / "Cargo.toml").write_text("[package]\n")
        (d / "Makefile").write_text("all:\n")
        self.assertEqual(sb.detect_kinds(d), ["rust", "make"])
        cmds = sb.project_commands(d, "rust")
        self.assertEqual(cmds[0]["argv"], ["cargo", "build", "--manifest-path", f"{d}/Cargo.toml"])
        for k in ("rust", "python", "node", "meson", "cmake", "go", "make"):    # projet toujours désigné explicitement
            for c in sb.project_commands(d, k):
                self.assertIn(str(d), c["text"], k)
        (d / ".venv/bin").mkdir(parents=True)
        (d / ".venv/bin/python").write_text("")
        self.assertEqual(sb.project_commands(d, "python")[1]["argv"][0], str(d / ".venv/bin/python"))

    def test_validate_and_templates(self):
        d = H.tmpdir()
        self.assertEqual(sb.validate_new(str(d), "-rf"), "studio_err_name")
        self.assertEqual(sb.validate_new(str(d), "../x"), "studio_err_name")
        self.assertEqual(sb.validate_new(str(d / "nope"), "ok"), "studio_err_parent")
        (d / "pris").mkdir()
        self.assertEqual(sb.validate_new(str(d), "pris"), "studio_err_exists")
        self.assertEqual(sb.validate_new(str(d), "meteo-cli"), "")
        self.assertEqual(sb.template_commands("rust", str(d), "x")[0][0], ["cargo", "new", str(d / "x")])
        self.assertIn(["python3", "-m", "venv", f"{d / 'x'}/.venv"], [a for a, _ in sb.template_commands("python", str(d), "x")])
        with self.assertRaises(ValueError):
            sb.template_commands("cobol", str(d), "x")

    def test_parse_git_status(self):
        st = sb.parse_git_status("## main...origin/main [ahead 2, behind 1]\n M README.md\n?? notes.txt\n"
                                 "R  old.py -> new.py\n")
        self.assertEqual((st["branch"], st["ahead"], st["behind"]), ("main", 2, 1))
        self.assertEqual([f["path"] for f in st["files"]], ["README.md", "notes.txt", "new.py"])
        self.assertEqual(sb.parse_git_status("## No commits yet on dev\n")["branch"], "dev")

    def test_summarize_skips_noise(self):
        d = H.tmpdir()
        (d / "src").mkdir(); (d / "node_modules/x").mkdir(parents=True)
        (d / "src/a.py").write_text("x"); (d / "src/b.rs").write_text("y"); (d / "node_modules/x/c.js").write_text("z")
        (d / "README.md").write_text("# Titre\n")
        s = sb.summarize(d)
        self.assertEqual(s["files"], 3)
        self.assertEqual({l["name"] for l in s["languages"]}, {"Python", "Rust", "Markdown"})
        self.assertEqual(s["readmeName"], "README.md")
        msg = sb.explain_messages("p", s)[0]["content"]
        self.assertIn("# Titre", msg)
        self.assertNotIn("a.py", msg)                                    # ni code ni fichiers profonds envoyés


class Bridge(unittest.TestCase):
    def test_create_goes_through_preview(self):
        H.qapp()
        q = ActionQueue()
        b = sb.StudioBridge(q, recent_file=H.tmpdir() / "studio.json")
        d = H.tmpdir()
        b.create("python", str(d), "demo")
        self.assertEqual(q.state, "pending")                         # rien n'a tourné avant confirmation
        self.assertFalse((d / "demo").exists())
        self.assertEqual(q.commands[0]["text"], f"mkdir -p {d / 'demo'}")

    @unittest.skipUnless(shutil.which("git"), "git absent")
    def test_git_refresh_and_recent(self):
        H.qapp()
        d = H.tmpdir()
        subprocess.run(["git", "init", "-q", "-b", "main", str(d)], check=True)
        (d / "a.txt").write_text("a")
        rf = H.tmpdir() / "studio.json"
        b = sb.StudioBridge(ActionQueue(), recent_file=rf)
        b.open(str(d))
        self.assertTrue(H.wait_until(lambda: b.git.get("repo") is True and not b.scanning))
        self.assertEqual(b.git["files"][0]["path"], "a.txt")
        self.assertEqual(sb.load_recent(rf), [str(d.resolve())])


if __name__ == "__main__":
    unittest.main()
