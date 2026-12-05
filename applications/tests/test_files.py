"""File Center : lecture du XBEL des fichiers récents, classement des aperçus, texte, favoris."""
import sys
import unittest

from tests import _helpers as H

sys.path.insert(0, str(H.APPS / "file-center"))
import files_bridge as fb  # noqa: E402

XBEL = """<?xml version="1.0" encoding="UTF-8"?>
<xbel version="1.0" xmlns:bookmark="http://www.freedesktop.org/standards/desktop-bookmarks"
      xmlns:mime="http://www.freedesktop.org/standards/shared-mime-info">
  <bookmark href="file://{d}/Rapport%20final.pdf" added="2026-12-01T08:00:00Z" modified="2026-12-03T10:00:00.123456Z" visited="2026-12-03T10:00:00Z">
    <info><metadata owner="http://freedesktop.org"><mime:mime-type type="application/pdf"/></metadata></info>
  </bookmark>
  <bookmark href="https://example.org/page" added="2026-12-04T08:00:00Z" modified="2026-12-04T08:00:00Z" visited="2026-12-04T08:00:00Z"/>
  <bookmark href="file://{d}/notes.txt" added="2026-12-02T08:00:00Z" modified="2026-12-04T09:00:00Z" visited="2026-12-04T09:00:00Z">
    <info><metadata owner="http://freedesktop.org"><mime:mime-type type="text/plain"/></metadata></info>
  </bookmark>
  <bookmark href="file://{d}/supprime.txt" added="2026-12-05T08:00:00Z" modified="2026-12-05T08:00:00Z" visited="2026-12-05T08:00:00Z"/>
</xbel>"""


class Recent(unittest.TestCase):
    def test_parse_xbel(self):
        r = fb.parse_xbel(XBEL.format(d="/home/eleve"))
        self.assertEqual([x["path"] for x in r], ["/home/eleve/supprime.txt", "/home/eleve/notes.txt",
                                                  "/home/eleve/Rapport final.pdf"])      # URL décodée, http ignoré
        self.assertEqual(r[2]["mime"], "application/pdf")
        self.assertEqual(fb.parse_xbel("<pas du xml"), [])

    def test_recent_keeps_existing_files(self):
        d = H.tmpdir()
        (d / "Rapport final.pdf").write_bytes(b"%PDF")
        (d / "notes.txt").write_text("x")
        x = d / "recently-used.xbel"
        x.write_text(XBEL.format(d=d))
        self.assertEqual([r["name"] for r in fb.recent_files(x)], ["notes.txt", "Rapport final.pdf"])
        self.assertEqual(fb.recent_files(d / "absent.xbel"), [])


class Preview(unittest.TestCase):
    def test_classify(self):
        d = H.tmpdir()
        f = d / "f"; f.write_text("x")
        imgs = {"image/png"}
        self.assertEqual(fb.classify(d, "inode/directory", imgs), "dir")
        self.assertEqual(fb.classify(f, "image/png", imgs), "image")
        self.assertEqual(fb.classify(f, "application/pdf", imgs | {"application/pdf"}), "pdf")
        self.assertEqual(fb.classify(f, "application/x-shellscript", imgs, is_text=True), "text")
        self.assertEqual(fb.classify(f, "application/zip", imgs), "other")

    def test_read_text(self):
        d = H.tmpdir()
        (d / "a.txt").write_text("é" * 10)
        self.assertEqual(fb.read_text(d / "a.txt"), ("é" * 10, False))
        (d / "big.txt").write_text("a" * 50)
        self.assertEqual(fb.read_text(d / "big.txt", limit=10), ("a" * 10, True))
        (d / "bin").write_bytes(b"ab\x00cd")
        with self.assertRaises(ValueError):
            fb.read_text(d / "bin")

    def test_bridge_preview_and_favorites(self):
        H.qapp()
        d = H.tmpdir()
        (d / "n.md").write_text("# Titre")
        b = fb.FilesBridge(fav_file=d / "files.json", xbel=d / "none.xbel")
        b.preview(str(d / "n.md"))
        self.assertEqual((b.current["kind"], b.current["text"]), ("text", "# Titre"))
        b.addFavorite(str(d))
        self.assertIn(str(d), fb.load_favorites(d / "files.json"))
        self.assertTrue(any(p["path"] == str(d) and p["custom"] for p in b.places))
        b.removeFavorite(str(d))
        self.assertEqual(fb.load_favorites(d / "files.json"), [])
        self.assertTrue(all(v["used"] <= 1 for v in b.volumes))
        self.assertEqual(fb.human_size(1536), "1,5 Ko")


if __name__ == "__main__":
    unittest.main()
