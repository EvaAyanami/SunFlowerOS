"""Smoke test de Learning Lab, Project Studio, AI Lab, Cybersecurity Lab, File Center et Terminal :
QML chargé hors écran, sans aucun avertissement, dans les trois thèmes, toutes pages visitées."""
import unittest

from tests import test_qml_smoke as base

LABS = ["learning-lab", "project-studio", "ai-lab", "cybersecurity-lab", "file-center", "terminal"]


class LabsQmlSmoke(base.QmlSmoke):
    def test_all_apps_all_themes(self):
        for d in LABS:
            for theme in ("light", "dark", "high-contrast"):
                with self.subTest(app=d, theme=theme):
                    self.check(d, theme)


if __name__ == "__main__":
    unittest.main()
