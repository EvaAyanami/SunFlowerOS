"""File Center : compagnon de Dolphin (le gestionnaire de fichiers de Sunflower OS).

Accès rapide (dossiers standard + favoris), fichiers récents lus dans le fichier XBEL partagé
par KDE et GTK (~/.local/share/recently-used.xbel), occupation des volumes (QStorageInfo,
la même source statfs que df), et aperçu rapide d'un fichier : image, texte, PDF (QtPdf si
disponible), sinon fiche d'informations. Tout le reste (copier, renommer, supprimer…) se fait
dans Dolphin, ouvert d'un clic.
"""
from __future__ import annotations

import json
import os
import shutil
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlparse

from PySide6.QtCore import (Property, QDateTime, QLocale, QMimeDatabase, QObject, QProcess, QSize,
                            QStandardPaths, QStorageInfo, QUrl, Qt, Signal, Slot)
from PySide6.QtGui import QDesktopServices, QImage, QImageReader, QPainter

from sunflower_ui import paths
from sunflower_ui.i18n import tr

try:
    from PySide6.QtPdf import QPdfDocument
except ImportError:          # QtPdf est optionnel (paquet qt6-webengine sur Arch)
    QPdfDocument = None

TEXT_LIMIT = 256 * 1024
PSEUDO_FS = {"tmpfs", "devtmpfs", "squashfs", "overlay", "efivarfs", "proc", "sysfs", "devfs", "autofs",
             "ramfs", "cgroup2", "fuse.portal", "nullfs"}
STANDARD = [("home", QStandardPaths.HomeLocation), ("desktop", QStandardPaths.DesktopLocation),
            ("documents", QStandardPaths.DocumentsLocation), ("downloads", QStandardPaths.DownloadLocation),
            ("pictures", QStandardPaths.PicturesLocation), ("music", QStandardPaths.MusicLocation),
            ("videos", QStandardPaths.MoviesLocation)]


# ---------------------------------------------------------------------------------------------
# Logique pure
# ---------------------------------------------------------------------------------------------
def xbel_path() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local/share")
    return Path(base) / "recently-used.xbel"


def parse_xbel(text: str) -> list[dict]:
    """Signets `file://` du XBEL « récemment utilisés », du plus récent au plus ancien."""
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return []
    out = []
    for b in root.iter("bookmark"):
        href = b.get("href", "")
        u = urlparse(href)
        if u.scheme != "file":
            continue
        stamp = b.get("modified") or b.get("visited") or b.get("added") or ""
        mime = ""
        for el in b.iter():
            if el.tag.endswith("mime-type"):
                mime = el.get("type", "")
                break
        out.append({"path": unquote(u.path), "when": stamp, "mime": mime})
    out.sort(key=lambda r: r["when"], reverse=True)
    seen, uniq = set(), []
    for r in out:
        if r["path"] not in seen:
            seen.add(r["path"])
            uniq.append(r)
    return uniq


