"""CLI `sunflower` : accès en ligne de commande à toutes les fonctions de sunflower-core."""
from __future__ import annotations

import argparse
import getpass
import json
import sys
from pathlib import Path

from . import __version__, ai, appearance, doctor, drivers, hw, modules, pkg, update, guard


def _gb(b: int | None) -> str:
    return f"{b / 1e9:.1f} Go" if b else "inconnu"


def cmd_hw(a):
    h = hw.detect()
    if a.json:
        print(json.dumps(h.to_dict(), indent=2, ensure_ascii=False)); return 0
    print(f"CPU      : {h.cpu_model or 'inconnu'} ({h.cpu_threads or '?'} threads)")
    print(f"RAM      : {_gb(h.ram_bytes)}")
    print(f"Virtuel  : {h.virtualization or 'inconnu'}")
    for g in h.gpus:
        kind = {True: "intégré", False: "dédié", None: "type ?"}[g.integrated]
        print(f"GPU      : [{g.vendor}] {g.name or g.vendor_id + ':' + g.device_id} — {kind}, pilote {g.driver or 'aucun'}")
    if not h.gpus:
        print("GPU      : aucun détecté")
    print(f"Hybride  : {'oui' if h.hybrid else 'non'}")
    return 0


def cmd_drivers(a):
    h = hw.detect()
    if a.verify:
        ok = True
        for g, good, msg in drivers.verify(h):
            print(f"{'✔' if good else '✘'} {g.name or g.slot} : {msg}"); ok &= good
        return 0 if ok else 1
    p = drivers.plan(h)
    print(p.summary, f"(confiance : {p.confidence})")
    for n in p.notes: print("  •", n)
    if p.packages: print("Paquets concernés :", " ".join(p.packages))
    if p.command:
        print("Commande :", " ".join(p.command))
        if a.apply:
            import subprocess
            return subprocess.call(p.command)
        print("(ajoutez --apply pour l'exécuter)")
    return 0


def cmd_modules(a):
    mods = modules.load_all()
    if a.action == "list":
        for m in mods.values():
            state = ""
            if m.repo and pkg.is_installed(m.repo[0]):
                state = " [installé]"
            print(f"{m.id:16} {m.name}{state}\n{'':16} {m.description}")
        return 0
    if a.action == "profiles":
        for k, p in modules.load_profiles().items():
            print(f"{k:14} {p.name} : {', '.join(p.modules)}")
        return 0
    if a.module not in mods:
        print(f"Module inconnu : {a.module}", file=sys.stderr); return 2
    m = mods[a.module]
    vendors = {g.vendor for g in hw.detect().gpus}
    cmds = (pkg.install_commands(m, vendors, include_aur=a.aur, user=getpass.getuser())
            if a.action == "install" else pkg.remove_commands(m))
    if m.aur and not a.aur and a.action == "install":
        print(f"Note : paquets AUR non inclus ({', '.join(m.aur)}). --aur pour les ajouter (non vérifiés).")
    for c in cmds:
        print(f"# {c.why}\n{c}")
    for n in m.notes: print("ℹ", n)
    if not a.yes:
        print("\n(simulation — ajoutez --yes pour exécuter)"); return 0
    for c in cmds:
        r = pkg.run(c)
        print(("✔ " if r.returncode == 0 else "✘ ") + c.why)
        if r.returncode:
            print(r.stderr[-2000:]); return r.returncode
    return 0


def cmd_ai(a):
    h = hw.detect()
    vram = int(a.vram * 1e9) if a.vram else None
    print(f"Accélération possible : {ai.backend_for(h)}")
    print(f"RAM : {_gb(h.ram_bytes)} · VRAM : {_gb(vram)} {'(indiquée)' if vram else '(non fournie : --vram)'}")
    print("Besoins mémoire = estimations (poids q4_K_M + cache KV 4k + marge).")
    for r in ai.recommend(h, vram):
        print(f"  {r.target:9} {r.model.tag:20} ~{_gb(r.need_bytes):>8}  {r.model.use}")
    return 0


def cmd_doctor(a):
    secs, finds = doctor.collect()
    md = doctor.report_markdown(secs, finds)
    if a.output:
        Path(a.output).write_text(md); print(f"Rapport écrit : {a.output}")
    else:
        print(md)
    return 0


