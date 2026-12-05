"""Cybersecurity Lab : ateliers éducatifs sur cibles locales UNIQUEMENT.

- nmap : seulement la boucle locale ou un réseau privé de laboratoire saisi par l'utilisateur
  (adresse IP ou CIDR ≤ 256 adresses ; pas de nom d'hôte, pas de liste) — `validate_target` ;
- john : hachages d'entraînement générés ici (mots faibles connus), fichier pot isolé ;
- yara : règle éditable testée sur des échantillons générés ici ;
- analyse de fichier : file / strings / binwalk sur un fichier local choisi (échantillon généré par défaut).
Les outils réels s'exécutent sans privilège, via l'aperçu de commandes (ActionQueue).
"""
from __future__ import annotations

import hashlib
import io
import ipaddress
import json
import secrets
import shutil
import zipfile
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

from sunflower_ui import paths
from sunflower_ui.bridges import ModulesBridge
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import ActionQueue

LAB_NETS = [ipaddress.ip_network(n) for n in ("127.0.0.0/8", "::1/128", "10.0.0.0/8", "172.16.0.0/12",
                                              "192.168.0.0/16", "fd00::/8")]
WEAK_WORDS = ["soleil", "tournesol", "azerty", "123456", "motdepasse", "bonjour", "marseille", "chocolat",
              "printemps", "loulou", "doudou", "football"]
DISTRACTORS = ["licorne", "girafe", "papillon", "abricot", "montagne", "riviere", "ordinateur", "clavier"]
MARKER = "SUNFLOWER_TRAINING_MARKER"
DEFAULT_RULE = f"""rule sunflower_marqueur
{{
    meta:
        description = "Repère le marqueur d'entraînement Sunflower"
    strings:
        $m = "{MARKER}"
        $url = /https?:\\/\\/[a-z0-9.-]+\\.invalid/
    condition:
        $m or $url
}}
"""
TOOLS = {"nmap": ["nmap"], "john": ["john"], "yara": ["yara"], "files": ["file", "strings", "binwalk"]}


def validate_target(text: str) -> tuple[str, str]:
    """(cible normalisée, "") si autorisée ; ("", clé d'erreur) sinon."""
    t = (text or "").strip()
    if t.lower() == "localhost":
        return "127.0.0.1", ""
    if not t or t.startswith("-") or any(c in t for c in " ,;"):
        return "", "cyber_err_target_format"
    try:
        net = ipaddress.ip_network(t, strict=False)
    except ValueError:
        return "", "cyber_err_target_format"
    if net.num_addresses > 256:
        return "", "cyber_err_target_size"
    if not any(net.version == lab.version and net.subnet_of(lab) for lab in LAB_NETS):
        return "", "cyber_err_target_public"
    return (str(net.network_address) if net.num_addresses == 1 else str(net)), ""


def workdir() -> Path:
    return paths.data_dir() / "cyberlab"


def make_hash_training(d: Path, n: int = 4) -> dict:
    """Écrit d/john/hashes.txt (raw-md5 « eleveN:empreinte ») et d/john/wordlist.txt. Retourne les chemins."""
    j = d / "john"
    j.mkdir(parents=True, exist_ok=True)
    words = secrets.SystemRandom().sample(WEAK_WORDS, n)
    (j / "hashes.txt").write_text("".join(f"eleve{i + 1}:{hashlib.md5(w.encode()).hexdigest()}\n"
                                          for i, w in enumerate(words)), encoding="utf-8")
    wl = sorted(set(WEAK_WORDS + DISTRACTORS))
    (j / "wordlist.txt").write_text("\n".join(wl) + "\n", encoding="utf-8")
    pot = j / "lab.pot"
    pot.unlink(missing_ok=True)                 # nouveau tirage : le pot de l'exercice repart de zéro
    return {"hashes": str(j / "hashes.txt"), "wordlist": str(j / "wordlist.txt"), "pot": str(pot), "count": n}


def make_samples(d: Path) -> dict:
    """Échantillons inoffensifs : texte propre, texte marqué, binaire avec une archive ZIP incrustée."""
    s = d / "samples"
    s.mkdir(parents=True, exist_ok=True)
    (s / "propre.txt").write_text("Liste de courses : graines, terreau, arrosoir.\n", encoding="utf-8")
    (s / "marque.txt").write_text(f"Fichier d'exercice.\n{MARKER}\nhttp://exemple.invalid/charge\n", encoding="utf-8")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("lisezmoi.txt", "Archive cachée dans un binaire, pour l'exercice binwalk.\n")
    header = b"\x7fSFLAB\x00" + bytes(range(256)) + b"\x00Version 1.0 - echantillon Sunflower\x00" * 2
    (s / "echantillon.bin").write_bytes(header + b"\x00" * 64 + buf.getvalue() + b"\x00" * 32)
    return {"dir": str(s), "binary": str(s / "echantillon.bin")}


