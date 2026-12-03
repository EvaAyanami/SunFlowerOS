"""Debug Center : collecte de diagnostics réels et analyse de causes *probables*.

Chaque section indique la commande exécutée. Une commande absente est signalée comme
telle ; aucune donnée n'est fabriquée. Les règles d'analyse disent « cause probable »,
jamais « cause certaine ».
"""
from __future__ import annotations

import datetime as _dt
import platform
import re
import shutil
import subprocess
from dataclasses import dataclass

CHECKS: list[tuple[str, list[str]]] = [
    ("Noyau", ["uname", "-a"]),
    ("Distribution", ["cat", "/etc/os-release"]),
    ("Virtualisation", ["systemd-detect-virt"]),
    ("GPU (lspci)", ["lspci", "-nnk", "-d", "::0300"]),
    ("GPU 3D (lspci)", ["lspci", "-nnk", "-d", "::0302"]),
    ("Profils chwd installés", ["chwd", "--list-installed"]),
    ("Session graphique", ["sh", "-c", "echo XDG_SESSION_TYPE=$XDG_SESSION_TYPE; echo XDG_CURRENT_DESKTOP=$XDG_CURRENT_DESKTOP"]),
    ("Vulkan", ["vulkaninfo", "--summary"]),
    ("OpenGL", ["glxinfo", "-B"]),
    ("NVIDIA", ["nvidia-smi"]),
    ("Mémoire", ["free", "-h"]),
    ("Disques", ["lsblk", "-o", "NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL"]),
    ("Espace disque", ["df", "-h", "-x", "tmpfs", "-x", "devtmpfs"]),
    ("Réseau", ["ip", "-brief", "address"]),
    ("DNS", ["resolvectl", "status"]),
    ("Services en échec", ["systemctl", "--failed", "--no-legend"]),
    ("Erreurs du démarrage courant", ["journalctl", "-b", "-p", "3", "--no-pager", "-n", "80"]),
    ("Températures", ["sensors"]),
]

SECRET = re.compile(r"(?i)(api[_-]?key|token|password|secret)\s*[=:]\s*\S+")


@dataclass
class Section:
    title: str
    command: str
    output: str
    available: bool


@dataclass
class Finding:
    title: str
    probable_cause: str
    suggestion: str
    evidence: str


RULES = [
    (re.compile(r"NVRM: .*(API mismatch|failed to load)|nvidia: module verification failed", re.I),
     "Module NVIDIA incohérent avec le noyau",
     "Le module NVIDIA ne correspond probablement pas au noyau en cours (mise à jour partielle ?)",
     "Redémarrer ; sinon `sudo chwd -a` puis `sudo mkinitcpio -P`. Session de secours : Plasma (X11) ou nomodeset."),
    (re.compile(r"firmware: failed to load (\S+)|Direct firmware load for (\S+) failed", re.I),
     "Firmware manquant",
     "Un pilote n'a pas trouvé son firmware ; le périphérique peut fonctionner en mode dégradé",
     "Vérifier que `linux-firmware` est à jour : `sudo pacman -Syu linux-firmware`."),
    (re.compile(r"amdgpu.*(ring .* timeout|GPU reset)", re.I),
     "Réinitialisation du GPU AMD",
     "Blocage GPU (pilote, alimentation ou application) — cause exacte non déterminable ici",
     "Noter l'application en cours ; tester un noyau LTS (`linux-cachyos-lts`) pour comparer."),
    (re.compile(r"I/O error, dev (\S+)|Buffer I/O error", re.I),
     "Erreurs d'entrée/sortie disque",
     "Possible problème de disque, de câble ou de système de fichiers",
     "Sauvegarder d'abord, puis `sudo smartctl -a /dev/<disque>`."),
    (re.compile(r"Out of memory: Killed process", re.I),
     "Manque de mémoire",
     "Le noyau a arrêté un processus faute de RAM",
     "Vérifier zram (`zramctl`) et les applications gourmandes."),
]


def run_check(title: str, argv: list[str]) -> Section:
    cmd = " ".join(argv)
    if not shutil.which(argv[0]):
        return Section(title, cmd, f"(commande « {argv[0]} » non disponible sur ce système)", False)
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=20)
        out = (p.stdout + p.stderr).strip() or "(aucune sortie)"
    except subprocess.TimeoutExpired:
        out = "(délai dépassé)"
    return Section(title, cmd, SECRET.sub(r"\1=<masqué>", out), True)


def analyse(text: str) -> list[Finding]:
    found = []
    lines = text.splitlines()
    for rx, title, cause, fix in RULES:
        hit = next((ln for ln in lines if rx.search(ln)), None)
        if hit:
            found.append(Finding(title, cause, fix, hit.strip()[:300]))
    return found


def collect(on_progress=None) -> tuple[list[Section], list[Finding]]:
    """on_progress(index, total, section) : rappel optionnel après chaque vérification
    (ajout rétrocompatible pour le Debug Center)."""
    sections = []
    for i, (t, a) in enumerate(CHECKS):
        sections.append(run_check(t, a))
        if on_progress:
            on_progress(i + 1, len(CHECKS), sections[-1])
    findings = analyse("\n".join(s.output for s in sections if s.available))
    return sections, findings


def report_markdown(sections: list[Section], findings: list[Finding]) -> str:
    now = _dt.datetime.now().isoformat(timespec="seconds")
    out = [f"# Rapport de diagnostic Sunflower OS", f"Généré le {now} sur {platform.node()}", ""]
    out.append("## Analyse")
    if findings:
        for f in findings:
            out += [f"### {f.title}", f"- **Cause probable** : {f.probable_cause}",
                    f"- **Piste** : {f.suggestion}", f"- **Indice** : `{f.evidence}`", ""]
    else:
        out.append("Aucun problème connu reconnu dans les journaux collectés (cela ne garantit pas l'absence de problème).\n")
    out.append("## Données collectées")
    for s in sections:
        out += [f"### {s.title}", f"`$ {s.command}`", "```", s.output, "```", ""]
    return "\n".join(out)
