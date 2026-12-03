"""Boîte à outils : fonctions pures (stdlib), testables sans interface."""
from __future__ import annotations

import base64
import binascii
import difflib
import hashlib
import hmac
import json
import math
import secrets
import string
from pathlib import Path

# ----------------------------------------------------------------------------- bases numériques
BASES = {"bin": 2, "oct": 8, "dec": 10, "hex": 16}


def convert_base(value: str, base: int) -> dict[str, str]:
    """Entier (positif ou négatif, taille illimitée) → représentations bin/oct/dec/hex.
    Lève ValueError si la saisie est invalide dans la base indiquée."""
    v = value.strip().replace("_", "").replace(" ", "").lower()
    neg = v.startswith("-")
    v = v.lstrip("+-")
    prefixes = {2: "0b", 8: "0o", 16: "0x"}
    if base in prefixes and v.startswith(prefixes[base]):
        v = v[2:]
    if not v:
        raise ValueError("valeur vide")
    n = int(v, base) * (-1 if neg else 1)
    sign = "-" if n < 0 else ""
    a = abs(n)
    return {"bin": sign + format(a, "b"), "oct": sign + format(a, "o"), "dec": str(n), "hex": sign + format(a, "X")}


# ----------------------------------------------------------------------------- encodages
def hex_encode(text: str) -> str:
    return text.encode("utf-8").hex(" ")


def hex_decode(data: str) -> str:
    clean = "".join(data.split()).removeprefix("0x")
    return bytes.fromhex(clean).decode("utf-8")


def b64_encode(text: str, urlsafe: bool = False) -> str:
    raw = text.encode("utf-8")
    return (base64.urlsafe_b64encode(raw) if urlsafe else base64.b64encode(raw)).decode("ascii")


def b64_decode(data: str, urlsafe: bool = False) -> str:
    clean = "".join(data.split())
    clean += "=" * (-len(clean) % 4)
    try:
        raw = base64.urlsafe_b64decode(clean) if urlsafe else base64.b64decode(clean, validate=True)
    except binascii.Error as e:
        raise ValueError(f"Base64 invalide : {e}") from None
    return raw.decode("utf-8")


# ----------------------------------------------------------------------------- hachage
HASH_ALGOS = ["md5", "sha1", "sha256", "sha512", "sha3_256", "blake2b"]


def hash_bytes(data: bytes, algo: str) -> str:
    if algo not in HASH_ALGOS:
        raise ValueError(f"algorithme inconnu : {algo}")
    return hashlib.new(algo, data).hexdigest()


def hash_text(text: str, algo: str) -> str:
    return hash_bytes(text.encode("utf-8"), algo)


def hash_file(path: str | Path, algo: str, chunk: int = 1 << 20) -> str:
    if algo not in HASH_ALGOS:
        raise ValueError(f"algorithme inconnu : {algo}")
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def verify_digest(expected: str, actual: str) -> bool:
    e = "".join(expected.split()).lower()
    return bool(e) and hmac.compare_digest(e, actual.lower())


# ----------------------------------------------------------------------------- mots de passe
AMBIGUOUS = set("Il1O0o|`'\"")
SYMBOLS = "!#$%&()*+,-./:;<=>?@[]^_{}~"


def password_pool(lower=True, upper=True, digits=True, symbols=True, avoid_ambiguous=False) -> list[str]:
    classes = []
    for on, chars in ((lower, string.ascii_lowercase), (upper, string.ascii_uppercase),
                      (digits, string.digits), (symbols, SYMBOLS)):
        if on:
            cs = "".join(c for c in chars if not (avoid_ambiguous and c in AMBIGUOUS))
            if cs:
                classes.append(cs)
    return classes


def generate_password(length=20, lower=True, upper=True, digits=True, symbols=True,
                      avoid_ambiguous=False) -> str:
    """Générateur cryptographique (`secrets`) ; au moins un caractère de chaque classe choisie."""
    classes = password_pool(lower, upper, digits, symbols, avoid_ambiguous)
    if not classes:
        raise ValueError("choisissez au moins un type de caractères")
    if not len(classes) <= length <= 256:
        raise ValueError(f"longueur entre {len(classes)} et 256")
    pool = "".join(classes)
    chars = [secrets.choice(c) for c in classes] + [secrets.choice(pool) for _ in range(length - len(classes))]
    for i in range(len(chars) - 1, 0, -1):           # mélange Fisher-Yates avec secrets
        j = secrets.randbelow(i + 1)
        chars[i], chars[j] = chars[j], chars[i]
    return "".join(chars)


