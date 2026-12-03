"""Chargement des jetons de design (assets/branding/tokens.json) avec valeurs de repli.

Pur Python (testable sans Qt). Le fichier peut être absent ou partiel : chaque clé
manquante reprend la valeur par défaut ci-dessous.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import paths

SCHEMES = ("light", "dark", "high_contrast")
COLOR_KEYS = ("accent", "accent_fg", "accent_text", "bg", "surface", "surface_alt", "text", "text_muted",
              "border", "focus", "selection", "success", "warning", "danger", "info")

DEFAULT_COLORS = {
    "light": {"accent": "#F5B700", "accent_fg": "#16181D", "accent_text": "#8A5800", "bg": "#F7F6F2",
              "surface": "#FFFFFF", "surface_alt": "#EFECE5", "text": "#16181D", "text_muted": "#5B5F68",
              "border": "#D8D4CB", "focus": "#4F5BD5", "selection": "#FBE3A1", "success": "#1B7A4A",
              "warning": "#8F5A00", "danger": "#BF2E24", "info": "#3A49C4"},
    "dark": {"accent": "#F5B700", "accent_fg": "#16181D", "accent_text": "#FFC933", "bg": "#16181D",
             "surface": "#1E2128", "surface_alt": "#262A32", "text": "#F3F1EC", "text_muted": "#A4A8B1",
             "border": "#323742", "focus": "#8C95FF", "selection": "#5A4300", "success": "#3DD68C",
             "warning": "#FFB547", "danger": "#FF6F61", "info": "#8C95FF"},
    "high_contrast": {"accent": "#FFD000", "accent_fg": "#000000", "accent_text": "#FFD000", "bg": "#000000",
                      "surface": "#000000", "surface_alt": "#121212", "text": "#FFFFFF", "text_muted": "#E8E8E8",
                      "border": "#FFFFFF", "focus": "#FFD000", "selection": "#FFD000", "success": "#5CFFB0",
                      "warning": "#FFD000", "danger": "#FF8A80", "info": "#A8B2FF"},
}
DEFAULT_RADIUS = {"xs": 4, "sm": 6, "md": 10, "lg": 14, "xl": 20, "window": 12, "pill": 999}
DEFAULT_SPACING = {"1": 4, "2": 8, "3": 12, "4": 16, "5": 20, "6": 24, "8": 32, "10": 40, "12": 48}
DEFAULT_DURATION = {"instant": 80, "fast": 140, "normal": 220, "slow": 320, "emphasis": 480}
DEFAULT_FONT = {"sans": "Inter", "mono": "JetBrains Mono",
                "size": {"caption": 11, "small": 12, "body": 13, "body_large": 15, "title": 17,
                         "headline": 22, "display": 32}}


def load_raw(candidates: list[Path] | None = None) -> tuple[dict, str | None]:
    """Retourne (données, chemin utilisé) ; ({}, None) si aucun fichier lisible."""
    for p in candidates if candidates is not None else paths.tokens_candidates():
        try:
            return json.loads(Path(p).read_text(encoding="utf-8")), str(p)
        except (OSError, ValueError):
            continue
    return {}, None


def _num_map(src, default: dict) -> dict:
    out = dict(default)
    if isinstance(src, dict):
        for k, v in src.items():
            if isinstance(v, (int, float)):
                out[str(k)] = v
    elif isinstance(src, (int, float)):        # un seul nombre : rayon/espacement « md »
        out["md"] = src
    return out


def resolve(raw: dict) -> dict:
    """Fusionne le fichier avec les valeurs par défaut → structure complète et plate."""
    colors = {}
    rc = raw.get("color", {}) if isinstance(raw.get("color"), dict) else {}
    for s in SCHEMES:
        merged = dict(DEFAULT_COLORS[s])
        src = rc.get(s, {})
        if isinstance(src, dict):
            merged.update({k: v for k, v in src.items() if isinstance(v, str) and v.startswith("#")})
        colors[s] = merged
    motion = raw.get("motion", {}) if isinstance(raw.get("motion"), dict) else {}
    font = raw.get("font", {}) if isinstance(raw.get("font"), dict) else {}
    sizes = dict(DEFAULT_FONT["size"])
    if isinstance(font.get("size"), dict):
        sizes.update({k: v for k, v in font["size"].items() if isinstance(v, (int, float))})
    return {
        "colors": colors,
        "radius": _num_map(raw.get("radius"), DEFAULT_RADIUS),
        "spacing": _num_map(raw.get("spacing"), DEFAULT_SPACING),
        "duration": _num_map(motion.get("duration"), DEFAULT_DURATION),
        "font": {"sans": font.get("sans") if isinstance(font.get("sans"), str) else DEFAULT_FONT["sans"],
                 "mono": font.get("mono") if isinstance(font.get("mono"), str) else DEFAULT_FONT["mono"],
                 "size": sizes},
    }


def load(candidates: list[Path] | None = None) -> tuple[dict, str | None]:
    raw, used = load_raw(candidates)
    return resolve(raw), used
