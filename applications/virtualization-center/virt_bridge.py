"""Virtualization Center : KVM disponible ?, machines libvirt (virsh), instantanés, virt-install.

Connexion système `qemu:///system` (celle de virt-manager). Chaque action virsh / virt-install
passe par l'ActionQueue : la commande exacte est montrée avant d'être lancée.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

from PySide6.QtCore import Property, QObject, QProcess, QUrl, Signal, Slot

from sunflower_ui import paths
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import ActionQueue, run_async

paths.ensure_core()
from sunflower_core import pkg  # noqa: E402

URI = "qemu:///system"
NAME_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._-]{0,63}$")
_LIST_ROW = re.compile(r"^\s*(\S+)\s+(.+?)\s{2,}(\S.*?)\s*$")


def _run(argv: list[str], timeout: int = 20) -> subprocess.CompletedProcess | None:
    if not shutil.which(argv[0]):
        return None
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                              env=dict(os.environ, LC_ALL="C"))  # sorties non traduites : analysables
    except (OSError, subprocess.TimeoutExpired):
        return None


def parse_virsh_list(text: str) -> list[dict]:
    """`virsh list --all` : tableau « Id  Name  State » ; Id = « - » pour une VM arrêtée."""
    out = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith(("Id ", "---")):
            continue
        m = _LIST_ROW.match(line)
        if m:
            out.append({"id": m.group(1), "name": m.group(2), "state": m.group(3), "running": m.group(3) == "running"})
    return out


def parse_cpu_flag(cpuinfo: str) -> str:
    """« vmx » (Intel VT-x) ou « svm » (AMD-V) dans les drapeaux du processeur, sinon ""."""
    for line in cpuinfo.splitlines():
        if line.startswith("flags"):
            flags = set(line.split(":", 1)[-1].split())
            return "vmx" if "vmx" in flags else "svm" if "svm" in flags else ""
    return ""


def ovmf_installed(root: Path = Path("/usr/share")) -> bool:
    return any(root.glob("edk2*/**/OVMF_CODE*")) if root.is_dir() else False


def snapshot() -> dict:
    try:
        cpu = parse_cpu_flag(Path("/proc/cpuinfo").read_text())
        cpuinfo = True
    except OSError:
        cpu, cpuinfo = "", False
    detect = _run(["systemd-detect-virt"])
    lst = _run(["virsh", "-c", URI, "list", "--all"])
    return {
        "kvmDev": os.path.exists("/dev/kvm"),
        "kvmAccess": os.access("/dev/kvm", os.R_OK | os.W_OK),
        "cpuinfo": cpuinfo, "cpuFlag": cpu,
        "guest": detect.stdout.strip() if detect and detect.stdout.strip() not in ("", "none") else "",
        "virsh": lst is not None,
        "virshError": "" if lst is None or lst.returncode == 0 else (lst.stderr.strip()[-400:] or str(lst.returncode)),
        "vms": parse_virsh_list(lst.stdout) if lst and lst.returncode == 0 else [],
        "virtInstall": shutil.which("virt-install") is not None,
        "virtManager": shutil.which("virt-manager") is not None,
        "ovmf": ovmf_installed(),
    }


def virt_install_argv(name: str, iso: str, ram_mib: int, cpus: int, disk_gb: int, uefi: bool) -> list[str]:
    if not NAME_RE.match(name) or not os.path.isabs(iso) or not iso.lower().endswith(".iso"):
        raise ValueError(name)
    if not (256 <= ram_mib <= 1_048_576 and 1 <= cpus <= 256 and 1 <= disk_gb <= 65_536):
        raise ValueError((ram_mib, cpus, disk_gb))
    argv = ["virt-install", "--connect", URI, "--name", name, "--memory", str(ram_mib), "--vcpus", str(cpus),
            "--disk", f"size={disk_gb}", "--cdrom", iso, "--osinfo", "detect=on,require=off", "--noautoconsole"]
    return argv + (["--boot", "uefi"] if uefi else [])


class VirtBridge(QObject):
    changed = Signal()

    def __init__(self, actions: ActionQueue, parent=None):
        super().__init__(parent)
        self._actions = actions
        self._data: dict = {}
        self._snaps: dict[str, list[str]] = {}
        self._loading = False
        self._error = ""

    @Property("QVariantMap", notify=changed)
    def data(self):
        return self._data

    @Property("QVariantMap", notify=changed)
    def snapshots(self):
        return self._snaps

    @Property(bool, notify=changed)
    def loading(self):
        return self._loading

    @Property(str, notify=changed)
    def error(self):
        return self._error

    @Slot()
    def refresh(self):
        if self._loading:
            return
        self._loading, self._error = True, ""
        self.changed.emit()
        run_async(snapshot, self._done, self._fail)

    def _done(self, d):
        self._data, self._loading = d, False
        self.changed.emit()

    def _fail(self, msg):
        self._loading, self._error = False, msg
        self.changed.emit()

    def _known(self, name: str) -> bool:
        return any(v["name"] == name for v in self._data.get("vms", []))

    @Slot(str, str)
    def act(self, action: str, name: str):
        """start / shutdown / destroy (arrêt forcé, confirmé côté interface)."""
        if action not in ("start", "shutdown", "destroy") or not self._known(name):
            return
        self._actions.propose(tr(f"virt_{action}_title", name),
                              [(["virsh", "-c", URI, action, name], tr(f"virt_why_{action}"))],
                              lambda ok: self.refresh())

    @Slot(str)
    def listSnapshots(self, name: str):
        if not self._known(name):
            return

        def work():
            p = _run(["virsh", "-c", URI, "snapshot-list", name, "--name"])
            return name, [l.strip() for l in p.stdout.splitlines() if l.strip()] if p and p.returncode == 0 else []
        run_async(work, self._snaps_done, self._fail)

    def _snaps_done(self, res):
        name, snaps = res
        self._snaps = dict(self._snaps, **{name: snaps})
        self.changed.emit()

    @Slot(str, str, result=str)
    def createSnapshot(self, name: str, snap: str) -> str:
        snap = snap.strip()
        if not self._known(name) or not NAME_RE.match(snap):
            return tr("virt_bad_name")
        self._actions.propose(tr("virt_snap_title", name),
                              [(["virsh", "-c", URI, "snapshot-create-as", "--domain", name, "--name", snap],
                                tr("virt_why_snap", snap))], lambda ok: self.listSnapshots(name))
        return ""

    @Slot(str, str, int, int, int, bool, result=str)
    def createVm(self, name: str, iso_url: str, ram_mib: int, cpus: int, disk_gb: int, uefi: bool) -> str:
        iso = QUrl(iso_url).toLocalFile() if iso_url.startswith("file:") else iso_url
        try:
            argv = virt_install_argv(name.strip(), iso, ram_mib, cpus, disk_gb, uefi)
        except ValueError:
            return tr("virt_bad_form")
        if not os.path.isfile(iso):
            return tr("virt_bad_form")
        self._actions.propose(tr("virt_create_title", name.strip()), [(argv, tr("virt_why_create"))],
                              lambda ok: self.refresh())
        return ""

    @Slot()
    def startLibvirt(self):
        self._actions.propose(tr("virt_libvirt_title"), [pkg.service_command("enable", "libvirtd.service")],
                              lambda ok: self.refresh())

    @Slot(result=bool)
    def openManager(self) -> bool:
        return bool(QProcess.startDetached("virt-manager", [])[0])
