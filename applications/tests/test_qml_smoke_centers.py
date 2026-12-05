"""Smoke test des centres Réseau, Sauvegarde, Sécurité, Jeux, Windows et Virtualisation :
QML chargé hors écran, sans aucun avertissement, dans les trois thèmes, toutes pages visitées."""
import unittest

from tests import test_qml_smoke as base

CENTERS = ["network-center", "backup-center", "security-center", "gaming-center", "windows-center",
           "virtualization-center"]


class CentersQmlSmoke(base.QmlSmoke):
    def test_all_apps_all_themes(self):
        for d in CENTERS:
            for theme in ("light", "dark", "high-contrast"):
                with self.subTest(app=d, theme=theme):
                    self.check(d, theme)


if __name__ == "__main__":
    unittest.main()