def recent_files(path: Path | None = None, limit: int = 30) -> list[dict]:
    try:
        entries = parse_xbel((path or xbel_path()).read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return []
    out = []
    for e in entries:
        p = Path(e["path"])
        if p.is_file():
            out.append(dict(e, name=p.name, folder=str(p.parent)))
        if len(out) >= limit:
            break
    return out


def human_size(n: float) -> str:
    for unit in ("o", "Ko", "Mo", "Go", "To"):
        if n < 1024 or unit == "To":
            return f"{n:.0f} {unit}" if unit == "o" else f"{n:.1f} {unit}".replace(".", ",")
        n /= 1024
    return ""


def classify(path: Path, mime: str, image_mimes: set[str], is_text: bool = False) -> str:
    """Type d'aperçu : dir | image | pdf | text | other. is_text : le type MIME hérite de text/plain."""
    if path.is_dir():
        return "dir"
    if mime == "application/pdf":                  # avant les images : certains greffons d'images lisent le PDF
        return "pdf"
    if mime in image_mimes or mime == "image/svg+xml":
        return "image"
    if is_text or mime.startswith("text/"):
        return "text"
    return "other"


def read_text(path: Path, limit: int = TEXT_LIMIT) -> tuple[str, bool]:
    """(texte, tronqué). Refuse les contenus binaires (octet NUL)."""
    with open(path, "rb") as f:
        data = f.read(limit + 1)
    if b"\x00" in data[:8192]:
        raise ValueError("binaire")
    return data[:limit].decode("utf-8", errors="replace"), len(data) > limit


def volumes() -> list[dict]:
    out = []
    for v in QStorageInfo.mountedVolumes():
        fs = bytes(v.fileSystemType()).decode(errors="replace")
        if not v.isValid() or not v.isReady() or fs in PSEUDO_FS or v.bytesTotal() <= 0:
            continue
        total, free = v.bytesTotal(), v.bytesAvailable()
        out.append({"root": v.rootPath(), "name": v.displayName() or v.rootPath(), "fs": fs,
                    "device": bytes(v.device()).decode(errors="replace"), "readOnly": v.isReadOnly(),
                    "total": human_size(total), "free": human_size(free),
                    "used": round(1 - free / total, 3) if total else 0.0})
    return sorted(out, key=lambda v: (v["root"] != "/", v["root"]))


def favorites_file() -> Path:
    return paths.data_dir() / "files.json"


def load_favorites(path: Path) -> list[str]:
    try:
        return [p for p in json.loads(path.read_text(encoding="utf-8")).get("favorites", []) if isinstance(p, str)]
    except (OSError, ValueError, AttributeError):
        return []


def save_favorites(path: Path, items: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"favorites": items}, ensure_ascii=False, indent=2), encoding="utf-8")


def cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "sunflower" / "file-center"


