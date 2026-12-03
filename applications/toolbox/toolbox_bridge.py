"""Boîte à outils : pont QML vers toolbox_logic (résultats {ok, result, error})."""
from __future__ import annotations

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication

from sunflower_ui.i18n import tr
from sunflower_ui.tasks import run_async

import toolbox_logic as tl


def _wrap(fn, *a, **kw) -> dict:
    try:
        return {"ok": True, "result": fn(*a, **kw), "error": ""}
    except (ValueError, UnicodeDecodeError, KeyError) as e:
        return {"ok": False, "result": "", "error": str(e)}


class ToolboxBridge(QObject):
    fileHashed = Signal("QVariantMap")

    @Slot(str, int, result="QVariantMap")
    def convertBase(self, value: str, base: int):
        r = _wrap(tl.convert_base, value, base)
        if not r["ok"]:
            r["error"] = tr("tool_base_invalid", base)
        return r

    @Slot(str, str, bool, result="QVariantMap")
    def encode(self, mode: str, text: str, urlsafe: bool):
        fns = {"hex-enc": tl.hex_encode, "hex-dec": tl.hex_decode,
               "b64-enc": lambda t: tl.b64_encode(t, urlsafe), "b64-dec": lambda t: tl.b64_decode(t, urlsafe)}
        r = _wrap(fns[mode], text)
        if not r["ok"] and isinstance(r["error"], str) and "utf-8" in r["error"]:
            r["error"] = tr("tool_not_utf8")
        return r

    @Property("QVariantList", constant=True)
    def hashAlgos(self):
        return tl.HASH_ALGOS

    @Slot(str, str, result=str)
    def hashText(self, text: str, algo: str) -> str:
        return tl.hash_text(text, algo) if algo in tl.HASH_ALGOS else ""

    @Slot(str, str)
    def hashFile(self, url: str, algo: str):
        path = QUrl(url).toLocalFile() if url.startswith("file:") else url
        run_async(lambda: {"ok": True, "result": tl.hash_file(path, algo), "error": "", "path": path},
                  self.fileHashed.emit,
                  lambda m: self.fileHashed.emit({"ok": False, "result": "", "error": m, "path": path}))

    @Slot(str, str, result=bool)
    def verify(self, expected: str, actual: str) -> bool:
        return tl.verify_digest(expected, actual)

    @Slot(int, bool, bool, bool, bool, bool, result="QVariantMap")
    def password(self, length, lower, upper, digits, symbols, avoid):
        r = _wrap(tl.generate_password, length, lower, upper, digits, symbols, avoid)
        pool = sum(len(c) for c in tl.password_pool(lower, upper, digits, symbols, avoid))
        r["bits"] = round(tl.entropy_bits(length, pool))
        return r

    @Slot(str, int, bool, result="QVariantMap")
    def jsonFormat(self, text: str, indent: int, sort_keys: bool):
        ok, msg, line, col = tl.json_check(text)
        if not ok:
            return {"ok": False, "result": "", "error": tr("tool_json_error", msg, line, col)}
        return _wrap(tl.json_format, text, indent, sort_keys)

    @Property("QVariantMap", constant=True)
    def units(self):
        return {k: list(v) for k, v in tl.UNITS.items()}

    @Slot(str, str, str, str, result="QVariantMap")
    def convertUnit(self, value: str, category: str, src: str, dst: str):
        try:
            v = float(value.replace(",", ".").replace(" ", "").replace(" ", ""))
        except ValueError:
            return {"ok": False, "result": "", "error": tr("tool_number_invalid")}
        r = _wrap(tl.convert_unit, v, category, src, dst)
        if r["ok"]:
            r["result"] = tl.fmt_number(r["result"])
        return r

    @Slot(str, str, result="QVariantMap")
    def diff(self, a: str, b: str):
        lines, ratio = tl.text_diff(a, b)
        return {"lines": lines, "ratio": round(ratio * 100, 1), "identical": a == b}

    @Property(bool, constant=True)
    def qrAvailable(self):
        return tl.qr_available()

    @Slot(str, result=str)
    def qr(self, text: str) -> str:
        return tl.qr_svg_data_url(text) if text and tl.qr_available() else ""

    @Slot(str)
    def copy(self, text: str):
        cb = QGuiApplication.clipboard()
        if cb is not None:
            cb.setText(text)
