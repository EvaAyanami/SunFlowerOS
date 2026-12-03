"""Détection matérielle (GPU, CPU, RAM, virtualisation) à partir de sysfs / lspci.

Aucune valeur n'est inventée : un champ inconnu vaut None.
"""
from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
from dataclasses import dataclass, field, asdict
from pathlib import Path

VENDORS = {
    "1002": "amd",
    "10de": "nvidia",
    "8086": "intel",
    "1af4": "virtio",
    "1b36": "qemu",      # Red Hat / QXL, bochs-display
    "1234": "qemu",      # bochs/std VGA
    "15ad": "vmware",
    "80ee": "virtualbox",
    "1414": "hyperv",
}
VIRTUAL_VENDORS = {"virtio", "qemu", "vmware", "virtualbox", "hyperv"}
DISPLAY_CLASSES = ("0300", "0302", "0380")  # VGA, 3D controller, Display controller


@dataclass
class GPU:
    slot: str
    vendor_id: str
    device_id: str
    vendor: str
    name: str | None = None
    driver: str | None = None          # pilote noyau actuellement lié
    boot_vga: bool | None = None       # GPU qui affiche au démarrage
    integrated: bool | None = None

    @property
    def is_virtual(self) -> bool:
        return self.vendor in VIRTUAL_VENDORS


@dataclass
class Hardware:
    gpus: list[GPU] = field(default_factory=list)
    cpu_model: str | None = None
    cpu_vendor: str | None = None
    cpu_threads: int | None = None
    ram_bytes: int | None = None
    virtualization: str | None = None   # "none", "kvm", "oracle"… (systemd-detect-virt)

    @property
    def hybrid(self) -> bool:
        real = [g for g in self.gpus if not g.is_virtual]
        return len(real) >= 2 and any(g.integrated for g in real) and any(g.integrated is False for g in real)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["hybrid"] = self.hybrid
        return d


def _guess_integrated(vendor: str, slot: str, name: str | None) -> bool | None:
    """Heuristique documentée : Intel = intégré sauf Arc ; NVIDIA = dédié ;
    AMD : bus 00 ou nom d'APU connu → intégré. Inconnu → None."""
    n = (name or "").lower()
    if vendor == "intel":
        return not re.search(r"\barc\b|dg2|battlemage|alchemist", n)
    if vendor == "nvidia":
        return False
    if vendor == "amd":
        if re.search(r"radeon (?:rx|pro|r[579]|hd)|navi \d|vega (?:56|64)|polaris|ellesmere|baffin|"
                     r"tahiti|hawaii|fiji|instinct", n):
            return False
        if re.search(r"renoir|cezanne|rembrandt|phoenix|raphael|barcelo|lucienne|picasso|raven|"
                     r"van gogh|mendocino|strix|hawk point|krackan|granite ridge|radeon graphics|"
                     r"radeon \d+m\b", n):
            return True
        return None
    return None


def parse_lspci_mm(text: str) -> list[GPU]:
    """Parse la sortie de `lspci -mm -nn -k` (ou -mm -nn). Exemple de ligne :
    00:02.0 "VGA compatible controller [0300]" "Intel Corporation [8086]" "Alder Lake [46a6]" ...
    """
    gpus: list[GPU] = []
    current: GPU | None = None
    for raw in text.splitlines():
        if not raw.strip():
            continue
        if raw.startswith(("\t", " ")):
            m = re.match(r"\s*Kernel driver in use:\s*(\S+)", raw)
            if m and current:
                current.driver = m.group(1)
            continue
        try:
            parts = shlex.split(raw)
        except ValueError:
            continue
        if len(parts) < 4:
            continue
        slot, cls, ven, dev = parts[0], parts[1], parts[2], parts[3]
        cm = re.search(r"\[([0-9a-f]{4})\]$", cls)
        if not cm or cm.group(1) not in DISPLAY_CLASSES:
            current = None
            continue
        vm = re.search(r"\[([0-9a-f]{4})\]$", ven)
        dm = re.search(r"\[([0-9a-f]{4})\]$", dev)
        vid = vm.group(1) if vm else "????"
        did = dm.group(1) if dm else "????"
        vendor = VENDORS.get(vid, "unknown")
        name = re.sub(r"\s*\[[0-9a-f]{4}\]$", "", dev).strip()
        current = GPU(slot=slot, vendor_id=vid, device_id=did, vendor=vendor, name=name,
                      integrated=_guess_integrated(vendor, slot, name))
        gpus.append(current)
    return gpus


