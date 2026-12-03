# Tests

## Exécuter
```bash
python3 -m unittest discover -s core/tests -v      # bibliothèque (stdlib uniquement)
python3 -m unittest discover -s applications/tests  # ponts Qt + chargement QML (PySide6 requis)
```

## Ce qui est couvert
| Domaine | Méthode | Statut |
|---|---|---|
| Détection GPU | sorties `lspci -mm -nn -k` réelles en fixtures (Intel+NVIDIA hybride, AMD APU+dGPU, GTX 1060, VM virtio), arborescence sysfs simulée | automatisé |
| Plan de pilotes | hybride, pré-Turing, VM, aucun GPU | automatisé |
| Modules/profils | cohérence des manifestes, noms valides, module requis non supprimable | automatisé |
| Paquets | variantes GPU d'Ollama, AUR opt-in, rejet d'injection, parsing `pacman -Si` | automatisé |
| IA | estimation mémoire monotone, cibles GPU/CPU | automatisé |
| Diagnostic | règles « cause probable », commande absente, masquage de secrets | automatisé |
| Apparence | commandes Plasma générées, validation | automatisé |

## Ce qui n'est PAS encore testé (aucun résultat n'est revendiqué)
Démarrage de l'ISO, installateur, Wayland/XWayland, pilotes sur matériel réel AMD/NVIDIA/Intel/hybride,
audio, Wi-Fi, Bluetooth, performances. Procédure prévue : `scripts/test-iso-qemu.sh` puis matrice matérielle
dans `docs/COMPATIBILITY.md`, résultats consignés dans `tests/results/` avec date, matériel et logs.
