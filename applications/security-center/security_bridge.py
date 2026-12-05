"""Security Center : état de sécurité lu sur le système (aucun score inventé), audit Lynis, ClamAV.

Lectures sans privilège en arrière-plan ; tout ce qui demande root (détail du pare-feu, Lynis
complet, mise à jour des signatures ClamAV) passe par pkexec après aperçu de la commande.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

from sunflower_ui import paths
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import ActionQueue, run_async

paths.ensure_core()
from sunflower_core import pkg, update  # noqa: E402

# nom, programme, service systemd, commande de détail
FIREWALLS = [
    ("ufw", "ufw", "ufw.service", ["pkexec", "ufw", "status", "verbose"]),
    ("firewalld", "firewall-cmd", "firewalld.service", ["firewall-cmd", "--list-all"]),
    ("nftables", "nft", "nftables.service", ["pkexec", "nft", "list", "ruleset"]),
]
LOOPBACK = ("127.", "[::1]", "::1", "localhost")


def _run(argv: list[str], timeout: int = 20) -> subprocess.CompletedProcess | None:
    if not shutil.which(argv[0]):
        return None
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                              env=dict(os.environ, LC_ALL="C"))  # sorties non traduites : analysables
    except (OSError, subprocess.TimeoutExpired):
        return None


def parse_failed_units(text: str) -> list[str]:
    """`systemctl --failed --plain --no-legend` : « ● nom.service loaded failed failed Description »."""
    out = []
    for line in text.splitlines():
        parts = line.replace("●", " ").split()
        if parts:
            out.append(parts[0])
    return out


_PROC = re.compile(r'users:\(\("([^"]+)"')


def parse_ss(text: str) -> list[dict]:
    """`ss -tulpnH` : netid état recv-q send-q local pair [processus]."""
    out = []
    for line in text.splitlines():
        f = line.split()
        if len(f) < 6:
            continue
        local = f[4]
        host = local.rsplit(":", 1)[0]
        m = _PROC.search(line)
        out.append({"proto": f[0], "local": local, "port": local.rsplit(":", 1)[-1],
                    "process": m.group(1) if m else "",
                    "loopback": host.split("%")[0].startswith(LOOPBACK)})
    return sorted(out, key=lambda p: (p["loopback"], int(p["port"]) if p["port"].isdigit() else 0))


def parse_group_members(line: str) -> list[str]:
    """`getent group wheel` → « wheel:x:998:alice,bob »."""
    parts = line.strip().split(":")
    return [u for u in parts[3].split(",") if u] if len(parts) >= 4 else []


def parse_lsblk_crypt(text: str) -> list[str]:
    """`lsblk -rno NAME,TYPE` → volumes de type « crypt » (LUKS ouverts)."""
    return [f[0] for f in (l.split() for l in text.splitlines()) if len(f) >= 2 and f[1] == "crypt"]


def parse_last(text: str, limit: int = 10) -> list[str]:
    lines = [l.rstrip() for l in text.splitlines() if l.strip() and not l.startswith(("wtmp", "btmp", "wtmpdb"))]
    return lines[:limit]


def check_updates() -> dict:
    if not shutil.which("checkupdates"):
        return {"available": False, "count": 0, "error": ""}
    p = _run(["checkupdates"], timeout=120)
    if p is None or p.returncode not in (0, 2):     # 2 = aucune mise à jour
        return {"available": True, "count": 0, "error": (p.stderr.strip()[-300:] if p else "") or tr("sec_updates_error")}
    return {"available": True, "count": len(pkg.parse_checkupdates(p.stdout)), "error": ""}


def snapshot() -> dict:
    fw = []
    for name, prog, svc, _ in FIREWALLS:
        if shutil.which(prog):
            p = _run(["systemctl", "is-active", svc])
            fw.append({"name": name, "active": bool(p) and p.stdout.strip() == "active"})
    failed = _run(["systemctl", "--failed", "--plain", "--no-legend"])
    ss = _run(["ss", "-tulpnH"])
    wheel = _run(["getent", "group", "wheel"])
    lsblk = _run(["lsblk", "-rno", "NAME,TYPE"])
    last = _run(["last", "-n", "10", "-w"])
    ok = lambda p: p is not None and p.returncode == 0  # noqa: E731
    return {
        "updates": check_updates(),
        "firewalls": fw,
        "systemd": failed is not None,
        "failed": parse_failed_units(failed.stdout) if ok(failed) else [],
        "ss": ok(ss),
        "ports": parse_ss(ss.stdout) if ok(ss) else [],
        "sudoers": parse_group_members(wheel.stdout) if ok(wheel) else [],
        "getent": wheel is not None,
        "lsblk": ok(lsblk),
        "crypt": parse_lsblk_crypt(lsblk.stdout) if ok(lsblk) else [],
        "last": parse_last(last.stdout) if ok(last) else [],
        "lastAvailable": ok(last),
        "lynis": shutil.which("lynis") is not None,
        "clamscan": shutil.which("clamscan") is not None,
        "freshclam": shutil.which("freshclam") is not None,
    }


class SecurityBridge(QObject):
    changed = Signal()

    def __init__(self, actions: ActionQueue, parent=None):
        super().__init__(parent)
        self._actions = actions
        self._data: dict = {}
        self._loading = False
        self._error = ""

    @Property("QVariantMap", notify=changed)
    def data(self):
        return self._data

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

    @Slot()
    def update(self):
        self._actions.propose(tr("updates_title"), update.commands(gui=True), lambda ok: self.refresh())

    @Slot(str)
    def firewallDetails(self, name: str):
        argv = next((d for n, _, _, d in FIREWALLS if n == name), None)
        if argv:
            self._actions.propose(tr("sec_fw_title", name), [(argv, tr("sec_why_fw"))])

    @Slot()
    def lynisAudit(self):
        self._actions.propose(tr("sec_lynis_title"),
                              [(["pkexec", "lynis", "audit", "system", "--quick", "--no-colors"], tr("sec_why_lynis"))])

    @Slot()
    def freshclam(self):
        self._actions.propose(tr("sec_freshclam_title"), [(["pkexec", "freshclam"], tr("sec_why_freshclam"))])

    @Slot(str, result=bool)
    def clamScan(self, url: str) -> bool:
        folder = QUrl(url).toLocalFile() if url.startswith("file:") else url
        if not os.path.isabs(folder):
            return False
        return self._actions.propose(tr("sec_clam_title"), [(["clamscan", "-r", "-i", folder], tr("sec_why_clam", folder))])