def detect_gpus_sysfs(root: str = "/sys") -> list[GPU]:
    """Lit /sys/bus/pci/devices : fiable même sans pciutils (pas de nom lisible)."""
    base = Path(root) / "bus/pci/devices"
    gpus: list[GPU] = []
    if not base.is_dir():
        return gpus
    for dev in sorted(base.iterdir()):
        try:
            cls = (dev / "class").read_text().strip()
        except OSError:
            continue
        if cls[2:6] not in DISPLAY_CLASSES:
            continue
        vid = (dev / "vendor").read_text().strip()[2:]
        did = (dev / "device").read_text().strip()[2:]
        drv = dev / "driver"
        boot = dev / "boot_vga"
        vendor = VENDORS.get(vid, "unknown")
        slot = dev.name[5:] if dev.name.count(":") == 2 else dev.name
        gpus.append(GPU(
            slot=slot, vendor_id=vid, device_id=did, vendor=vendor,
            driver=os.path.basename(os.readlink(drv)) if drv.is_symlink() else None,
            boot_vga=(boot.read_text().strip() == "1") if boot.exists() else None,
            integrated=_guess_integrated(vendor, slot, None),
        ))
    return gpus


def _run(cmd: list[str]) -> str | None:
    if not shutil.which(cmd[0]):
        return None
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return None


def detect(root: str = "/sys", proc: str = "/proc") -> Hardware:
    hw = Hardware()
    out = _run(["lspci", "-mm", "-nn", "-k"])
    hw.gpus = parse_lspci_mm(out) if out else []
    sysfs = detect_gpus_sysfs(root)
    if not hw.gpus:
        hw.gpus = sysfs
    else:  # complète boot_vga depuis sysfs
        by_slot = {g.slot: g for g in sysfs}
        for g in hw.gpus:
            s = by_slot.get(g.slot)
            if s:
                g.boot_vga = s.boot_vga
                g.driver = g.driver or s.driver
    cpuinfo = Path(proc) / "cpuinfo"
    if cpuinfo.exists():
        text = cpuinfo.read_text(errors="replace")
        m = re.search(r"^model name\s*:\s*(.+)$", text, re.M)
        hw.cpu_model = m.group(1).strip() if m else None
        v = re.search(r"^vendor_id\s*:\s*(\S+)", text, re.M)
        hw.cpu_vendor = {"AuthenticAMD": "amd", "GenuineIntel": "intel"}.get(v.group(1), v.group(1)) if v else None
        hw.cpu_threads = len(re.findall(r"^processor\s*:", text, re.M)) or None
    meminfo = Path(proc) / "meminfo"
    if meminfo.exists():
        m = re.search(r"^MemTotal:\s*(\d+) kB", meminfo.read_text(), re.M)
        hw.ram_bytes = int(m.group(1)) * 1024 if m else None
    virt = _run(["systemd-detect-virt"])
    hw.virtualization = virt.strip() if virt else None
    return hw


def detect_vram_bytes(root: str = "/sys") -> int | None:
    """VRAM du plus gros GPU dédié : sysfs amdgpu (mem_info_vram_total) puis nvidia-smi.
    Ajout rétrocompatible pour l'AI Center. None si inconnue (jamais devinée)."""
    best: int | None = None
    drm = Path(root) / "class/drm"
    if drm.is_dir():
        for f in drm.glob("card*/device/mem_info_vram_total"):
            try:
                v = int(f.read_text().strip())
            except (OSError, ValueError):
                continue
            best = max(best or 0, v)
    out = _run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"])
    if out:
        for line in out.splitlines():
            try:
                best = max(best or 0, int(float(line.strip())) * 1024 * 1024)   # MiB
            except ValueError:
                continue
    return best
