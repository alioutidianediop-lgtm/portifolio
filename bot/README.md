# Bot candidatures

Une petite icône de robot flotte sur ton écran avec « Bot actif ». Elle reste au premier plan, tu peux la glisser où tu veux.

## Ce qu'il fait tout seul
Il cherche des offres toutes les heures, les compare à ton profil (score sur 100), écarte les écoles et les CFA, rédige une lettre pour chaque bonne offre et prépare le mail. Il garde un suivi et fixe une relance à 7 jours quand tu passes une offre en « Postulé ».

## Analyser une offre et générer un CV sur mesure
Dans le suivi, clique sur « Analyser une offre » (ou « CV sur mesure » sous une offre trouvée par le bot). Colle l'annonce : tu vois le score de ton CV de base et celui du CV optimisé, les mots-clés que tu as déjà et ceux qui manquent. Coche seulement les compétences que tu maîtrises vraiment, puis télécharge le CV en PDF. Le PDF est en texte pur, une seule colonne, sans image ni tableau, donc lisible par les logiciels de tri (ATS). Le CV reprend les mots exacts de l'annonce pour tes compétences réelles, remonte les missions les plus pertinentes et n'invente rien.

## Fraîcheur
Seules les offres de moins de 30 jours sont gardées. Change `jours_max` dans `config.json` (21, 25, 30...).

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
Ton CV (expériences, outils, compétences possédées) est dans la section `cv` de `config.json` : mets-le à jour quand tu progresses. Tout est dans `config.json` : mots-clés, départements, compétences et leur poids, mots à exclure, score minimum, fréquence.
