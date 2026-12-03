"""Démarrage commun des applications Sunflower (QML + ponts Python).

    python applications/<app>/main.py [--theme light|dark|high-contrast] [--reduce-motion]
                                      [--screenshot fichier.png] [--page N]
"""
from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path
from typing import Callable

from . import i18n, paths

paths.ensure_core()

from PySide6.QtCore import QCoreApplication, QEvent, QObject, QTimer, QUrl  # noqa: E402
from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication, QIcon  # noqa: E402
from PySide6.QtQml import (QJSEngine, QQmlApplicationEngine, QQmlPropertyMap,  # noqa: E402
                           qmlRegisterSingletonType)
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

from .native import Native, ThemeIconProvider  # noqa: E402
from .tasks import ActionQueue  # noqa: E402

_registered: dict[str, QObject] = {}


def parser(description: str) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--theme", choices=["auto", "light", "dark", "high-contrast"], default="auto")
    ap.add_argument("--reduce-motion", action="store_true", default=None)
    ap.add_argument("--screenshot", metavar="PNG", help="capture la fenêtre puis quitte (tests)")
    ap.add_argument("--page", type=int, default=None, help="page affichée au démarrage")
    ap.add_argument("--lang", default=None)
    return ap


def ensure_app(app_id: str = "org.sunflower.app", name: str = "Sunflower") -> QGuiApplication:
    app = QGuiApplication.instance()
    if app is None:
        QQuickStyle.setStyle("Basic")         # style entièrement redessiné par le module Sunflower
        app = QGuiApplication(sys.argv[:1])
    app.setOrganizationName("Sunflower OS")
    app.setApplicationName(name)
    app.setDesktopFileName(app_id)
    return app


def _singletons(args) -> tuple[Native, QQmlPropertyMap]:
    """Enregistre une seule fois (par processus) les singletons Native et Tr."""
    if "Native" not in _registered:
        native = Native(None if args.theme == "auto" else args.theme, args.reduce_motion)
        fams = set(QFontDatabase.families())
        sans = native.font["sans"]
        if sans in fams:
            f = QFont(sans); f.setPixelSize(int(native.font["size"]["body"]))
            QGuiApplication.setFont(f)
        with warnings.catch_warnings():     # PySide6 n'expose que le constructeur marqué obsolète
            warnings.simplefilter("ignore", DeprecationWarning)
            trmap = QQmlPropertyMap()
        # Un même objet partagé par tous les moteurs du processus (tests) : propriété C++/Python,
        # jamais détruit par un moteur QML.
        def provide(obj):
            def cb(engine):
                QJSEngine.setObjectOwnership(obj, QJSEngine.CppOwnership)
                return obj
            return cb
        qmlRegisterSingletonType(Native, "Sunflower.Native", 1, 0, "Native", provide(native))
        qmlRegisterSingletonType(QQmlPropertyMap, "Sunflower.Native", 1, 0, "Tr", provide(trmap))
        _registered.update(Native=native, Tr=trmap)
    native, trmap = _registered["Native"], _registered["Tr"]
    if args.theme != "auto":
        native.scheme = args.theme
    if args.reduce_motion is not None:
        native.reduceMotion = args.reduce_motion
    for k, v in i18n.load(args.lang).items():
        trmap.insert(k, v)
    return native, trmap


def mono_family() -> str:
    fams = set(QFontDatabase.families())
    for f in ("JetBrains Mono", "Noto Sans Mono", "DejaVu Sans Mono", "Menlo"):
        if f in fams:
            return f
    return QFontDatabase.systemFont(QFontDatabase.FixedFont).family()


def create(app_id: str, name: str, qml: Path, build: Callable, args) -> tuple:
    """Crée l'application, les ponts et charge le QML. Retourne (app, engine, ctx, warnings)."""
    app = ensure_app(app_id, name)
    icon = QIcon.fromTheme(app_id.replace("org.sunflower.", "sunflower-"))
    if not icon.isNull():
        app.setWindowIcon(icon)
    native, _ = _singletons(args)
    actions = ActionQueue()
    ctx = dict(build(args, native, actions) or {})
    ctx.setdefault("actions", actions)
    ctx.setdefault("sunflowerLogoUrl", paths.logo_url())
    native.set_mono(mono_family())
    engine = QQmlApplicationEngine()
    warnings: list[str] = []
    engine.warnings.connect(lambda ws: warnings.extend(w.toString() for w in ws))
    for p in paths.qml_import_paths():
        engine.addImportPath(p)
    engine.addImageProvider("sficon", ThemeIconProvider())
    for k, v in ctx.items():
        engine.rootContext().setContextProperty(k, v)
    engine.load(QUrl.fromLocalFile(str(qml)))
    roots = engine.rootObjects()
    if roots and args.page is not None:
        roots[0].setProperty("currentPage", args.page)
    return app, engine, ctx, warnings


def grab(engine, path: str) -> bool:
    roots = engine.rootObjects()
    if not roots:
        return False
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return roots[0].grabWindow().save(path)


def run(app_id: str, name: str, qml: Path, build: Callable, argv=None, ap: argparse.ArgumentParser | None = None,
        pre: Callable | None = None) -> int:
    ap = ap or parser(name)
    args = ap.parse_args(argv if argv is not None else sys.argv[1:])
    if pre is not None:
        early = pre(args)
        if early is not None:
            return early
    app, engine, ctx, warnings = create(app_id, name, qml, build, args)
    if not engine.rootObjects():
        print("\n".join(warnings) or "Échec du chargement QML", file=sys.stderr)
        return 1
    if args.screenshot:
        def shot():
            ok = grab(engine, args.screenshot)
            print(("capture : " if ok else "échec capture : ") + args.screenshot)
            app.quit()
        QTimer.singleShot(1500, shot)
    rc = app.exec()
    destroy(engine)
    del ctx           # les ponts survivent au moteur QML : pas d'erreurs « null » à la fermeture
    return rc


def destroy(engine) -> None:
    """Détruit le moteur QML tout de suite (avant les ponts qu'il référence)."""
    import shiboken6
    QCoreApplication.processEvents()
    if shiboken6.isValid(engine):
        shiboken6.delete(engine)          # supprime aussi les objets racine
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    QCoreApplication.processEvents()