# ---------------------------------------------------------------------------------------------
# Pont QML
# ---------------------------------------------------------------------------------------------
class FilesBridge(QObject):
    changed = Signal()
    previewChanged = Signal()
    notify = Signal(str, str)

    def __init__(self, fav_file: Path | None = None, xbel: Path | None = None, parent=None):
        super().__init__(parent)
        self._fav_file = fav_file or favorites_file()
        self._xbel = xbel
        self._favs = load_favorites(self._fav_file)
        self._mimes = QMimeDatabase()
        self._image_mimes = {bytes(m).decode() for m in QImageReader.supportedMimeTypes()}
        self._preview: dict = {}
        self._pdf = QPdfDocument(self) if QPdfDocument else None
        self._renders = 0

    # ---- accès rapide ------------------------------------------------------------------------
    @Property("QVariantList", notify=changed)
    def places(self):
        out, seen = [], set()
        for key, loc in STANDARD:
            p = QStandardPaths.writableLocation(loc)
            if p and p not in seen and Path(p).is_dir():
                seen.add(p)
                out.append({"path": p, "name": tr(f"files_place_{key}"), "key": key, "custom": False})
        for p in self._favs:
            if p not in seen:
                seen.add(p)
                out.append({"path": p, "name": Path(p).name or p, "key": "folder", "custom": True,
                            "exists": Path(p).is_dir()})
        return out

    @Slot(str)
    def addFavorite(self, url: str):
        p = self.localPath(url)
        if Path(p).is_dir() and p not in self._favs:
            self._favs.append(p)
            save_favorites(self._fav_file, self._favs)
            self.changed.emit()

    @Slot(str)
    def removeFavorite(self, p: str):
        if p in self._favs:
            self._favs.remove(p)
            save_favorites(self._fav_file, self._favs)
            self.changed.emit()

    @Property("QVariantList", notify=changed)
    def recent(self):
        loc = QLocale()
        out = []
        for r in recent_files(self._xbel):
            dt = QDateTime.fromString(r["when"], Qt.ISODateWithMs)
            if not dt.isValid():
                dt = QDateTime.fromString(r["when"], Qt.ISODate)
            out.append(dict(r, whenText=loc.toString(dt.toLocalTime(), QLocale.ShortFormat) if dt.isValid() else ""))
        return out

    @Property("QVariantList", notify=changed)
    def volumes(self):
        return volumes()

    @Slot()
    def refresh(self):
        self.changed.emit()

    # ---- aperçu ------------------------------------------------------------------------------
    @Property("QVariantMap", notify=previewChanged)
    def current(self):
        return self._preview

    @Property(bool, constant=True)
    def pdfAvailable(self):
        return self._pdf is not None

    @Slot(str, result=str)
    def localPath(self, url: str) -> str:
        return QUrl(url).toLocalFile() if url.startswith("file:") else url

    @Slot(str)
    def preview(self, url: str):
        p = Path(self.localPath(url)).expanduser()
        if not p.exists():
            self.notify.emit(tr("files_missing", str(p)), "danger")
            return
        mt = self._mimes.mimeTypeForFile(str(p))
        st = p.stat()
        kind = classify(p, mt.name(), self._image_mimes, mt.inherits("text/plain"))
        d = {"path": str(p), "name": p.name or str(p), "folder": str(p.parent), "kind": kind, "mime": mt.name(),
             "mimeText": mt.comment() or mt.name(), "size": human_size(st.st_size) if p.is_file() else "",
             "modified": QLocale().toString(QDateTime.fromSecsSinceEpoch(int(st.st_mtime)), QLocale.LongFormat),
             "url": QUrl.fromLocalFile(str(p)).toString(), "text": "", "truncated": False, "page": 0, "pages": 0,
             "image": "", "error": ""}
        if kind == "text":
            try:
                d["text"], d["truncated"] = read_text(p)
            except (OSError, ValueError):
                d["kind"] = "other"
        elif kind == "dir":
            try:
                d["entries"] = len(list(p.iterdir()))
            except OSError:
                d["entries"] = -1
        self._preview = d
        if kind == "pdf":
            self._render_pdf(0)
        self.previewChanged.emit()

    def _render_pdf(self, page: int):
        d = self._preview
        if self._pdf is None:
            d["error"] = tr("files_pdf_unavailable")
            return
        if page == 0 or d.get("pages", 0) == 0:
            self._pdf.close()
            self._pdf.load(d["path"])
        n = self._pdf.pageCount()
        if n <= 0:
            d["error"] = tr("files_pdf_error")
            return
        page = max(0, min(page, n - 1))
        pt = self._pdf.pagePointSize(page)
        scale = 1100 / max(pt.width(), 1)
        img = self._pdf.render(page, QSize(int(pt.width() * scale), int(pt.height() * scale)))
        sheet = QImage(img.size(), QImage.Format_RGB32)      # le rendu QtPdf est transparent : page blanche
        sheet.fill(Qt.white)
        painter = QPainter(sheet)
        painter.drawImage(0, 0, img)
        painter.end()
        out = cache_dir() / f"apercu-{os.getpid()}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(str(out))
        self._renders += 1
        d.update(page=page, pages=n, image=QUrl.fromLocalFile(str(out)).toString() + f"?r={self._renders}")

    @Slot(int)
    def pdfPage(self, page: int):
        if self._preview.get("kind") == "pdf":
            self._render_pdf(page)
            self._preview = dict(self._preview)
            self.previewChanged.emit()

    # ---- ouvrir ailleurs ---------------------------------------------------------------------
    @Property(bool, constant=True)
    def dolphinAvailable(self):
        return shutil.which("dolphin") is not None

    @Slot(str)
    def openInDolphin(self, path: str):
        p = Path(self.localPath(path))
        argv = ["dolphin", str(p)] if p.is_dir() else ["dolphin", "--select", str(p)]
        if not (shutil.which("dolphin") and QProcess.startDetached(argv[0], argv[1:])):
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(p if p.is_dir() else p.parent)))

    @Slot(str)
    def openDefault(self, path: str):
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(self.localPath(path))):
            self.notify.emit(tr("files_open_failed"), "danger")