def cmd_appearance(a):
    cmds = appearance.commands(theme=a.theme, dock_edge=a.dock, dock_size=a.dock_size,
                               dock_autohide=a.autohide, reduce_motion=a.reduce_motion, accent=a.accent)
    if not cmds:
        print("Rien à changer."); return 0
    for label, ok, msg in appearance.apply(cmds):
        print(("✔ " if ok else "✘ ") + label + (f" — {msg}" if msg and not ok else ""))
    return 0


def cmd_update(a):
    todo = update.pending()
    if todo is None:
        print("Impossible de vérifier (checkupdates absent ou réseau indisponible).")
    elif not todo:
        print("Le système est à jour.")
    else:
        print(f"{len(todo)} mise(s) à jour disponible(s) :")
        for name, old, new in todo: print(f"  {name:32} {old} → {new}")
    if a.check:
        return 0
    if todo == [] and not a.yes:
        return 0
    import subprocess
    for c in update.commands(gui=a.yes):
        print(f"\n# {c.why}\n{c}")
        code = subprocess.call(c.argv)
        if code:
            print(f"✘ échec (code {code})"); return code
    if update.reboot_required():
        print("\nRedémarrez pour utiliser le nouveau noyau.")
    return 0


def cmd_guard(a):
    if a.action == "status":
        st = guard.status()
        if st is None:
            print("Outil absent (pas sur Sunflower OS ?)"); return 1
        print(f"Disque chiffré : {'oui' if st['encrypted'] else 'non'}")
        print(f"Effacement après échecs : {'activé, ' + str(st['max']) + ' essais' if st['enabled'] else 'désactivé'}")
        return 0
    c = guard.command(a.action == "enable", a.max)
    if a.action == "enable" and not a.yes:
        print(f"ATTENTION : après {a.max} mots de passe de disque faux d'affilée au démarrage, les clés de\n"
              "chiffrement seront détruites. TOUTES les données seront perdues, sans retour possible.\n"
              "Faites des sauvegardes. Relancez avec --yes pour confirmer.")
        return 0
    import subprocess
    return subprocess.call(c.argv)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sunflower", description="Outils système de Sunflower OS")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("hw", help="matériel détecté"); s.add_argument("--json", action="store_true"); s.set_defaults(f=cmd_hw)
    s = sub.add_parser("drivers", help="pilotes graphiques recommandés")
    s.add_argument("--apply", action="store_true"); s.add_argument("--verify", action="store_true"); s.set_defaults(f=cmd_drivers)
    s = sub.add_parser("modules", help="modules optionnels")
    s.add_argument("action", choices=["list", "profiles", "install", "remove"])
    s.add_argument("module", nargs="?"); s.add_argument("--aur", action="store_true")
    s.add_argument("--yes", action="store_true"); s.set_defaults(f=cmd_modules)
    s = sub.add_parser("ai", help="modèles d'IA locale adaptés"); s.add_argument("--vram", type=float, help="VRAM en Go")
    s.set_defaults(f=cmd_ai)
    s = sub.add_parser("doctor", help="rapport de diagnostic"); s.add_argument("-o", "--output"); s.set_defaults(f=cmd_doctor)
    s = sub.add_parser("appearance", help="apparence du bureau")
    s.add_argument("--theme", choices=list(appearance.THEMES)); s.add_argument("--accent")
    s.add_argument("--dock", choices=sorted(appearance.DOCK_EDGES)); s.add_argument("--dock-size", type=int)
    s.add_argument("--autohide", action=argparse.BooleanOptionalAction, default=None)
    s.add_argument("--reduce-motion", action=argparse.BooleanOptionalAction, default=None)
    s.set_defaults(f=cmd_appearance)
    s = sub.add_parser("update", help="mettre à jour le système (sans réinstaller)")
    s.add_argument("--check", action="store_true", help="lister seulement")
    s.add_argument("--yes", action="store_true", help="sans confirmation pacman")
    s.set_defaults(f=cmd_update)
    s = sub.add_parser("guard", help="effacement du disque chiffré après N mots de passe faux")
    s.add_argument("action", choices=["status", "enable", "disable"])
    s.add_argument("--max", type=int, default=5, help="nombre d'échecs d'affilée (3 à 20)")
    s.add_argument("--yes", action="store_true", help="confirmer l'activation")
    s.set_defaults(f=cmd_guard)
    a = ap.parse_args(argv)
    if a.cmd == "modules" and a.action in ("install", "remove") and not a.module:
        ap.error("nom de module requis")
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
