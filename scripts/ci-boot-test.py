#!/usr/bin/env python3
"""Test de démarrage sans écran (CI) : lance l'ISO dans QEMU/KVM, prend une capture
par minute via QMP, échoue si QEMU s'arrête ou si l'écran reste uniforme (noir).

Usage : ci-boot-test.py ISO --mode uefi|bios --minutes 8 --out DOSSIER
Les captures (PPM → PNG si Pillow est là) servent à vérifier visuellement le résultat.
"""
import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

OVMF = ["/usr/share/OVMF/OVMF_CODE_4M.fd", "/usr/share/OVMF/OVMF_CODE.fd",
        "/usr/share/edk2/x64/OVMF_CODE.4m.fd", "/usr/share/edk2/x64/OVMF_CODE.fd"]


def qmp(sock_path: str, cmd: dict) -> dict:
    with socket.socket(socket.AF_UNIX) as s:
        s.connect(sock_path)
        f = s.makefile("rw")
        f.readline()  # bannière
        for c in ({"execute": "qmp_capabilities"}, cmd):
            f.write(json.dumps(c) + "\n"); f.flush()
            while True:
                r = json.loads(f.readline())
                if "return" in r or "error" in r:
                    break
        return r


KEYS = {" ": "spc", "-": "minus", "/": "slash", ">": "shift-dot", ";": "semicolon", "\n": "ret"}


def type_text(sock: str, text: str) -> None:
    for ch in text:
        key = KEYS.get(ch) or (f"shift-{ch.lower()}" if ch.isupper() else ch)
        qmp(sock, {"execute": "human-monitor-command", "arguments": {"command-line": f"sendkey {key}"}})
        time.sleep(0.15)


def dump_journal(sock: str) -> None:
    """Pas de bureau : dans la console de secours, envoie le journal vers le port série (serial.log)."""
    type_text(sock, "\n")
    time.sleep(5)
    type_text(sock, "systemctl --failed --no-pager >/dev/ttyS0; journalctl -b --no-pager >/dev/ttyS0\n")
    time.sleep(45)


def distinct_colors(ppm: Path) -> int:
    """Nombre de couleurs distinctes (échantillonnées) d'une image PPM P6."""
    data = ppm.read_bytes()
    parts = data.split(b"\n", 3)          # P6 / largeur hauteur / max / pixels
    pixels = parts[3]
    return len({pixels[i:i + 3] for i in range(0, len(pixels) - 3, 3 * 97)})


def _self_check() -> None:
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        black = Path(d, "b.ppm"); black.write_bytes(b"P6\n100 100\n255\n" + bytes(30000))
        varied = Path(d, "v.ppm"); varied.write_bytes(b"P6\n100 100\n255\n" + bytes(range(256)) * 118)
        assert distinct_colors(black) == 1 and distinct_colors(varied) > 8


_self_check()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("iso"); ap.add_argument("--mode", choices=["uefi", "bios"], default="uefi")
    ap.add_argument("--minutes", type=int, default=8); ap.add_argument("--out", default="boot-shots")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    sock = str(out / "qmp.sock")
    disk = out / "disk.raw"              # disque vide (fichier creux) : l'installateur en exige un
    with disk.open("wb") as f:
        f.truncate(40 * 1024**3)
    args = ["qemu-system-x86_64", "-m", "6144", "-smp", "4", "-cdrom", a.iso, "-boot", "d",
            "-drive", f"file={disk},format=raw,if=virtio",
            "-device", "virtio-vga", "-display", "none", "-qmp", f"unix:{sock},server,nowait",
            "-serial", f"file:{out / 'serial.log'}",
            "-device", "virtio-net-pci,netdev=n0", "-netdev", "user,id=n0"]
    if os.path.exists("/dev/kvm"):
        # Pas « host » : un binaire compilé en -march=native y passerait et planterait ailleurs (SIGILL).
        args += ["-enable-kvm", "-cpu", "qemu64,+ssse3,+sse4.1,+sse4.2,+popcnt"]
    if a.mode == "uefi":
        code = next((p for p in OVMF if os.path.exists(p)), None)
        if not code:
            print("OVMF introuvable", file=sys.stderr); return 2
        args += ["-drive", f"if=pflash,format=raw,readonly=on,file={code}"]
    vm = subprocess.Popen(args)
    colors = 0
    try:
        for minute in range(1, a.minutes + 1):
            time.sleep(60)
            if vm.poll() is not None:
                print(f"ÉCHEC : QEMU s'est arrêté (code {vm.returncode}) à la minute {minute}"); return 1
            shot = out / f"{a.mode}-{minute:02d}min.ppm"
            qmp(sock, {"execute": "screendump", "arguments": {"filename": str(shot.resolve())}})
            colors = distinct_colors(shot)
            print(f"minute {minute} : capture {shot.name}, {colors} couleurs", flush=True)
        if colors < 8:
            dump_journal(sock)
    finally:
        vm.kill(); vm.wait()
        disk.unlink()
    if shutil.which("convert"):
        for p in out.glob("*.ppm"):
            subprocess.run(["convert", str(p), str(p.with_suffix(".png"))], check=False)
            p.unlink()
    if colors < 8:
        print("ÉCHEC : écran quasi uniforme à la fin (pas de bureau affiché ?)"); return 1
    print("OK : la VM tourne et affiche une image variée (vérifier les captures)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
