"""Chaînes d'interface centralisées.

Toutes les chaînes visibles vivent dans `strings_<langue>.py` (dictionnaire clé → texte).
Le français est la langue de référence ; une traduction = un nouveau fichier
`strings_<code>.py` avec les mêmes clés (les clés absentes retombent sur le français).
Paramètres au format Qt : %1, %2… (utilisables en QML avec `.arg()`).
"""
from __future__ import annotations

import importlib
import locale
import os

from . import strings_fr

_current: dict[str, str] = dict(strings_fr.STRINGS)


def detect_lang() -> str:
    for var in ("SUNFLOWER_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
        v = os.environ.get(var)
        if v:
            return v.split(".")[0].split("_")[0].lower()
    try:
        return (locale.getlocale()[0] or "fr").split("_")[0].lower()
    except (ValueError, TypeError):
        return "fr"


def load(lang: str | None = None) -> dict[str, str]:
    global _current
    table = dict(strings_fr.STRINGS)
    lang = lang or detect_lang()
    if lang != "fr":
        try:
            mod = importlib.import_module(f"{__package__}.strings_{lang}")
            table.update(getattr(mod, "STRINGS", {}))
        except ImportError:
            pass
    _current = table
    return table


def tr(key: str, *args) -> str:
    text = _current.get(key, key)
    for i, a in enumerate(args, 1):
        text = text.replace(f"%{i}", str(a))
    return text


def table() -> dict[str, str]:
    return _current
