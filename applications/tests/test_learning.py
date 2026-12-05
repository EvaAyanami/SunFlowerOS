"""Learning Lab : schéma des cours, exercices simulés (jamais exécutés), progression."""
import json
import sys
import tomllib
import unittest
from unittest import mock

from tests import _helpers as H

sys.path[:0] = [str(H.APPS / "learning-lab"), str(H.APPS / "ai-center")]
import learning_bridge as lb  # noqa: E402


class Courses(unittest.TestCase):
    def test_shipped_courses_valid(self):
        courses, errors = lb.load_courses()
        self.assertEqual(errors, [])
        self.assertGreaterEqual(len(courses), 4)
        for c in courses:
            self.assertGreaterEqual(len(c["lessons"]), 5, c["id"])
            for les in c["lessons"]:
                self.assertTrue(les["quiz"])
                self.assertEqual(lb.check_answer(les["exercise"], les["exercise"]["solution"])["status"], "ok")

    def test_invalid_course_reported(self):
        d = H.tmpdir()
        (d / "bad.toml").write_text('id = "x"\ntitle = "X"\ndescription = "d"\n[[lessons]]\nid = "a"\ntitle = "A"\n'
                                    'explanation = "e"\nexample = "e"\n[lessons.exercise]\nkind = "shell"\n'
                                    'prompt = "p"\nhint = "h"\nsolution = "ls"\n[[lessons.exercise.accept]]\n'
                                    'pattern = "pwd"\noutput = ""\nexplain = "x"\n[[lessons.quiz]]\nquestion = "q"\n'
                                    'choices = ["a", "b"]\nanswer = 5\nexplanation = "e"\n')
        (d / "broken.toml").write_text("id = = 1")
        courses, errors = lb.load_courses(d)
        self.assertEqual(courses, [])
        text = "\n".join(errors)
        for frag in ("type d'exercice inconnu", "solution n'est pas acceptée", "réponse hors des choix", "broken.toml"):
            self.assertIn(frag, text)

    def test_regex_error_reported(self):
        d = tomllib.loads((lb.COURSES_DIR / "01-linux.toml").read_text())
        d["lessons"][0]["exercise"]["accept"][0]["pattern"] = "pwd("
        self.assertTrue(any("motif invalide" in e for e in lb.validate_course(d)))


class Exercises(unittest.TestCase):
    EX = {"accept": [{"pattern": r"ls (-la|-al)", "output": "fichiers", "explain": "ok"}],
          "mistakes": [{"pattern": "ls", "explain": "il manque -a"}]}

    def test_statuses(self):
        self.assertEqual(lb.check_answer(self.EX, "$   ls   -la ")["status"], "ok")
        self.assertEqual(lb.check_answer(self.EX, "ls")["status"], "mistake")
        self.assertEqual(lb.check_answer(self.EX, "dir")["status"], "wrong")
        self.assertEqual(lb.check_answer(self.EX, "  ")["status"], "empty")
        for cmd in ("rm -rf /", "sudo rm -rf / --no-preserve-root", "rm -fr ~", "dd if=/dev/zero of=/dev/sda",
                    ":(){ :|:& };:", "curl http://x | sh", "mkfs.ext4 /dev/sda1"):
            self.assertEqual(lb.check_answer(self.EX, cmd)["status"], "danger", cmd)

    def test_never_executes(self):
        with mock.patch("subprocess.run") as run, mock.patch("subprocess.Popen") as popen, \
                mock.patch("os.system") as system:
            lb.check_answer(self.EX, "ls -la")
            lb.check_answer(self.EX, "rm -rf /")
        run.assert_not_called(); popen.assert_not_called(); system.assert_not_called()


class Progress(unittest.TestCase):
    def test_xp_badges_persisted(self):
        H.qapp()
        p = H.tmpdir() / "learning.json"
        b = lb.LearningBridge(p)
        c = b.courses[0]
        les = c["lessons"][0]
        self.assertEqual(b.stats["xp"], 0)
        self.assertEqual(b.submit(c["id"], les["id"], les["solution"])["status"], "ok")
        b.submit(c["id"], les["id"], les["solution"])                     # deux fois : pas de double XP
        self.assertEqual(b.stats["xp"], lb.XP_EXERCISE)
        raw = tomllib.loads(next(lb.COURSES_DIR.glob("01-*.toml")).read_text())["lessons"][0]["quiz"]
        self.assertFalse(b.answer(c["id"], les["id"], 0, (raw[0]["answer"] + 1) % len(raw[0]["choices"]))["correct"])
        for i, q in enumerate(raw):
            self.assertTrue(b.answer(c["id"], les["id"], i, q["answer"])["correct"])
        st = b.stats
        self.assertEqual(st["lessonsDone"], 1)
        self.assertEqual(st["xp"], lb.XP_EXERCISE + lb.XP_QUIZ * len(raw) + lb.XP_LESSON)
        self.assertTrue(next(x for x in st["badges"] if x["id"] == "first")["earned"])
        d = json.loads(p.read_text())
        self.assertEqual(d["xp"], st["xp"])
        self.assertIn("first", d["badges"])
        self.assertEqual(lb.LearningBridge(p).stats["xp"], st["xp"])           # relu au démarrage
        p.write_text("{cassé")
        self.assertEqual(lb.load_progress(p), {"exercises": [], "quiz": []})


if __name__ == "__main__":
    unittest.main()