def entropy_bits(length: int, pool_size: int) -> float:
    return length * math.log2(pool_size) if pool_size > 1 and length > 0 else 0.0


# ----------------------------------------------------------------------------- JSON
def json_format(text: str, indent: int = 2, sort_keys: bool = False) -> str:
    obj = json.loads(text)
    if indent <= 0:
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=sort_keys)
    return json.dumps(obj, ensure_ascii=False, indent=indent, sort_keys=sort_keys)


def json_check(text: str) -> tuple[bool, str, int, int]:
    """(valide, message, ligne, colonne)."""
    try:
        json.loads(text)
        return True, "", 0, 0
    except json.JSONDecodeError as e:
        return False, e.msg, e.lineno, e.colno


# ----------------------------------------------------------------------------- unités
UNITS: dict[str, dict[str, float]] = {
    "length": {"mm": 1e-3, "cm": 1e-2, "m": 1.0, "km": 1e3, "in": 0.0254, "ft": 0.3048, "yd": 0.9144, "mi": 1609.344},
    "mass": {"mg": 1e-6, "g": 1e-3, "kg": 1.0, "t": 1e3, "oz": 0.028349523125, "lb": 0.45359237},
    "data": {"o": 1, "ko": 1e3, "Mo": 1e6, "Go": 1e9, "To": 1e12, "Kio": 1024, "Mio": 1024 ** 2,
             "Gio": 1024 ** 3, "Tio": 1024 ** 4, "bit": 0.125},
    "speed": {"m/s": 1.0, "km/h": 1 / 3.6, "mph": 0.44704, "nœud": 1852 / 3600},
    "time": {"ms": 1e-3, "s": 1.0, "min": 60.0, "h": 3600.0, "j": 86400.0, "sem": 604800.0},
    "temperature": {"°C": 0, "°F": 0, "K": 0},
}


def convert_unit(value: float, category: str, src: str, dst: str) -> float:
    if category == "temperature":
        c = {"°C": value, "°F": (value - 32) * 5 / 9, "K": value - 273.15}[src]
        if c < -273.15 - 1e-9:
            raise ValueError("en dessous du zéro absolu")
        return {"°C": c, "°F": c * 9 / 5 + 32, "K": c + 273.15}[dst]
    table = UNITS[category]
    return value * table[src] / table[dst]


def fmt_number(x: float) -> str:
    if x == 0:
        return "0"
    if abs(x) >= 1e15 or abs(x) < 1e-6:
        return f"{x:.6e}"
    return f"{x:,.10f}".rstrip("0").rstrip(".").replace(",", " ")


# ----------------------------------------------------------------------------- diff
def text_diff(a: str, b: str, context: int = 3) -> tuple[list[dict], float]:
    """Lignes du diff unifié typées (add / del / hunk / ctx) + ratio de similarité."""
    lines = []
    for ln in difflib.unified_diff(a.splitlines(), b.splitlines(), "avant", "après", lineterm="", n=context):
        if ln.startswith(("---", "+++")):
            kind = "file"
        elif ln.startswith("@@"):
            kind = "hunk"
        elif ln.startswith("+"):
            kind = "add"
        elif ln.startswith("-"):
            kind = "del"
        else:
            kind = "ctx"
        lines.append({"text": ln, "kind": kind})
    return lines, difflib.SequenceMatcher(None, a, b).ratio()


# ----------------------------------------------------------------------------- QR code (optionnel)
def qr_available() -> bool:
    try:
        import qrcode  # noqa: F401
        import qrcode.image.svg  # noqa: F401
        return True
    except ImportError:
        return False


def qr_svg_data_url(text: str) -> str:
    import qrcode
    import qrcode.image.svg
    img = qrcode.make(text, image_factory=qrcode.image.svg.SvgPathFillImage, box_size=10, border=2)
    svg = img.to_string()
    return "data:image/svg+xml;base64," + base64.b64encode(svg).decode("ascii")
