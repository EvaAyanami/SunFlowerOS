"""Cybersecurity Lab — chaînes françaises (clés cyber_*). Paramètres : %1, %2…"""

STRINGS: dict[str, str] = {
    "app_cyberlab": "Cybersecurity Lab",
    "cyber_nav_ethics": "Éthique et loi",
    "cyber_nav_tools": "Outils",
    "cyber_nav_header_labs": "Ateliers",
    "cyber_nav_nmap": "Scan de ports",
    "cyber_nav_john": "Mots de passe",
    "cyber_nav_yara": "Règles YARA",
    "cyber_nav_files": "Analyse de fichiers",
    "cyber_ethics_title": "Avant de commencer",
    "cyber_ethics_sub": "Des ateliers pour comprendre la sécurité, sur votre propre machine.",
    "cyber_legal": "N'utilisez ces outils que sur des systèmes qui vous appartiennent ou pour lesquels vous avez une "
                   "autorisation écrite. En France, accéder ou se maintenir sans droit dans un système informatique "
                   "est un délit (Code pénal, articles 323-1 et suivants), même sans rien casser.",
    "cyber_rules_title": "Les règles de ce laboratoire",
    "cyber_rules": "1. Les scans ne visent que <b>127.0.0.1</b> (votre machine) ou un <b>réseau privé de laboratoire</b> "
                   "que vous contrôlez (par exemple une machine virtuelle), au plus 256 adresses.<br>"
                   "2. Les hachages à casser sont <b>générés ici</b>, à partir de mots faibles connus.<br>"
                   "3. Les règles YARA et les analyses portent sur des <b>échantillons inoffensifs</b> créés ici, "
                   "ou sur un fichier local que vous choisissez.<br>"
                   "4. Chaque commande est <b>affichée avant d'être lancée</b>, sans droits administrateur.",
    "cyber_links_title": "Pour aller plus loin",
    "cyber_links": "<a href=\"https://nmap.org/book/legal-issues.html\">Nmap : questions juridiques (en anglais)</a><br>"
                   "<a href=\"https://www.cybermalveillance.gouv.fr/\">Cybermalveillance.gouv.fr : assistance et prévention</a><br>"
                   "<a href=\"https://cyber.gouv.fr/\">ANSSI : guides et bonnes pratiques</a><br>"
                   "<a href=\"https://www.legifrance.gouv.fr/\">Légifrance : Code pénal, articles 323-1 à 323-8</a>",
    "cyber_ack": "J'ai compris : je n'analyse que ce que j'ai le droit d'analyser",
    "cyber_ack_desc": "Nécessaire pour lancer les ateliers. Enregistré dans ~/.local/share/sunflower/cyberlab.json.",
    "cyber_ack_first": "Acceptez d'abord les règles (page Éthique et loi).",
    "cyber_banner": "Cibles locales uniquement : votre machine ou votre laboratoire privé.",
    "cyber_banner_ack": "Lisez et acceptez les règles (page Éthique et loi) pour lancer cet atelier.",
    "cyber_tools_title": "Installer les outils",
    "cyber_tools_sub": "Module « Laboratoire cybersécurité » (john, yara, binwalk…) et « Outils réseau » (nmap).",
    "cyber_steps": "Objectif et étapes",
    "cyber_tool_missing": "absent",
    "cyber_run_title": "Lancer l'atelier",
    "cyber_run": "Lancer…",
    "cyber_target": "Cible",
    "cyber_target_rule": "Acceptées : localhost, une adresse ou un réseau CIDR privé (127/8, 10/8, 172.16/12, 192.168/16, "
                         "::1, fd00::/8) de 256 adresses au plus. Les noms d'hôte sont refusés : ils pourraient pointer ailleurs.",
    "cyber_err_target_format": "Saisissez une adresse IP ou un réseau CIDR (ex. 127.0.0.1 ou 192.168.56.0/24).",
    "cyber_err_target_size": "Réseau trop grand : 256 adresses au plus (/24 en IPv4).",
    "cyber_err_target_public": "Adresse publique refusée : seuls votre machine et les réseaux privés de laboratoire sont autorisés.",
    "cyber_nmap_title": "Scan de ports avec nmap",
    "cyber_nmap_sub": "Découvrir quels services écoutent sur votre machine.",
    "cyber_nmap_steps": "1. Lancez le scan de <b>127.0.0.1</b> : nmap tente une connexion TCP (-sT, sans droits root) "
                        "sur les 100 ports les plus courants.<br>"
                        "2. Lisez le résultat : <i>open</i> = un service accepte les connexions, <i>closed</i> = rien n'écoute.<br>"
                        "3. Comparez avec <tt>ss -tln</tt> : quels services n'écoutent que sur 127.0.0.1 ?<br>"
                        "4. Avec une machine virtuelle sur un réseau privé (ex. 192.168.56.0/24), scannez-la et "
                        "fermez les services inutiles.",
    "cyber_why_nmap": "Scan TCP des 100 ports les plus courants de %1",
    "cyber_title_nmap": "Scan de ports (nmap)",
    "cyber_john_title": "Casser des mots de passe faibles",
    "cyber_john_sub": "Comprendre pourquoi un mot de passe court ou courant ne protège rien.",
    "cyber_john_steps": "1. Les empreintes ci-dessous sont des MD5 de mots courants, générés pour l'exercice.<br>"
                        "2. Lancez John the Ripper avec une liste de mots : il hache chaque mot et compare.<br>"
                        "3. La seconde commande (<tt>--show</tt>) affiche les mots retrouvés.<br>"
                        "4. Retenez : MD5 sans sel est instantané à attaquer. Les systèmes sérieux utilisent "
                        "yescrypt, bcrypt ou Argon2, et un gestionnaire de mots de passe vous évite les mots devinables.",
    "cyber_hashes": "Empreintes d'entraînement",
    "cyber_hashes_sub": "Format « utilisateur:md5 », générées sur cette machine.",
    "cyber_new_hashes": "Nouveau tirage",
    "cyber_why_john": "Attaque par dictionnaire des empreintes d'entraînement",
    "cyber_why_john_show": "Afficher les mots de passe retrouvés",
    "cyber_title_john": "John the Ripper — empreintes d'entraînement",
    "cyber_yara_title": "Écrire une règle YARA",
    "cyber_yara_sub": "Décrire ce qui caractérise un fichier suspect, puis le rechercher.",
    "cyber_yara_steps": "1. La règle cherche un marqueur texte et une URL en .invalid.<br>"
                        "2. Lancez-la sur les échantillons : seul <tt>marque.txt</tt> doit correspondre.<br>"
                        "3. Modifiez la règle (une autre chaîne, une condition <tt>all of them</tt>…) et relancez.<br>"
                        "4. L'option -s affiche les chaînes trouvées et leur position.",
    "cyber_rule": "Règle",
    "cyber_rule_sub": "Testée sur %1",
    "cyber_why_yara": "Appliquer la règle aux échantillons d'entraînement",
    "cyber_title_yara": "YARA — échantillons d'entraînement",
    "cyber_files_title": "Analyser un fichier",
    "cyber_files_sub": "Identifier un fichier sans l'ouvrir ni l'exécuter.",
    "cyber_files_steps": "1. <tt>file</tt> identifie le type réel d'après le contenu, pas d'après l'extension.<br>"
                         "2. <tt>strings</tt> extrait les textes lisibles : messages, URL, chemins.<br>"
                         "3. <tt>binwalk</tt> repère des données incrustées : l'échantillon contient une archive ZIP cachée.<br>"
                         "4. Aucun de ces outils n'exécute le fichier analysé.",
    "cyber_file": "Fichier analysé",
    "cyber_choose": "Choisir…",
    "cyber_sample": "Échantillon",
    "cyber_err_file": "Choisissez un fichier existant.",
    "cyber_why_file": "Identifier le type du fichier",
    "cyber_why_strings": "Extraire les chaînes lisibles (8 caractères ou plus)",
    "cyber_why_binwalk": "Rechercher des données incrustées",
    "cyber_title_file": "Analyse : file",
    "cyber_title_strings": "Analyse : strings",
    "cyber_title_binwalk": "Analyse : binwalk",
}
