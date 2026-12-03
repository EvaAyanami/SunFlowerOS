#!/usr/bin/env python3
"""Exporte les PNG de l'identité Sunflower OS à partir des SVG maîtres.

Dépendance : PySide6 (QtSvg). Fonctionne sans affichage (QT_QPA_PLATFORM=offscreen).

    python export_png.py                # tout ce qui existe
    python export_png.py --wallpapers   # fonds d'écran seulement
    python export_png.py --logos        # logos seulement

Logos (seulement si les fichiers existent — le kit final n'est produit qu'après
le choix d'une direction de concept) :
  logo-symbol.svg            -> png/logo-symbol-{16..512}.png
                                (16/24/32 px depuis logo-symbol-small.svg : coupe petite taille)
  logo-symbol-on-dark.svg    -> png/logo-symbol-on-dark-{16..512}.png (idem, fonds sombres)
  logo-symbol-mono-*.svg     -> png/<nom>-{64,256}.png
  logo-horizontal-*.svg, logo-lockup.svg, logo-stacked.svg, logo-compact*.svg,
  login-logo.svg             -> png/<nom>-1024.png (1024 px de large)
  boot-logo.svg              -> png/boot-logo-{256,512}.png (Plymouth)
  installer-logo.svg, logo-start-here.svg -> png/<nom>-{22,32,48,64,128,256}.png
  favicon.svg                -> favicon.ico (16, 32, 48)
Concepts : concepts/<x>-symbol.svg -> concepts/png/<x>-symbol-{16,32,64,256}.png
Fonds d'écran : ../wallpapers/*.svg -> 3840x2160 ; si le PNG dépasse 3 Mo,
  on livre 2560x1440 à la place.
"""
import os
import struct
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

_app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
HERE = Path(__file__).resolve().parent
PNG = HERE / "png"
WALL = HERE.parent / "wallpapers"
SYMBOL_SIZES = [16, 24, 32, 48, 64, 128, 256, 512]
MAX_WALL_BYTES = 3 * 1024 * 1024


def render(svg: Path, width: int, height: int | None = None, bg: str | None = None) -> QImage:
    r = QSvgRenderer(str(svg))
    if not r.isValid():
        raise RuntimeError(f"SVG invalide : {svg}")
    vb = r.viewBoxF()
    if height is None:
        height = round(width * vb.height() / vb.width())
    img = QImage(width, height, QImage.Format_ARGB32_Premultiplied)
    img.fill(QColor(bg) if bg else Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    r.render(p, QRectF(0, 0, width, height))
    p.end()
    return img


def save(img: QImage, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(path), "PNG", 0)  # compression maximale
    print(f"  {path.relative_to(HERE.parent)}  ({path.stat().st_size // 1024} Ko)")


def png_bytes(img: QImage) -> bytes:
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    return bytes(ba)


def write_ico(images: list[QImage], path: Path):
    """ICO avec entrées PNG (format accepté par tous les navigateurs modernes)."""
    blobs = [png_bytes(i) for i in images]
    header = struct.pack("<HHH", 0, 1, len(blobs))
    offset = 6 + 16 * len(blobs)
    entries, data = b"", b""
    for img, blob in zip(images, blobs):
        w = img.width() if img.width() < 256 else 0
        entries += struct.pack("<BBBBHHII", w, w, 0, 0, 1, 32, len(blob), offset + len(data))
        data += blob
    path.write_bytes(header + entries + data)
    print(f"  {path.relative_to(HERE.parent)}")


def export_logos():
    for big, small, stem in (("logo-symbol.svg", "logo-symbol-small.svg", "logo-symbol"),
                             ("logo-symbol-on-dark.svg", "logo-symbol-small-on-dark.svg", "logo-symbol-on-dark")):
        sym, compact = HERE / big, HERE / small
        if sym.exists():
            for s in SYMBOL_SIZES:
                src = compact if (s <= 32 and compact.exists()) else sym
                save(render(src, s, s), PNG / f"{stem}-{s}.png")
    for mono in sorted(HERE.glob("logo-symbol-mono-*.svg")):
        for s in (64, 256):
            save(render(mono, s, s), PNG / f"{mono.stem}-{s}.png")
    wide = sorted(HERE.glob("logo-horizontal-*.svg")) + sorted(HERE.glob("logo-compact*.svg")) + [
        HERE / n for n in ("logo-lockup.svg", "logo-stacked.svg", "login-logo.svg")]
    for lockup in wide:
        if lockup.exists():
            save(render(lockup, 1024), PNG / f"{lockup.stem}-1024.png")
    if (HERE / "boot-logo.svg").exists():
        for s in (256, 512):
            save(render(HERE / "boot-logo.svg", s), PNG / f"boot-logo-{s}.png")
    for name in ("installer-logo.svg", "logo-start-here.svg"):
        if (HERE / name).exists():
            for s in (22, 32, 48, 64, 128, 256):
                save(render(HERE / name, s, s), PNG / f"{Path(name).stem}-{s}.png")
    fav = HERE / "favicon.svg"
    if fav.exists():
        write_ico([render(fav, s, s) for s in (16, 32, 48)], HERE / "favicon.ico")
        save(render(fav, 32, 32), PNG / "favicon-32.png")
    concepts = HERE / "concepts"
    for svg in sorted(concepts.glob("?-symbol*.svg")):
        for s in (16, 32, 64, 256):
            save(render(svg, s, s), concepts / "png" / f"{svg.stem}-{s}.png")


def export_wallpapers():
    for svg in sorted(WALL.glob("*.svg")):
        out = WALL / f"{svg.stem}-3840x2160.png"
        img = render(svg, 3840, 2160, bg="#000000")
        save(img, out)
        if out.stat().st_size > MAX_WALL_BYTES:
            out.unlink()
            print(f"  -> trop lourd, export 2560x1440 à la place")
            save(render(svg, 2560, 1440, bg="#000000"), WALL / f"{svg.stem}-2560x1440.png")


def main():
    args = set(sys.argv[1:])
    if not args or "--logos" in args:
        print("Logos :")
        export_logos()
    if not args or "--wallpapers" in args:
        print("Fonds d'écran :")
        export_wallpapers()


if __name__ == "__main__":
    main()
