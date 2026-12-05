"""Learning Lab : cours (courses/*.toml), exercices SIMULÉS, progression, IA locale facultative.

Sécurité des exercices : la saisie de l'élève n'est JAMAIS exécutée (ni shell, ni Python).
Elle est normalisée puis comparée aux motifs `accept` / `mistakes` du cours (expressions
régulières, correspondance complète) ; la « sortie » affichée est un texte écrit dans le cours.

Schéma d'un cours (validé par `validate_course`) :
    id, title, description, glyph?           ; [[lessons]] (≥ 1)
    lessons.id, title, explanation, example  ; [lessons.exercise] kind = terminal|python,
    prompt, hint, solution, [[accept]] (pattern, output, explain), [[mistakes]]? (pattern, explain)
    [[lessons.quiz]] (≥ 1) : question, choices (≥ 2), answer (indice), explanation
"""
from __future__ import annotations

import json
import re
import threading
import tomllib
from pathlib import Path

from PySide6.QtCore import Property, QObject, Signal, Slot

from sunflower_ui import paths
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import run_async

import ai_backend as be        # client Ollama de l'AI Center (local uniquement)

COURSES_DIR = Path(__file__).resolve().parent / "courses"
KINDS = ("terminal", "python")
XP_EXERCISE, XP_QUIZ, XP_LESSON = 10, 5, 10

# Saisies dangereuses : on explique pourquoi elles le seraient sur un vrai système (rien n'est lancé).
DANGEROUS = [
    (re.compile(r"(sudo )?rm (-\w*r\w* )+(-\w+ )*(/|~|/\*|\*)( .*)?"), "learn_danger_rm"),
    (re.compile(r"(sudo )?(mkfs(\.\w+)?|wipefs) .*"), "learn_danger_mkfs"),
    (re.compile(r"(sudo )?dd .*of=/dev/.*"), "learn_danger_dd"),
    (re.compile(r":\(\)\s*\{.*\};\s*:"), "learn_danger_fork"),
    (re.compile(r"(curl|wget) .*\|\s*(sudo )?(ba|z)?sh.*"), "learn_danger_pipe"),
    (re.compile(r"(sudo )?chmod -R 777 /.*"), "learn_danger_chmod"),
]


# ---------------------------------------------------------------------------------------------
# Cours
# ---------------------------------------------------------------------------------------------
def _str(d, key) -> bool:
    return isinstance(d.get(key), str) and d[key].strip() != ""


def validate_course(d: dict) -> list[str]:
    """Liste des erreurs de schéma (vide = cours valide)."""
    errs = [f"champ « {k} » manquant" for k in ("id", "title", "description") if not _str(d, k)]
    lessons = d.get("lessons")
    if not isinstance(lessons, list) or not lessons:
        return errs + ["aucune leçon"]
    seen = set()
    for i, les in enumerate(lessons):
        where = f"leçon {i + 1}"
        errs += [f"{where} : « {k} » manquant" for k in ("id", "title", "explanation", "example") if not _str(les, k)]
        if les.get("id") in seen:
            errs.append(f"{where} : id « {les.get('id')} » en double")
        seen.add(les.get("id"))
        ex = les.get("exercise")
        if not isinstance(ex, dict):
            errs.append(f"{where} : exercice manquant")
        else:
            if ex.get("kind") not in KINDS:
                errs.append(f"{where} : type d'exercice inconnu {ex.get('kind')!r}")
            errs += [f"{where} : exercice sans « {k} »" for k in ("prompt", "hint", "solution") if not _str(ex, k)]
            n_before = len(errs)
            if not ex.get("accept"):
                errs.append(f"{where} : aucun motif accepté")
            for group in ("accept", "mistakes"):
                for j, a in enumerate(ex.get(group) or []):
                    if not _str(a, "pattern") or not _str(a, "explain") or (group == "accept" and not isinstance(a.get("output"), str)):
                        errs.append(f"{where} : {group}[{j}] incomplet")
                        continue
                    try:
                        re.compile(a["pattern"])
                    except re.error as e:
                        errs.append(f"{where} : {group}[{j}] motif invalide ({e})")
            if len(errs) == n_before and _str(ex, "solution") and check_answer(ex, ex["solution"])["status"] != "ok":
                errs.append(f"{where} : la solution n'est pas acceptée par les motifs")
        quiz = les.get("quiz")
        if not isinstance(quiz, list) or not quiz:
            errs.append(f"{where} : quiz manquant")
            continue
        for j, q in enumerate(quiz):
            ch = q.get("choices")
            if not _str(q, "question") or not _str(q, "explanation") or not isinstance(ch, list) or len(ch) < 2:
                errs.append(f"{where} : question {j + 1} incomplète")
            elif not isinstance(q.get("answer"), int) or not 0 <= q["answer"] < len(ch):
                errs.append(f"{where} : question {j + 1} : réponse hors des choix")
    return errs


