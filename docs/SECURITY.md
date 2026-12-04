# Sécurité

## Principes appliqués dans le code
- **Pas de root implicite** : `sunflower-core` construit des commandes ; les applications tournent
  en utilisateur et toute action système passe par `pkexec` (Polkit), commande affichée avant exécution.
- **Validation des entrées** : les noms de paquets/services sont validés (`pkg._check`) — un nom commençant
  par `-` ou contenant des caractères shell est refusé (test `test_injection_rejected`). Aucune commande
  n'est passée à un shell (`subprocess` avec liste d'arguments).
- **AUR opt-in** : jamais installé sans `--aur` / case cochée ; étiqueté « communautaire, NON vérifié ».
- **Pas de télémétrie** : aucun composant Sunflower n'émet de requête réseau en arrière-plan.
  L'AI Center ne contacte un fournisseur cloud qu'après configuration explicite, avec badge « ☁ cloud ».
- **Clés API** : stockées uniquement via Secret Service (KWallet) ; jamais dans un fichier ni dans les logs.
  Le Debug Center masque les motifs `api_key=`, `token=`, `password=`, `secret=` dans ses rapports.
- **Diagnostic honnête** : une commande absente est signalée « non disponible », jamais simulée ;
  les analyses parlent de « cause probable ».
- **Cybersécurité** : module optionnel, outils standards des dépôts, usage légal rappelé ; aucun outil
  offensif développé par le projet.

## Signaler une vulnérabilité
Ouvrir un *security advisory* privé sur le dépôt GitHub (onglet Security) plutôt qu'une issue publique.

## Chiffrement du disque et effacement après échecs (options)
- **Chiffrement (LUKS2)** : case « Chiffrer le système » de l'installateur (mode « Effacer le disque »).
  Désactivé par défaut. Déverrouillage au démarrage par l'initramfs systemd (`sd-encrypt`).
- **Effacement après N mots de passe faux d'affilée** (désactivé par défaut, disque chiffré requis) :
  `sunflower guard enable --max 5 --yes`, ou l'interrupteur de la page Confidentialité du Bienvenue.
  - Au démarrage, `sunflower-luks-guard` (initramfs) demande le mot de passe avant `systemd-cryptsetup`.
  - Le compteur est dans l'en-tête LUKS2 (champ `subsystem`) : il survit aux redémarrages et il est
    incrémenté **avant** chaque essai (couper le courant ne le remet pas à zéro) ; 0 après un succès.
  - Au N-ième échec : `cryptsetup erase` détruit toutes les clés → données **irrécupérables**, puis arrêt.
  - Limites : protège le mot de passe **du disque**, pas celui de la session ; quelqu'un qui copie le
    disque avant d'essayer contourne le compteur (le chiffrement, lui, reste) ; un seul volume (la racine).
  - Désactiver : `sunflower guard disable`. Test réel sur volume LUKS2 : `core/luks-guard/test-guard.sh` (CI).
