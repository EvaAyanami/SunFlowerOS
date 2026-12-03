"""Manifestes de modules optionnels (TOML) : source unique pour l'installateur,
le Welcome Center, le Software Center et la CLI."""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

SEARCH_PATHS = [
    os.environ.get("SUNFLOWER_MODULES_DIR", ""),
    "/usr/share/sunflower/modules",
    str(Path(__file__).resolve().parents[2] / "modules"),  # arbre source
]


@dataclass
class Module:
    id: str
    name: str
    description: str
    category: str = "other"
    required: bool = False
    repo: list[str] = field(default_factory=list)
    flatpak: list[str] = field(default_factory=list)
    aur: list[str] = field(default_factory=list)
    variants: dict[str, list[str]] = field(default_factory=dict)
    services: list[str] = field(default_factory=list)
    user_groups: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class Profile:
    id: str
    name: str
    description: str
    modules: list[str]


def modules_dir() -> Path:
    for p in SEARCH_PATHS:
        if p and (Path(p) / "profiles.toml").exists():
            return Path(p)
    raise FileNotFoundError("Aucun répertoire de modules Sunflower trouvé")


def load_module(path: Path) -> Module:
    d = tomllib.loads(path.read_text())
    pk, post = d.get("packages", {}), d.get("post_install", {})
    for key in ("id", "name", "description"):
        if key not in d:
            raise ValueError(f"{path.name}: champ obligatoire manquant « {key} »")
    return Module(id=d["id"], name=d["name"], description=d["description"],
                  category=d.get("category", "other"), required=d.get("required", False),
                  repo=pk.get("repo", []), flatpak=pk.get("flatpak", []), aur=pk.get("aur", []),
                  variants=d.get("variants", {}), services=post.get("services", []),
                  user_groups=post.get("user_groups", []), notes=post.get("notes", []))


def load_all(directory: Path | None = None) -> dict[str, Module]:
    directory = directory or modules_dir()
    mods = {}
    for f in sorted(directory.glob("*.toml")):
        if f.name == "profiles.toml":
            continue
        m = load_module(f)
        if m.id != f.stem:
            raise ValueError(f"{f.name}: id « {m.id} » différent du nom de fichier")
        mods[m.id] = m
    return mods


def load_profiles(directory: Path | None = None) -> dict[str, Profile]:
    directory = directory or modules_dir()
    d = tomllib.loads((directory / "profiles.toml").read_text())
    return {k: Profile(k, v["name"], v["description"], v["modules"]) for k, v in d.items()}