def load_courses(directory: Path = COURSES_DIR) -> tuple[list[dict], list[str]]:
    """(cours valides triés par nom de fichier, erreurs « fichier : message »)."""
    courses, errors = [], []
    for f in sorted(directory.glob("*.toml")):
        try:
            d = tomllib.loads(f.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as e:
            errors.append(f"{f.name} : {e}")
            continue
        errs = validate_course(d)
        if errs:
            errors += [f"{f.name} : {e}" for e in errs]
        else:
            courses.append(d)
    return courses, errors


# ---------------------------------------------------------------------------------------------
# Exercices simulés
# ---------------------------------------------------------------------------------------------
def normalize(text: str) -> str:
    t = text.strip()
    for prefix in ("$ ", ">>> ", "$", ">>>"):
        if t.startswith(prefix):
            t = t[len(prefix):].strip()
            break
    return re.sub(r"\s+", " ", t)


def check_answer(exercise: dict, text: str) -> dict:
    """status : ok | mistake | danger | wrong | empty. Rien n'est exécuté."""
    t = normalize(text)
    if not t:
        return {"status": "empty", "output": "", "explain": ""}
    for rx, key in DANGEROUS:
        if rx.fullmatch(t):
            return {"status": "danger", "output": "", "explain": tr(key)}
    for a in exercise.get("accept", []):
        if re.fullmatch(a["pattern"], t):
            return {"status": "ok", "output": a.get("output", ""), "explain": a["explain"]}
    for m in exercise.get("mistakes") or []:
        if re.fullmatch(m["pattern"], t):
            return {"status": "mistake", "output": "", "explain": m["explain"]}
    return {"status": "wrong", "output": "", "explain": tr("learn_wrong")}


# ---------------------------------------------------------------------------------------------
# Progression (~/.local/share/sunflower/learning.json)
# ---------------------------------------------------------------------------------------------
def progress_path() -> Path:
    return paths.data_dir() / "learning.json"


def load_progress(path: Path) -> dict:
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    ex = d.get("exercises") if isinstance(d, dict) else None
    qz = d.get("quiz") if isinstance(d, dict) else None
    return {"exercises": sorted(set(ex)) if isinstance(ex, list) else [],
            "quiz": sorted(set(qz)) if isinstance(qz, list) else []}


def lesson_done(course: dict, lesson: dict, prog: dict) -> bool:
    key = f"{course['id']}/{lesson['id']}"
    return key in prog["exercises"] and all(f"{key}/{i}" in prog["quiz"] for i in range(len(lesson["quiz"])))


def stats(courses: list[dict], prog: dict) -> dict:
    """XP et badges calculés à partir des faits enregistrés (jamais incrémentés à la main)."""
    done = {c["id"]: sum(lesson_done(c, l, prog) for l in c["lessons"]) for c in courses}
    lessons_done = sum(done.values())
    xp = XP_EXERCISE * len(prog["exercises"]) + XP_QUIZ * len(prog["quiz"]) + XP_LESSON * lessons_done
    badges = [{"id": "first", "title": tr("learn_badge_first"), "desc": tr("learn_badge_first_desc"),
               "earned": bool(prog["exercises"])},
              {"id": "quiz10", "title": tr("learn_badge_quiz"), "desc": tr("learn_badge_quiz_desc"),
               "earned": len(prog["quiz"]) >= 10}]
    for c in courses:
        badges.append({"id": f"course-{c['id']}", "title": tr("learn_badge_course", c["title"]),
                       "desc": tr("learn_badge_course_desc"), "earned": done[c["id"]] == len(c["lessons"])})
    badges.append({"id": "all", "title": tr("learn_badge_all"), "desc": tr("learn_badge_all_desc"),
                   "earned": bool(courses) and all(done[c["id"]] == len(c["lessons"]) for c in courses)})
    total = sum(len(c["lessons"]) for c in courses)
    return {"xp": xp, "lessonsDone": lessons_done, "lessonsTotal": total, "perCourse": done, "badges": badges}


def save_progress(path: Path, prog: dict, st: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = dict(prog, xp=st["xp"], badges=[b["id"] for b in st["badges"] if b["earned"]])
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def tutor_messages(course: dict, lesson: dict, question: str) -> list[dict]:
    system = (f"Tu es un tuteur bienveillant pour débutants, sur Sunflower OS (Linux). Réponds en français, "
              f"brièvement, avec un exemple. Cours : {course['title']}. Leçon : {lesson['title']}. "
              f"Contenu de la leçon : {lesson['explanation']}")
    return [{"role": "system", "content": system}, {"role": "user", "content": question}]


# ---------------------------------------------------------------------------------------------
# Pont QML
# ---------------------------------------------------------------------------------------------
class LearningBridge(QObject):
    changed = Signal()
    aiChanged = Signal()
    _chunk = Signal(str)

    def __init__(self, path: Path | None = None, directory: Path = COURSES_DIR, ollama: be.Ollama | None = None,
                 parent=None):
        super().__init__(parent)
        self._path = path or progress_path()
        self._courses, self._errors = load_courses(directory)
        self._prog = load_progress(self._path)
        self._ollama = ollama or be.Ollama()
        self._ai_state, self._ai_model, self._ai_answer, self._ai_busy = "unknown", "", "", False
        self._stop = threading.Event()
        self._chunk.connect(self._on_chunk)

    def _find(self, cid: str, lid: str):
        c = next((c for c in self._courses if c["id"] == cid), None)
        les = next((l for l in c["lessons"] if l["id"] == lid), None) if c else None
        return c, les

    # ---- données -----------------------------------------------------------------------------
    @Property("QVariantList", notify=changed)
    def courses(self):
        out = []
        for c in self._courses:
            lessons = []
            for l in c["lessons"]:
                key = f"{c['id']}/{l['id']}"
                lessons.append({"id": l["id"], "title": l["title"], "explanation": l["explanation"],
                                "example": l["example"], "kind": l["exercise"]["kind"],
                                "prompt": l["exercise"]["prompt"], "hint": l["exercise"]["hint"],
                                "solution": l["exercise"]["solution"],
                                "exerciseDone": key in self._prog["exercises"],
                                "done": lesson_done(c, l, self._prog),
                                "quiz": [{"question": q["question"], "choices": q["choices"],
                                          "solved": f"{key}/{i}" in self._prog["quiz"]}
                                         for i, q in enumerate(l["quiz"])]})
            out.append({"id": c["id"], "title": c["title"], "description": c["description"],
                        "glyph": c.get("glyph", "•"), "lessons": lessons})
        return out

    @Property("QVariantMap", notify=changed)
    def stats(self):
        return stats(self._courses, self._prog)

    @Property(str, notify=changed)
    def errors(self):
        return "\n".join(self._errors)

    @Property(str, constant=True)
    def progressFile(self):
        return str(self._path)

    def _record(self, group: str, key: str):
        if key not in self._prog[group]:
            self._prog[group] = sorted(self._prog[group] + [key])
            save_progress(self._path, self._prog, stats(self._courses, self._prog))
            self.changed.emit()

    @Slot(str, str, str, result="QVariantMap")
    def submit(self, cid: str, lid: str, text: str):
        c, les = self._find(cid, lid)
        if not les:
            return {"status": "wrong", "output": "", "explain": ""}
        r = check_answer(les["exercise"], text)
        if r["status"] == "ok":
            self._record("exercises", f"{cid}/{lid}")
        return r

    @Slot(str, str, int, int, result="QVariantMap")
    def answer(self, cid: str, lid: str, qi: int, choice: int):
        c, les = self._find(cid, lid)
        if not les or not 0 <= qi < len(les["quiz"]):
            return {"correct": False, "explanation": ""}
        q = les["quiz"][qi]
        ok = choice == q["answer"]
        if ok:
            self._record("quiz", f"{cid}/{lid}/{qi}")
        return {"correct": ok, "explanation": q["explanation"], "answer": q["answer"]}

    @Slot()
    def reset(self):
        self._prog = {"exercises": [], "quiz": []}
        save_progress(self._path, self._prog, stats(self._courses, self._prog))
        self.changed.emit()

    # ---- IA locale (facultative) -------------------------------------------------------------
    @Property(str, notify=aiChanged)
    def aiState(self):
        return self._ai_state          # unknown | checking | ready | nomodel | stopped

    @Property(str, notify=aiChanged)
    def aiModel(self):
        return self._ai_model

    @Property(str, notify=aiChanged)
    def aiAnswer(self):
        return self._ai_answer

    @Property(bool, notify=aiChanged)
    def aiBusy(self):
        return self._ai_busy

    @Slot()
    def checkAi(self):
        self._ai_state = "checking"
        self.aiChanged.emit()

        def work():
            if not self._ollama.version():
                return "stopped", ""
            tags = self._ollama.tags()
            return ("ready", tags[0]["name"]) if tags else ("nomodel", "")
        run_async(work, self._ai_checked, lambda m: self._ai_checked(("stopped", "")))

    def _ai_checked(self, res):
        self._ai_state, self._ai_model = res
        self.aiChanged.emit()

    @Slot(str, str, str)
    def ask(self, cid: str, lid: str, question: str):
        c, les = self._find(cid, lid)
        if not les or not question.strip() or self._ai_busy or self._ai_state != "ready":
            return
        self._ai_busy, self._ai_answer = True, ""
        self._stop.clear()
        self.aiChanged.emit()
        msgs = tutor_messages(c, les, question.strip())
        run_async(lambda: self._ollama.chat(self._ai_model, msgs, self._chunk.emit, self._stop),
                  self._ai_done, self._ai_fail)

    def _on_chunk(self, piece):
        self._ai_answer += piece
        self.aiChanged.emit()

    def _ai_done(self, _):
        self._ai_busy = False
        self.aiChanged.emit()

    def _ai_fail(self, msg):
        self._ai_busy = False
        self._ai_answer = tr("learn_ai_error", msg)
        self.aiChanged.emit()

    @Slot()
    def stopAi(self):
        self._stop.set()
