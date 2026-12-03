#!/usr/bin/env python3
"""Met à jour le pourcentage d'avancement du README depuis docs/STATUS.md (✅=1, 🧪=½, ⬜=0)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POINTS = {"✅": 1.0, "🧪": 0.5, "⬜": 0.0}


def score(status_md: str) -> tuple[int, dict[str, int]]:
    counts = {k: 0 for k in POINTS}
    for row in re.findall(r"^\|[^|\n]+\|\s*(✅|🧪|⬜)\s*\|", status_md, re.M):
        counts[row] += 1
    total = sum(counts.values())
    return round(100 * sum(POINTS[k] * n for k, n in counts.items()) / total), counts


def block(pct: int, c: dict[str, int]) -> str:
    bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
    return (f"<!-- progress:start -->\n**Avancement : {pct} %** `{bar}`\n\n"
            f"✅ {c['✅']} livrables testés · 🧪 {c['🧪']} écrits mais non testés sur Linux · ⬜ {c['⬜']} à faire — "
            f"détail dans [docs/STATUS.md](docs/STATUS.md)\n<!-- progress:end -->")


assert score("| a | ✅ |\n| b | 🧪 |\n| c | ⬜ |\n| x | y |")[0] == 50

if __name__ == "__main__":
    pct, counts = score((ROOT / "docs/STATUS.md").read_text())
    readme = ROOT / "README.md"
    text = readme.read_text()
    new = re.sub(r"<!-- progress:start -->.*?<!-- progress:end -->", lambda _: block(pct, counts), text, flags=re.S)
    if new == text and "<!-- progress:start -->" not in text:
        raise SystemExit("Marqueurs <!-- progress:start/end --> absents du README")
    readme.write_text(new)
    print(f"{pct} % — {counts}")
