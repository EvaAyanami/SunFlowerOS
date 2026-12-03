"""Construction des commandes de paquets (pacman / flatpak / helper AUR).

Rien n'est exécuté en root implicitement : chaque commande privilégiée commence par
`pkexec` et est montrée à l'utilisateur. L'AUR n'est utilisé que sur demande explicite.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass

from .modules import Module

SOURCE_LABELS = {
    "cachyos": "Dépôt CachyOS (officiel)",
    "cachyos-v3": "Dépôt CachyOS x86-64-v3 (officiel)",
    "cachyos-v4": "Dépôt CachyOS x86-64-v4 (officiel)",
    "cachyos-znver4": "Dépôt CachyOS Zen 4 (officiel)",
    "cachyos-core-v3": "Dépôt CachyOS (officiel)",
    "cachyos-extra-v3": "Dépôt CachyOS (officiel)",
    "core": "Arch Linux core (officiel)",
    "extra": "Arch Linux extra (officiel)",
    "multilib": "Arch Linux multilib (officiel)",
    "sunflower": "Dépôt Sunflower OS",
    "flathub": "Flathub (bac à sable Flatpak)",
    "aur": "AUR — communautaire, NON vérifié : lisez le PKGBUILD",
}

_NAME = re.compile(r"^[a-zA-Z0-9@._+-]+$")


@dataclass
class Command:
    argv: list[str]
    why: str
    privileged: bool

    def __str__(self) -> str:
        return " ".join(self.argv)


def _check(names: list[str]) -> list[str]:
    for n in names:
        if not _NAME.match(n) or n.startswith("-"):
            raise ValueError(f"Nom de paquet invalide : {n!r}")
    return names


def gpu_variant(module: Module, gpu_vendors: set[str]) -> list[str]:
    if not module.variants:
        return []
    if "nvidia" in gpu_vendors and "nvidia" in module.variants:
        return module.variants["nvidia"]
    if "amd" in gpu_vendors and "amd" in module.variants:
        return module.variants["amd"]
    return module.variants.get("vulkan", []) if gpu_vendors & {"amd", "intel"} else []


def install_commands(module: Module, gpu_vendors: set[str] = frozenset(), include_aur: bool = False,
                     user: str | None = None) -> list[Command]:
    cmds: list[Command] = []
    repo = _check(module.repo + gpu_variant(module, set(gpu_vendors)))
    if repo:
        cmds.append(Command(["pkexec", "pacman", "-S", "--needed", "--noconfirm", *repo],
                            f"Paquets des dépôts pour « {module.name} »", True))
    if module.flatpak:
        cmds.append(Command(["flatpak", "install", "--user", "-y", "flathub", *_check(module.flatpak)],
                            "Applications Flathub (installées pour l'utilisateur)", False))
    if module.aur and include_aur:
        helper = "paru" if shutil.which("paru") or not shutil.which("yay") else "yay"
        cmds.append(Command([helper, "-S", "--needed", *_check(module.aur)],
                            "Paquets AUR — communautaires, non vérifiés", False))
    for svc in module.services:
        cmds.append(Command(["pkexec", "systemctl", "enable", "--now", _check([svc])[0]],
                            f"Activer le service {svc}", True))
    if user:
        for grp in module.user_groups:
            cmds.append(Command(["pkexec", "gpasswd", "-a", user, _check([grp])[0]],
                                f"Ajouter {user} au groupe {grp} (effet après reconnexion)", True))
    return cmds


def remove_commands(module: Module) -> list[Command]:
    if module.required:
        raise ValueError(f"Le module « {module.name} » est requis et ne peut pas être supprimé")
    cmds = []
    for svc in module.services:
        cmds.append(Command(["pkexec", "systemctl", "disable", "--now", svc], f"Désactiver {svc}", True))
    if module.repo:
        installed = [p for p in module.repo if is_installed(p)] if shutil.which("pacman") else module.repo
        if installed:
            cmds.append(Command(["pkexec", "pacman", "-Rns", "--noconfirm", *installed],
                                "Supprimer les paquets (et dépendances devenues inutiles)", True))
    if module.flatpak:
        cmds.append(Command(["flatpak", "uninstall", "--user", "-y", *module.flatpak], "Supprimer les Flatpak", False))
    return cmds


def is_installed(name: str) -> bool:
    if not shutil.which("pacman"):
        return False
    return subprocess.run(["pacman", "-Q", name], capture_output=True).returncode == 0


def parse_pacman_si(text: str) -> dict[str, str]:
    """Parse `pacman -Si` / `-Qi` (format « Clé : valeur », localisé ou non)."""
    info: dict[str, str] = {}
    key = None
    for line in text.splitlines():
        m = re.match(r"^(\S[^:]*?)\s+:\s?(.*)$", line)
        if m:
            key = m.group(1).strip()
            info[key] = m.group(2).strip()
        elif key and line.startswith(" "):
            info[key] += " " + line.strip()
    return info


def source_label(repo: str) -> str:
    return SOURCE_LABELS.get(repo, f"Dépôt {repo}")


def run(cmd: Command) -> subprocess.CompletedProcess:
    return subprocess.run(cmd.argv, text=True, capture_output=True)


# --- Ajouts pour les applications (Software / System Center) — rétrocompatibles ---------------

@dataclass
class SearchResult:
    name: str
    version: str
    description: str
    source: str            # "extra", "cachyos", "flathub"… (clé de SOURCE_LABELS)
    kind: str              # "pacman" ou "flatpak"
    installed: bool = False
    app_id: str | None = None   # identifiant Flatpak

    @property
    def source_label(self) -> str:
        return source_label(self.source)


_SS_HEAD = re.compile(r"^(\S+)/(\S+)\s+(\S+)(?:\s+\(([^)]*)\))?(?:\s+\[([^\]]*)\])?\s*$")


def parse_pacman_ss(text: str) -> list[SearchResult]:
    """Parse `pacman -Ss <terme>` : « dépôt/nom version [(groupes)] [[installé]] » + description indentée."""
    out: list[SearchResult] = []
    for line in text.splitlines():
        m = _SS_HEAD.match(line)
        if m:
            out.append(SearchResult(name=m.group(2), version=m.group(3), description="", source=m.group(1),
                                    kind="pacman", installed=bool(m.group(5))))
        elif out and line.startswith((" ", "\t")):
            out[-1].description = (out[-1].description + " " + line.strip()).strip()
    return out


FLATPAK_SEARCH_COLUMNS = "application,name,description,version,remotes"


def parse_flatpak_search(text: str) -> list[SearchResult]:
    """Parse `flatpak search --columns=application,name,description,version,remotes <terme>`
    (colonnes séparées par des tabulations)."""
    out: list[SearchResult] = []
    for line in text.splitlines():
        cols = line.split("\t")
        if len(cols) < 5 or not cols[0].count("."):
            continue
        app_id, name, desc, ver, remotes = (c.strip() for c in cols[:5])
        remote = remotes.split(",")[0] or "flathub"
        out.append(SearchResult(name=name or app_id, version=ver, description=desc, source=remote,
                                kind="flatpak", app_id=app_id))
    return out


def parse_checkupdates(text: str) -> list[tuple[str, str, str]]:
    """Parse `checkupdates` (pacman-contrib) : « nom ancienne -> nouvelle »."""
    out = []
    for line in text.splitlines():
        m = re.match(r"^(\S+)\s+(\S+)\s+->\s+(\S+)", line.strip())
        if m:
            out.append((m.group(1), m.group(2), m.group(3)))
    return out


def package_install_command(name: str, kind: str = "pacman", remote: str = "flathub") -> Command:
    _check([name])
    if kind == "flatpak":
        return Command(["flatpak", "install", "--user", "-y", _check([remote])[0], name],
                       f"Installer {name} depuis {source_label(remote)} (pour l'utilisateur)", False)
    return Command(["pkexec", "pacman", "-S", "--needed", "--noconfirm", name],
                   f"Installer le paquet {name} depuis les dépôts", True)


def package_remove_command(name: str, kind: str = "pacman") -> Command:
    _check([name])
    if kind == "flatpak":
        return Command(["flatpak", "uninstall", "--user", "-y", name], f"Supprimer {name} (Flatpak)", False)
    return Command(["pkexec", "pacman", "-Rns", "--noconfirm", name],
                   f"Supprimer {name} et ses dépendances devenues inutiles", True)


def update_command() -> Command:
    """Mise à jour complète du système (jamais de mise à jour partielle sur Arch/CachyOS).
    --noconfirm : la confirmation a lieu dans l'interface, avant pkexec (pas de terminal)."""
    return Command(["pkexec", "pacman", "-Syu", "--noconfirm"], "Mettre à jour tout le système", True)


def service_command(action: str, service: str) -> Command:
    """`pkexec systemctl <start|stop|restart|enable --now|disable --now> <service>`."""
    actions = {"start": ["start"], "stop": ["stop"], "restart": ["restart"],
               "enable": ["enable", "--now"], "disable": ["disable", "--now"]}
    if action not in actions:
        raise ValueError(f"action systemctl inconnue : {action}")
    return Command(["pkexec", "systemctl", *actions[action], _check([service])[0]],
                   f"{action} du service {service}", True)
