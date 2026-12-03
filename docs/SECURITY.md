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
