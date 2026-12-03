"""Objet `Native` exposé au QML (singleton du module `Sunflower.Native`) :
jetons de design, schéma (clair / sombre / contraste élevé), réduction des animations,
icônes du thème système."""
from __future__ import annotations

import configparser
import os
from pathlib import Path

from PySide6.QtCore import Property, QObject, QSize, Qt, Signal, Slot
from PySide6.QtGui import QGuiApplication, QIcon, QPixmap
from PySide6.QtQuick import QQuickImageProvider

from . import tokens as _tokens

SCHEME_ALIASES = {"high-contrast": "high_contrast", "hc": "high_contrast", "contrast": "high_contrast"}


def system_reduce_motion() -> bool:
    """Plasma : AnimationDurationFactor = 0 dans kdeglobals (posé par core.appearance)."""
    if os.environ.get("SUNFLOWER_REDUCE_MOTION") in ("1", "true", "yes"):
        return True
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    cp = configparser.ConfigParser(strict=False, interpolation=None)
    try:
        cp.read(Path(base) / "kdeglobals", encoding="utf-8")
        return float(cp.get("KDE", "AnimationDurationFactor", fallback="1")) == 0.0
    except (configparser.Error, ValueError, OSError):
        return False


def system_scheme() -> str:
    env = os.environ.get("SUNFLOWER_THEME")
    if env:
        return SCHEME_ALIASES.get(env, env)
    app = QGuiApplication.instance()
    if app is not None:
        try:
            if app.styleHints().colorScheme() == Qt.ColorScheme.Dark:
                return "dark"
        except AttributeError:
            pass
    return "light"


class Native(QObject):
    changed = Signal()

    def __init__(self, scheme: str | None = None, reduce_motion: bool | None = None, parent=None):
        super().__init__(parent)
        self._tokens, self._tokens_path = _tokens.load()
        s = SCHEME_ALIASES.get(scheme or "", scheme) if scheme and scheme != "auto" else system_scheme()
        self._scheme = s if s in _tokens.SCHEMES else "light"
        self._reduce = system_reduce_motion() if reduce_motion is None else bool(reduce_motion)
        self._mono = ""

    @Property(str, notify=changed)
    def scheme(self):
        return self._scheme

    @scheme.setter
    def scheme(self, v):
        v = SCHEME_ALIASES.get(v, v)
        if v in _tokens.SCHEMES and v != self._scheme:
            self._scheme = v
            self.changed.emit()

    @Property(bool, notify=changed)
    def reduceMotion(self):
        return self._reduce

    @reduceMotion.setter
    def reduceMotion(self, v):
        if bool(v) != self._reduce:
            self._reduce = bool(v)
            self.changed.emit()

    @Property("QVariantMap", notify=changed)
    def palette(self):
        return self._tokens["colors"][self._scheme]

    @Property("QVariantMap", constant=True)
    def palettes(self):
        return self._tokens["colors"]

    @Property("QVariantMap", constant=True)
    def radius(self):
        return self._tokens["radius"]

    @Property("QVariantMap", constant=True)
    def spacing(self):
        return self._tokens["spacing"]

    @Property("QVariantMap", constant=True)
    def duration(self):
        return self._tokens["duration"]

    @Property("QVariantMap", constant=True)
    def font(self):
        return self._tokens["font"]

    @Property(str, notify=changed)
    def monoFamily(self):
        return self._mono

    def set_mono(self, family: str):
        self._mono = family
        self.changed.emit()

    @Property(str, constant=True)
    def tokensPath(self):
        return self._tokens_path or ""

    @Slot(str, result=bool)
    def hasIcon(self, name: str) -> bool:
        return bool(name) and QIcon.hasThemeIcon(name)


class ThemeIconProvider(QQuickImageProvider):
    """image://sficon/<nom> → icône du thème système (Breeze sous Plasma)."""

    def __init__(self):
        super().__init__(QQuickImageProvider.Pixmap)

    def requestPixmap(self, id_, size, requested):
        edge = max(requested.width(), requested.height(), 16) if requested.isValid() else 32
        icon = QIcon.fromTheme(id_.split("?")[0])
        pm = icon.pixmap(QSize(edge, edge)) if not icon.isNull() else QPixmap(1, 1)
        if icon.isNull():
            pm.fill(Qt.transparent)
        if size is not None:
            size.setWidth(pm.width()); size.setHeight(pm.height())
        return pm
