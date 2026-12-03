"""Recommandation de pilotes graphiques.

L'installation réelle est déléguée à `chwd` (CachyOS Hardware Detection), qui maintient
les profils matériels. Ce module explique la situation et prépare la commande ;
il n'invente aucune compatibilité.
"""
from __future__ import annotations

import re
import shutil
from dataclasses import dataclass, field

from .hw import Hardware, GPU

# Familles NVIDIA antérieures à Turing (pas de GSP → pas de module « open »).
# Détection par nom lspci : heuristique, signalée comme telle.
_NV_PRE_TURING = re.compile(
    r"\b(?:gtx\s*(?:9\d\d|10\d\d|7\d\d|6\d\d)|gt\s*(?:7\d\d|10\d\d)|titan x\b|titan xp|"
    r"quadro (?:p|m|k)\d|tesla [pmk]\d|gm\d{3}|gp\d{3}|gk\d{3}|gv100|mx\s*(?:1\d0|2\d0|3\d0))", re.I)
_NV_TURING_PLUS = re.compile(r"\b(?:rtx|gtx\s*16\d\d|tu1\d\d|ga1\d\d|ad1\d\d|gb2\d\d|mx\s*[45]\d0|"
                             r"quadro rtx|a\d{3,4}\b|l\d{1,2}s?\b|h100)", re.I)


@dataclass
class DriverPlan:
    summary: str
    steps: list[str] = field(default_factory=list)
    packages: list[str] = field(default_factory=list)
    command: list[str] | None = None
    notes: list[str] = field(default_factory=list)
    confidence: str = "élevée"


def nvidia_generation(gpu: GPU) -> str:
    name = gpu.name or ""
    if _NV_TURING_PLUS.search(name):
        return "turing+"
    if _NV_PRE_TURING.search(name):
        return "pre-turing"
    return "inconnue"


def plan(hw: Hardware) -> DriverPlan:
    real = [g for g in hw.gpus if not g.is_virtual]
    chwd = shutil.which("chwd") is not None
    cmd = ["pkexec", "chwd", "-a"]

    if not hw.gpus:
        return DriverPlan("Aucun GPU détecté (lspci/sysfs indisponibles ?)", confidence="nulle",
                          notes=["Lancez `sunflower doctor` sur la machine cible."])

    if not real:
        p = DriverPlan("Machine virtuelle : pilotes Mesa génériques (virtio-gpu / QXL / VMware)",
                       packages=["mesa", "vulkan-swrast"],
                       notes=["Effets visuels réduits recommandés (profil « performance »).",
                              "virtio-gpu avec virgl/venus offre l'accélération 3D sous QEMU/KVM."])
        p.command = cmd if chwd else None
        return p

    vendors = {g.vendor for g in real}
    p = DriverPlan("")
    p.command = cmd if chwd else None
    parts = []
    if "amd" in vendors:
        parts.append("AMD : pilote libre amdgpu + Mesa (RADV Vulkan, radeonsi, VA-API)")
        p.packages += ["mesa", "vulkan-radeon", "lib32-mesa", "lib32-vulkan-radeon", "libva-mesa-driver"]
        p.notes.append("ROCm n'est proposé que pour les GPU listés comme supportés par AMD ; "
                       "sinon l'IA locale passe par Vulkan (llama.cpp).")
    if "intel" in vendors:
        parts.append("Intel : Mesa (ANV Vulkan, iris) + intel-media-driver")
        p.packages += ["mesa", "vulkan-intel", "lib32-vulkan-intel", "intel-media-driver"]
    if "nvidia" in vendors:
        gens = {nvidia_generation(g) for g in real if g.vendor == "nvidia"}
        if gens == {"turing+"}:
            parts.append("NVIDIA (Turing ou plus récent) : modules noyau ouverts NVIDIA")
            p.packages += ["nvidia-open-dkms", "nvidia-utils", "lib32-nvidia-utils", "nvidia-settings"]
        elif "pre-turing" in gens:
            parts.append("NVIDIA ancien (avant Turing) : pilote propriétaire legacy ou Nouveau")
            p.notes.append("Les branches récentes du pilote NVIDIA abandonnent Maxwell/Pascal/Volta : "
                           "chwd choisit la branche legacy adaptée. Nouveau reste le repli libre.")
            p.confidence = "moyenne"
        else:
            parts.append("NVIDIA (génération non identifiée par le nom) : chwd tranchera")
            p.confidence = "moyenne"
        p.notes.append("Wayland exige le KMS NVIDIA (nvidia_drm.modeset=1). Vérifier après installation : "
                           "`cat /sys/module/nvidia_drm/parameters/modeset` doit afficher Y.")
    if hw.hybrid:
        parts.append("GPU hybride : affichage sur l'intégré, rendu à la demande sur le dédié (PRIME offload)")
        p.notes.append("Lancer une appli sur le GPU dédié : `prime-run <appli>` (NVIDIA) ou "
                       "DRI_PRIME=1 (AMD). Le dédié reste éteint au repos (RTD3) pour l'autonomie.")
        if "nvidia" in vendors:
            p.packages += ["nvidia-prime"]
    p.summary = " · ".join(parts) if parts else "GPU non reconnu : Mesa générique"
    p.packages = sorted(set(p.packages))
    p.steps = [
        "Détecter le matériel (fait)",
        "Installer le profil chwd correspondant" if chwd else "chwd absent : installer les paquets listés",
        "Régénérer l'initramfs (mkinitcpio -P, fait par les hooks pacman)",
        "Redémarrer puis vérifier : `sunflower drivers --verify`",
    ]
    if not chwd:
        p.command = ["pkexec", "pacman", "-S", "--needed", *p.packages] if p.packages else None
    return p


def verify(hw: Hardware) -> list[tuple[GPU, bool, str]]:
    """Vérifie qu'un pilote noyau est lié à chaque GPU (données réelles de sysfs/lspci)."""
    expected = {"amd": {"amdgpu", "radeon"}, "intel": {"i915", "xe"},
                "nvidia": {"nvidia", "nouveau"}, "virtio": {"virtio-pci", "virtio_gpu"},
                "qemu": {"qxl", "bochs", "bochs-drm"}, "vmware": {"vmwgfx"}, "virtualbox": {"vboxvideo", "vmwgfx"}}
    res = []
    for g in hw.gpus:
        if g.driver is None:
            res.append((g, False, "aucun pilote noyau lié"))
        elif g.driver in expected.get(g.vendor, {g.driver}):
            res.append((g, True, f"pilote {g.driver} chargé"))
        else:
            res.append((g, False, f"pilote inattendu : {g.driver}"))
    return res
