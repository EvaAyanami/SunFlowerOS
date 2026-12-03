"""Smoke test : chaque application charge son QML hors écran, sans aucune erreur QML,
dans les trois thèmes, en visitant toutes les pages."""
import unittest

from tests import _helpers as H


class QmlSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qapp = H.qapp()
        from sunflower_ui import app
        cls.app = app

    def load(self, app_dir, theme="light", reduce=None):
        m = H.load_main(app_dir)
        argv = ["--theme", theme] + (["--reduce-motion"] if reduce else [])
        args = m.parser().parse_args(argv)
        _, engine, ctx, warnings = self.app.create(m.APP_ID, "test", m.QML, m.build, args)
        return engine, ctx, warnings

    def check(self, app_dir, theme):
        engine, ctx, warnings = self.load(app_dir, theme, reduce=(theme == "high-contrast"))
        try:
            roots = engine.rootObjects()
            self.assertEqual(len(roots), 1, "\n".join(warnings))
            root = roots[0]
            H.wait_until(lambda: False, 400)              # laisse finir les détections en arrière-plan
            pages = root.property("pages")
            n = len(pages.toVariant() if hasattr(pages, "toVariant") else pages)
            self.assertGreater(n, 1)
            for i in range(n):
                root.setProperty("currentPage", i)
                H.wait_until(lambda: False, 30)
            img = root.grabWindow()
            self.assertFalse(img.isNull())
            self.assertEqual(warnings, [], f"{app_dir} [{theme}] :\n" + "\n".join(warnings))
        finally:
            self.app.destroy(engine)
            self._keep.append(ctx)                   # les ponts survivent au moteur jusqu'à la fin

    _keep: list = []

    def test_all_apps_all_themes(self):
        for d in H.APP_DIRS:
            for theme in ("light", "dark", "high-contrast"):
                with self.subTest(app=d, theme=theme):
                    self.check(d, theme)


if __name__ == "__main__":
    unittest.main()
