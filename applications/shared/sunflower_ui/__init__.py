"""sunflower_ui : ponts Qt (PySide6) entre sunflower-core et les interfaces QML Sunflower.

Toute la logique système reste dans `sunflower_core` ; ce paquet ne fait que l'exposer au
QML (propriétés, signaux), l'exécuter sans bloquer l'interface et montrer chaque commande
privilégiée avant exécution.
"""
