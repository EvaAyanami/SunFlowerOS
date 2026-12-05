#!/usr/bin/env python3
"""Rend les PNG Plymouth et les aperçus du bureau Sunflower (outil de développement).

Nécessite PySide6 (QtSvg). Lit les SVG produits par gen_themes.py :
  - desktop/boot/plymouth/sunflower/*.png  (watermark, throbber-NNNN, lock, entry, bullet)
  - desktop/previews/sunflower-desktop.png (maquette : fond, barre du haut, Dock, fenêtres)
  - desktop/previews/sunflower-boot.png    (Plymouth / écran de démarrage de session)

La maquette assemble les VRAIS fichiers du thème (décoration Aurorae, style Plasma) comme
le ferait KSvg (cadre à 9 morceaux). Le flou de KWin est approché par réduction/agrandissement.
Les icônes Dolphin/Konsole/navigateur (Breeze dans le vrai système) sont remplacées par les
icônes Sunflower les plus proches : c'est une maquette, pas une capture.

Usage : python desktop/tools/render_previews.py [--fonts DOSSIER_AVEC_Inter*.ttf]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QGuiApplication, QImage, QPainter,
                           QPainterPath, QPen)
from PySide6.QtSvg import QSvgRenderer

REPO = Path(__file__).resolve().parents[2]
D = REPO / "desktop"
A = REPO / "assets"
TOK = json.loads((A / "branding" / "tokens.json").read_text(encoding="utf-8"))
DK = TOK["color"]["dark"]
SCALE = 2
W, H = 1440, 900


def renderer(path: Path, scheme: dict | None = None) -> QSvgRenderer:
    data = path.read_text(encoding="utf-8")
    if scheme:  # ce que fait KSvg : remplace les couleurs des classes ColorScheme-*
        data = data.replace("color:#eff0f1;stop-color:#eff0f1", f"color:{scheme['bg']};stop-color:{scheme['bg']}")
        data = data.replace("color:#232629;stop-color:#232629", f"color:{scheme['text']};stop-color:{scheme['text']}")
    r = QSvgRenderer(data.encode())
    assert r.isValid(), path
    return r


def el(p: QPainter, r: QSvgRenderer, eid: str, rect: QRectF) -> None:
    assert r.elementExists(eid), eid
    r.render(p, eid, rect)


def frame(p: QPainter, r: QSvgRenderer, prefix: str, rect: QRectF, m: tuple[float, float, float, float],
          borders: str = "tlrb") -> None:
    """FrameSvg : coins à taille fixe, bords et centre étirés ; bordures désactivables."""
    pre = f"{prefix}-" if prefix else ""
    l, t, rr, b = (m[0] if "l" in borders else 0, m[1] if "t" in borders else 0,
                   m[2] if "r" in borders else 0, m[3] if "b" in borders else 0)
    x0, y0, x1, y1 = rect.left(), rect.top(), rect.right(), rect.bottom()
    cols = [(x0, x0 + l), (x0 + l, x1 - rr), (x1 - rr, x1)]
    rows = [(y0, y0 + t), (y0 + t, y1 - b), (y1 - b, y1)]
    names = [["topleft", "top", "topright"], ["left", "center", "right"], ["bottomleft", "bottom", "bottomright"]]
    for ri, (ya, yb) in enumerate(rows):
        for ci, (xa, xb) in enumerate(cols):
            if xb - xa <= 0 or yb - ya <= 0:
                continue
            el(p, r, pre + names[ri][ci], QRectF(xa, ya, xb - xa, yb - ya))


def blurred(src: QImage, rect: QRectF, k: int = 22) -> QImage:
    sub = src.copy(rect.toRect())
    small = sub.scaled(max(1, sub.width() // k), max(1, sub.height() // k),
                       Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    return small.scaled(sub.size(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)


def font(size: float, weight: int = 400, family: str = "Inter") -> QFont:
    f = QFont(family)
    f.setPixelSize(round(size))
    f.setWeight(QFont.Weight(weight))
    return f


def icon(p: QPainter, path: Path, rect: QRectF) -> None:
    QSvgRenderer(str(path)).render(p, rect)


def rounded(p: QPainter, rect: QRectF, radius: float, color: QColor) -> None:
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    p.fillPath(path, color)


# --------------------------------------------------------------------------- Plymouth
def plymouth_pngs() -> None:
    base = D / "boot" / "plymouth" / "sunflower"
    for svg in sorted((base / "src").glob("*.svg")):
        r = renderer(svg)
        size = r.defaultSize() * 2          # 2× : net sur écrans HiDPI (Plymouth ne met pas à l'échelle)
        img = QImage(size, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        r.render(p)
        p.end()
        img.save(str(base / (svg.stem + ".png")))
    r = renderer(A / "branding" / "logo-symbol-on-dark.svg")
    img = QImage(QSize(176, 176), QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    r.render(p, QRectF(0, 0, 176, 176))
    p.end()
    img.save(str(base / "watermark.png"))


def boot_preview(out: Path) -> None:
    base = D / "boot" / "plymouth" / "sunflower"
    img = QImage(960 * SCALE, 600 * SCALE, QImage.Format_ARGB32_Premultiplied)
    img.fill(QColor(TOK["color"]["brand"]["midnight"]))
    p = QPainter(img)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    wm = QImage(str(base / "watermark.png"))
    p.drawImage(QPointF((img.width() - wm.width()) / 2, (img.height() - wm.height()) / 2), wm)
    th = QImage(str(base / "throbber-0001.png"))
    p.drawImage(QPointF((img.width() - th.width()) / 2, img.height() * 0.75 - th.height() / 2), th)
    p.end()
    img.save(str(out))


# --------------------------------------------------------------------------- bureau
def window(p: QPainter, canvas: QImage, deco: Path, rect: QRectF, title: str, active: bool,
           content) -> None:
    """Fenêtre : ombre + barre de titre Aurorae (géométrie du fichier rc), puis contenu."""
    r = renderer(deco / "decoration.svg")
    pad_l, pad_t, pad_r, pad_b = 24, 18, 24, 30
    prefix = "decoration" if active else "decoration-inactive"
    outer = rect.adjusted(-pad_l, -pad_t, pad_r, pad_b)
    p.save()
    clip = QPainterPath()
    clip.addRect(QRectF(0, 0, W, H))
    p.setClipPath(clip)
    frame(p, r, prefix, outer, (36, 36, 36, 36))
    p.restore()
    title_h = 32
    content_rect = QRectF(rect.left(), rect.top() + title_h, rect.width(), rect.height() - title_h)
    content(p, content_rect)
    # pastilles (groupe à gauche : X I A, marge 12, Ø 12, espacement 8)
    x = rect.left() + 12
    for kind in ("close", "minimize", "maximize"):
        br = renderer(deco / f"{kind}.svg")
        el(p, br, ("active" if active else "inactive") + "-center", QRectF(x, rect.top() + 4, 12, 24))
        x += 20
    p.setFont(font(13, 600))
    p.setPen(QColor(DK["text"] if active else DK["text_muted"]))
    tr = QRectF(rect.left() + 12 + 52 + 12, rect.top() + 4, rect.width() - 2 * (12 + 52 + 12), 24)
    p.drawText(tr, Qt.AlignCenter, title)


def files_content(p: QPainter, r: QRectF) -> None:
    header, win, view, text, muted = QColor("#20242C"), QColor(DK["bg"]), QColor(DK["surface"]), QColor(DK["text"]), QColor(DK["text_muted"])
    gold = QColor(TOK["color"]["brand"]["gold"])
    # barre d'outils (couleur Header = barre de titre : une seule surface)
    tb = QRectF(r.left(), r.top(), r.width(), 40)
    p.fillRect(tb, header)
    pen = QPen(muted, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    for i, d in enumerate((-1, 1)):          # chevrons précédent / suivant
        cx, cy = tb.left() + 22 + i * 26, tb.center().y()
        p.drawPolyline([QPointF(cx - 2 * d, cy - 5), QPointF(cx + 3 * d, cy), QPointF(cx - 2 * d, cy + 5)])
    p.setFont(font(13, 500))
    p.setPen(text)
    p.drawText(QRectF(tb.left() + 78, tb.top(), 300, 40), Qt.AlignVCenter, "Accueil   ›   Documents")
    sr = QRectF(tb.right() - 220, tb.top() + 7, 204, 26)
    rounded(p, sr, 8, QColor(255, 255, 255, 14))
    p.setPen(QPen(muted, 1.4))
    p.drawEllipse(QPointF(sr.left() + 16, sr.center().y() - 1), 4.5, 4.5)
    p.drawLine(QPointF(sr.left() + 19.5, sr.center().y() + 2.5), QPointF(sr.left() + 22.5, sr.center().y() + 5.5))
    p.setFont(font(12.5))
    p.drawText(QRectF(sr.left() + 30, sr.top(), 160, sr.height()), Qt.AlignVCenter, "Rechercher")
    # barre latérale
    sb = QRectF(r.left(), tb.bottom(), 190, r.height() - 40)
    p.fillRect(sb, win)
    p.setFont(font(11, 600))
    p.setPen(muted)
    p.drawText(QRectF(sb.left() + 18, sb.top() + 14, 160, 16), Qt.AlignVCenter, "Emplacements")
    items = ["Accueil", "Bureau", "Documents", "Téléchargements", "Images", "Musique", "Vidéos", "Corbeille"]
    y = sb.top() + 38
    for it in items:
        row = QRectF(sb.left() + 8, y, sb.width() - 16, 28)
        sel = it == "Documents"
        if sel:
            rounded(p, row, 7, gold)
        c = QColor(DK["accent_fg"]) if sel else text
        p.setPen(QPen(c, 1.4))
        rounded(p, QRectF(row.left() + 10, row.top() + 9, 13, 10), 2.5, QColor(c.red(), c.green(), c.blue(), 200 if sel else 150))
        p.setFont(font(13, 500 if sel else 400))
        p.setPen(c)
        p.drawText(QRectF(row.left() + 32, row.top(), 140, row.height()), Qt.AlignVCenter, it)
        y += 30
    # vue (dossiers : Breeze les colore avec la couleur d'accent → or)
    v = QRectF(sb.right(), tb.bottom(), r.right() - sb.right(), r.height() - 40 - 26)
    p.fillRect(v, view)
    names = ["Projets", "Factures", "Photos 2026", "Notes", "Voyage", "Recettes", "Archives", "Contrats",
             "budget.ods", "lettre.odt", "plan.pdf", "cv.pdf"]
    cw, ch = 118, 112
    cols = int((v.width() - 24) // cw)
    for i, n in enumerate(names):
        cx = v.left() + 24 + (i % cols) * cw
        cy = v.top() + 20 + (i // cols) * ch
        ic = QRectF(cx + 27, cy + 6, 64, 52)
        if "." in n:
            doc = QRectF(ic.left() + 10, ic.top() - 4, 44, 58)
            rounded(p, doc, 5, QColor("#E9E6DF"))
            p.fillRect(QRectF(doc.left() + 9, doc.top() + 16, 26, 2.5), QColor("#9AA0AA"))
            p.fillRect(QRectF(doc.left() + 9, doc.top() + 23, 22, 2.5), QColor("#9AA0AA"))
            p.fillRect(QRectF(doc.left() + 9, doc.top() + 30, 26, 2.5), QColor("#9AA0AA"))
        else:
            rounded(p, QRectF(ic.left(), ic.top(), 28, 14), 4, QColor("#C98F00"))
            rounded(p, QRectF(ic.left(), ic.top() + 7, 64, 45), 6, gold)
        p.setFont(font(12.5))
        p.setPen(text)
        p.drawText(QRectF(cx, cy + 64, cw - 4, 20), Qt.AlignHCenter | Qt.AlignVCenter, n)
    st = QRectF(sb.right(), v.bottom(), v.width(), 26)
    p.fillRect(st, win)
    p.setFont(font(11.5))
    p.setPen(muted)
    p.drawText(st.adjusted(14, 0, -14, 0), Qt.AlignVCenter, "8 dossiers, 4 fichiers")
    p.drawText(st.adjusted(14, 0, -14, 0), Qt.AlignVCenter | Qt.AlignRight, "212,4 Go libres")


def terminal_content(p: QPainter, r: QRectF) -> None:
    p.fillRect(r, QColor(DK["surface"]))
    p.setFont(font(12.5, 400, "JetBrainsMono Nerd Font"))
    lines = [("#3DD68C", "lea@sunflower", " ~ $ sunflower doctor"),
             (DK["text_muted"], "", "✓ pilotes graphiques   nvidia-open 580"),
             (DK["text_muted"], "", "✓ mises à jour         système à jour"),
             (DK["text_muted"], "", "✓ espace disque        212 Go libres"),
             ("#3DD68C", "lea@sunflower", " ~ $ ")]
    y = r.top() + 16
    for col, user, rest in lines:
        x = r.left() + 16
        if user:
            p.setPen(QColor(col))
            p.drawText(QPointF(x, y + 12), user)
            x += p.fontMetrics().horizontalAdvance(user)
        p.setPen(QColor(DK["text"] if user else col))
        p.drawText(QPointF(x, y + 12), rest)
        y += 22
    p.fillRect(QRectF(r.left() + 16 + p.fontMetrics().horizontalAdvance("lea@sunflower ~ $ "), y - 22 + 1, 8, 15), QColor(TOK["color"]["brand"]["gold"]))


def top_bar(p: QPainter, wall: QImage, scheme: dict) -> None:
    h = 28
    rect = QRectF(0, 0, W, h)
    p.drawImage(rect, blurred(wall, QRectF(0, 0, wall.width(), h * SCALE)))
    r = renderer(D / "plasma/desktoptheme/Sunflower/translucent/widgets/panel-background.svg", scheme)
    frame(p, r, "", rect, (16, 16, 16, 16), borders="b")   # barre collée en haut : seul le bord bas
    icon(p, A / "branding" / "logo-start-here.svg", QRectF(14, 5, 18, 18))
    p.setPen(QColor(scheme["text"]))
    x = 46
    for i, m in enumerate(["Fichier", "Édition", "Affichage", "Aller", "Outils", "Aide"]):
        p.setFont(font(13, 600 if i == -1 else 400))
        p.drawText(QRectF(x, 0, 200, h), Qt.AlignVCenter, m)
        x += p.fontMetrics().horizontalAdvance(m) + 22
    # zone de notification (glyphes simples) + horloge « jeu. 4 déc. 09:41 »
    p.setFont(font(13, 500))
    clock = "jeu. 4 déc.   09:41"
    cw = p.fontMetrics().horizontalAdvance(clock)
    p.drawText(QRectF(W - 16 - cw, 0, cw, h), Qt.AlignVCenter, clock)
    pen = QPen(QColor(scheme["text"]), 1.5, Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    x = W - 16 - cw - 28
    cy = h / 2
    # batterie
    p.drawRoundedRect(QRectF(x - 10, cy - 5, 20, 10), 3, 3)
    p.fillRect(QRectF(x - 8, cy - 3, 12, 6), QColor(scheme["text"]))
    p.drawLine(QPointF(x + 12, cy - 2), QPointF(x + 12, cy + 2))
    x -= 34
    # volume
    path = QPainterPath()
    path.moveTo(x - 8, cy - 2.5); path.lineTo(x - 5, cy - 2.5); path.lineTo(x - 1, cy - 6)
    path.lineTo(x - 1, cy + 6); path.lineTo(x - 5, cy + 2.5); path.lineTo(x - 8, cy + 2.5); path.closeSubpath()
    p.fillPath(path, QColor(scheme["text"]))
    p.drawArc(QRectF(x - 3, cy - 5, 10, 10), -50 * 16, 100 * 16)
    x -= 32
    # réseau
    for k, rad in enumerate((3, 6.5, 10)):
        p.drawArc(QRectF(x - rad, cy + 4 - rad, 2 * rad, 2 * rad), 45 * 16, 90 * 16)
    p.drawPoint(QPointF(x, cy + 4))


def dock(p: QPainter, wall: QImage, scheme: dict) -> None:
    icons = [None, "sunflower-files", "browser", "sunflower-terminal", "sunflower-welcome",
             "sunflower-software", "sunflower-system"]
    size, gap, pad = 44, 6, 8
    h = 54
    w = pad * 2 + len(icons) * size + (len(icons) - 1) * gap
    rect = QRectF((W - w) / 2, H - h - 8, w, h)
    sh = renderer(D / "plasma/desktoptheme/Sunflower/translucent/widgets/panel-background.svg", scheme)
    # tuiles d'ombre (KWindowShadow) : débord 16, tuiles de 32 px
    frame(p, sh, "shadow", rect.adjusted(-16, -16, 16, 16), (32, 32, 32, 32))
    clip = QPainterPath()
    clip.addRoundedRect(rect, 16, 16)
    p.save()
    p.setClipPath(clip)
    p.drawImage(rect, blurred(wall, QRectF(rect.left() * SCALE, rect.top() * SCALE, rect.width() * SCALE, rect.height() * SCALE)))
    p.restore()
    frame(p, sh, "", rect, (16, 16, 16, 16))
    x = rect.left() + pad
    for i, name in enumerate(icons):
        ir = QRectF(x, rect.top() + (h - size) / 2 - 1, size, size)
        if name is None:   # grille des applications (Application Dashboard)
            p.setPen(Qt.NoPen)
            for k in range(9):
                rounded(p, QRectF(ir.left() + 9 + (k % 3) * 9.5, ir.top() + 9 + (k // 3) * 9.5, 7, 7), 2, QColor(scheme["text"]))
        elif name == "browser":
            g = QPainterPath()
            inner = ir.adjusted(3.5, 3.5, -3.5, -3.5)
            g.addRoundedRect(inner, inner.width() * 0.2237, inner.width() * 0.2237)
            p.fillPath(g, QColor("#4F5BD5"))
            p.setPen(QPen(QColor("#FFFFFF"), 2.2))
            c = inner.center()
            p.drawEllipse(c, 11, 11)
            p.drawEllipse(QRectF(c.x() - 5, c.y() - 11, 10, 22))
            p.drawLine(QPointF(c.x() - 11, c.y()), QPointF(c.x() + 11, c.y()))
        else:
            icon(p, A / "icons" / "src" / f"{name}.svg", ir)
        if name in ("sunflower-files", "sunflower-terminal"):   # applications ouvertes
            rounded(p, QRectF(ir.center().x() - 2, rect.bottom() - 5, 4, 3), 1.5, QColor(scheme["text"]))
        x += size + gap


def desktop_preview(out: Path) -> None:
    scheme = {"bg": DK["bg"], "text": DK["text"]}
    wall = QImage(str(A / "wallpapers" / "sunflower-minuit-dark-3840x2160.png")).scaled(
        W * SCALE, H * SCALE, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
    img = QImage(W * SCALE, H * SCALE, QImage.Format_ARGB32_Premultiplied)
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
    p.drawImage(0, 0, wall)
    p.scale(SCALE, SCALE)
    deco = D / "plasma" / "aurorae" / "Sunflower-Dark"
    window(p, img, deco, QRectF(1010, 190, 380, 280), "Terminal", False, terminal_content)
    window(p, img, deco, QRectF(150, 96, 860, 560), "Documents", True, files_content)
    top_bar(p, wall, scheme)
    dock(p, wall, scheme)
    p.end()
    img.save(str(out))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fonts", type=Path, help="dossier contenant les TTF Inter (si non installée)")
    a = ap.parse_args()
    app = QGuiApplication(sys.argv)  # noqa: F841 (QFont/QSvg exigent une application)
    if a.fonts:
        for f in a.fonts.rglob("Inter-*.ttf"):
            QFontDatabase.addApplicationFont(str(f))
    if "Inter" not in QFontDatabase.families():
        print("attention : police Inter absente, rendu avec une police de repli", file=sys.stderr)
    plymouth_pngs()
    prev = D / "previews"
    prev.mkdir(exist_ok=True)
    desktop_preview(prev / "sunflower-desktop.png")
    boot_preview(prev / "sunflower-boot.png")
    print("aperçus écrits dans", prev)
    return 0


if __name__ == "__main__":
    sys.exit(main())
