"""Network Center : interfaces (ip -j), DNS (resolvectl), Wi-Fi et VPN (nmcli -t), diagnostics.

Lecture seule en arrière-plan ; les diagnostics (ping, traceroute/mtr, dig, iperf3) et l'activation
VPN passent par l'ActionQueue : la commande exacte est montrée avant d'être lancée.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from PySide6.QtCore import Property, QObject, QProcess, Signal, Slot

from sunflower_ui import paths
from sunflower_ui.i18n import tr
from sunflower_ui.tasks import ActionQueue, run_async

paths.ensure_core()
from sunflower_core import kcm  # noqa: E402

# Nom d'hôte, IPv4 ou IPv6 ; jamais d'option « -… » (l'hôte est passé en argument).
HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.:%_-]{0,252}$")
DIAG_TOOLS = ("ping", "traceroute", "mtr", "dig", "iperf3")
VPN_TYPES = ("vpn", "wireguard")


def _out(argv: list[str], timeout: int = 15) -> str | None:
    """Sortie standard si le programme existe et réussit, sinon None (« non disponible »)."""
    if not shutil.which(argv[0]):
        return None
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                              env=dict(os.environ, LC_ALL="C"))  # sorties non traduites : analysables
    except (OSError, subprocess.TimeoutExpired):
        return None
    return p.stdout if p.returncode == 0 else None


def parse_ip_addr(text: str) -> list[dict]:
    out = []
    for i in json.loads(text or "[]"):
        addrs = [f"{a['local']}/{a.get('prefixlen', '')}" for a in i.get("addr_info", []) if a.get("local")]
        out.append({"name": i.get("ifname", ""), "state": i.get("operstate", ""),
                    "mac": i.get("address", ""), "addrs": addrs})
    return out


def parse_ip_route(text: str) -> list[dict]:
    return [{"gateway": r.get("gateway", ""), "dev": r.get("dev", "")}
            for r in json.loads(text or "[]") if r.get("dst") == "default"]


def parse_resolvectl_dns(text: str) -> list[dict]:
    """`resolvectl dns` : « Global: 1.1.1.1 » / « Link 2 (wlan0): 192.168.1.1 fe80::1 »."""
    out = []
    for line in text.splitlines():
        scope, sep, servers = line.partition(": ")
        if sep and servers.split():
            out.append({"scope": scope.strip(), "servers": servers.split()})
    return out


def parse_resolv_conf(text: str) -> list[dict]:
    servers = [l.split()[1] for l in text.splitlines() if l.startswith("nameserver") and len(l.split()) > 1]
    return [{"scope": "/etc/resolv.conf", "servers": servers}] if servers else []


def split_nmcli(line: str) -> list[str]:
    """Champs de `nmcli -t` : séparés par « : », « \\: » et « \\\\ » échappés."""
    fields, cur, esc = [], "", False
    for ch in line:
        if esc:
            cur, esc = cur + ch, False
        elif ch == "\\":
            esc = True
        elif ch == ":":
            fields.append(cur)
            cur = ""
        else:
            cur += ch
    fields.append(cur)
    return fields


def parse_wifi(text: str) -> list[dict]:
    """`nmcli -t -f IN-USE,SSID,SIGNAL,SECURITY dev wifi list`."""
    out = []
    for line in text.splitlines():
        f = split_nmcli(line)
        if len(f) >= 4:
            out.append({"active": f[0] == "*", "ssid": f[1], "signal": int(f[2]) if f[2].isdigit() else 0,
                        "security": f[3] if f[3] not in ("", "--") else ""})
    return sorted(out, key=lambda w: (not w["active"], -w["signal"]))


def parse_connections(text: str) -> list[dict]:
    """`nmcli -t -f NAME,TYPE,DEVICE,ACTIVE connection show` (TYPE : vpn, wireguard, 802-11-wireless…)."""
    out = []
    for line in text.splitlines():
        f = split_nmcli(line)
        if len(f) >= 4:
            out.append({"name": f[0], "type": f[1], "device": f[2], "active": f[3] == "yes"})
    return out


def snapshot() -> dict:
    addr, route = _out(["ip", "-j", "addr"]), _out(["ip", "-j", "route"])
    dns_txt = _out(["resolvectl", "dns"])
    if dns_txt is not None:
        dns, dns_src = parse_resolvectl_dns(dns_txt), "resolvectl dns"
    else:
        try:
            dns, dns_src = parse_resolv_conf(Path("/etc/resolv.conf").read_text()), "/etc/resolv.conf"
        except OSError:
            dns, dns_src = [], ""
    nm = shutil.which("nmcli") is not None
    wifi = _out(["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list"]) if nm else None
    conns = _out(["nmcli", "-t", "-f", "NAME,TYPE,DEVICE,ACTIVE", "connection", "show"]) if nm else None
    return {
        "ip": addr is not None,
        "interfaces": parse_ip_addr(addr) if addr else [],
        "routes": parse_ip_route(route) if route else [],
        "dns": dns, "dnsSource": dns_src,
        "nmcli": nm,
        "wifi": parse_wifi(wifi) if wifi else [],
        "vpns": [c for c in parse_connections(conns or "") if c["type"] in VPN_TYPES],
        "tools": {t: shutil.which(t) is not None for t in DIAG_TOOLS},
    }


def diag_command(kind: str, host: str, have=shutil.which) -> list[str]:
    host = host.strip()
    if not HOST_RE.match(host):
        raise ValueError(host)
    if kind == "ping":
        return ["ping", "-c", "4", host]
    if kind == "trace":
        return ["traceroute", host] if have("traceroute") or not have("mtr") else \
            ["mtr", "--report", "--report-cycles", "5", host]
    if kind == "dig":
        return ["dig", host]
    if kind == "iperf":
        return ["iperf3", "-c", host, "-t", "5"]
    raise ValueError(kind)


class NetworkBridge(QObject):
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

    @Slot(str, str, result=str)
    def diagnose(self, kind: str, host: str) -> str:
        """Propose le diagnostic ; renvoie un message d'erreur ou ""."""
        try:
            argv = diag_command(kind, host)
        except ValueError:
            return tr("net_bad_host")
        self._actions.propose(tr(f"net_diag_{kind}"), [(argv, tr(f"net_why_{kind}", host.strip()))])
        return ""

    @Slot(str, bool)
    def toggleVpn(self, name: str, active: bool):
        argv = ["nmcli", "connection", "down" if active else "up", "id", name]
        self._actions.propose(tr("net_vpn_title", name), [(argv, tr("net_vpn_why"))], lambda ok: self.refresh())

    @Property(bool, constant=True)
    def kcmAvailable(self):
        return kcm.open_command(kcm.KCMS["wifi"][0]) is not None

    @Slot(result=bool)
    def openKcm(self) -> bool:
        cmd = kcm.open_command(kcm.KCMS["wifi"][0])
        return bool(cmd) and bool(QProcess.startDetached(cmd[0], cmd[1:])[0])
