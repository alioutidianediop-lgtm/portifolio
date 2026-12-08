# Bot candidatures

Une petite icône de robot flotte sur ton écran avec « Bot actif ». Elle reste au premier plan, tu peux la glisser où tu veux.

## Ce qu'il fait tout seul
Il cherche des offres toutes les heures, les compare à ton profil (score sur 100), écarte les écoles et les CFA, rédige une lettre pour chaque bonne offre et prépare le mail. Il garde un suivi et fixe une relance à 7 jours quand tu passes une offre en « Postulé ».

## Ce qu'il te laisse
L'envoi. Tu relis la lettre, tu cliques sur « Préparer le mail » ou « Voir l'offre », tu envoies. Un bot qui postule seul sans relecture se fait bloquer par les sites et envoie des candidatures faibles.

## Lancer
Installe Python 3.9 ou plus (python.org, coche « Add to PATH »). Puis dans ce dossier :

    python bot.py          (sous Windows : double-clic sur lancer.bat)
    python bot.py --demo   (test avec de fausses offres, sans clé)

Clic sur l'icône : menu (suivi, chercher maintenant, pause, quitter). Le suivi s'ouvre sur http://127.0.0.1:8765

## Brancher les vraies offres
Crée un compte gratuit sur francetravail.io, demande l'API « Offres d'emploi », puis mets `client_id` et `client_secret` dans `config.json`. Règle aussi `mail_candidat` et `telephone`.

## Lettres avec l'IA (facultatif)
Mets `"actif": true` dans `ia` de `config.json` et définis la variable ANTHROPIC_API_KEY. Sans cela, le bot utilise un modèle de lettre simple basé sur ton profil. Il n'invente rien.

## Réglages
Tout est dans `config.json` : mots-clés, départements, compétences et leur poids, mots à exclure, score minimum, fréquence.