def commands(lab: str, d: Path, target: str = "", path: str = "") -> list[tuple[list[str], str]]:
    """Commandes exactes de chaque atelier (aucune n'est privilégiée)."""
    if lab == "nmap":
        t, err = validate_target(target)
        if err:
            raise ValueError(tr(err))
        return [(["nmap", "-sT", "-Pn", "--top-ports", "100", "-T3", t], tr("cyber_why_nmap", t))]
    if lab == "john":
        j = d / "john"
        return [(["john", "--format=raw-md5", f"--wordlist={j / 'wordlist.txt'}", f"--pot={j / 'lab.pot'}",
                  str(j / "hashes.txt")], tr("cyber_why_john")),
                (["john", "--show", "--format=raw-md5", f"--pot={j / 'lab.pot'}", str(j / "hashes.txt")],
                 tr("cyber_why_john_show"))]
    if lab == "yara":
        return [(["yara", "-s", "-r", str(d / "rule.yar"), str(d / "samples")], tr("cyber_why_yara"))]
    if lab in ("file", "strings", "binwalk"):
        p = Path(path).expanduser()
        if not p.is_file():
            raise ValueError(tr("cyber_err_file"))
        argv = {"file": ["file", str(p)], "strings": ["strings", "-n", "8", str(p)], "binwalk": ["binwalk", str(p)]}[lab]
        return [(argv, tr(f"cyber_why_{lab}"))]
    raise ValueError(lab)


def ack_path() -> Path:
    return paths.data_dir() / "cyberlab.json"


class CyberModules(ModulesBridge):
    """Panneau de modules partagé, restreint aux outils de l'atelier."""
    IDS = ("cybersecurity", "network-tools")

    def _done(self, res):
        mods, data = res
        super()._done((mods, dict(data, modules=[m for m in data["modules"] if m["id"] in self.IDS], profiles=[])))


class CyberLabBridge(QObject):
    changed = Signal()
    notify = Signal(str, str)

    def __init__(self, actions: ActionQueue, directory: Path | None = None, ack_file: Path | None = None, parent=None):
        super().__init__(parent)
        self._actions = actions
        self._dir = directory or workdir()
        self._ack_file = ack_file or ack_path()
        try:
            self._ack = bool(json.loads(self._ack_file.read_text()).get("ack"))
        except (OSError, ValueError, AttributeError):
            self._ack = False
        self._samples = make_samples(self._dir)
        self._john = make_hash_training(self._dir) if not (self._dir / "john/hashes.txt").exists() else \
            {"hashes": str(self._dir / "john/hashes.txt"), "count": len((self._dir / "john/hashes.txt").read_text().splitlines())}
        if not (self._dir / "rule.yar").exists():
            (self._dir / "rule.yar").write_text(DEFAULT_RULE, encoding="utf-8")

    @Property(bool, notify=changed)
    def acknowledged(self):
        return self._ack

    @acknowledged.setter
    def acknowledged(self, v):
        self._ack = bool(v)
        self._ack_file.parent.mkdir(parents=True, exist_ok=True)
        self._ack_file.write_text(json.dumps({"ack": self._ack}), encoding="utf-8")
        self.changed.emit()

    @Property("QVariantMap", constant=True)
    def tools(self):
        return {lab: [{"name": t, "ok": shutil.which(t) is not None} for t in ts] for lab, ts in TOOLS.items()}

    @Property(str, constant=True)
    def workDir(self):
        return str(self._dir)

    @Property(str, constant=True)
    def sampleBinary(self):
        return self._samples["binary"]

    @Property(str, notify=changed)
    def hashes(self):
        try:
            return Path(self._john["hashes"]).read_text(encoding="utf-8")
        except OSError:
            return ""

    @Slot()
    def newHashes(self):
        self._john = make_hash_training(self._dir)
        self.changed.emit()

    @Property(str, notify=changed)
    def rule(self):
        try:
            return (self._dir / "rule.yar").read_text(encoding="utf-8")
        except OSError:
            return DEFAULT_RULE

    @Slot(str, result=str)
    def checkTarget(self, text: str) -> str:
        return tr(validate_target(text)[1]) if text.strip() and validate_target(text)[1] else ""

    @Slot(str, str, str, str)
    def run(self, lab: str, target: str, path: str, rule: str):
        if not self._ack:
            self.notify.emit(tr("cyber_ack_first"), "warning")
            return
        if lab == "yara":
            (self._dir / "rule.yar").write_text(rule, encoding="utf-8")
            self.changed.emit()
        path = QUrl(path).toLocalFile() if path.startswith("file:") else path
        try:
            cmds = commands(lab, self._dir, target, path)
        except ValueError as e:
            self.notify.emit(str(e), "danger")
            return
        self._actions.propose(tr(f"cyber_title_{lab}"), cmds)

    @Slot(str, result=str)
    def localPath(self, url: str) -> str:
        return QUrl(url).toLocalFile() if url.startswith("file:") else url
