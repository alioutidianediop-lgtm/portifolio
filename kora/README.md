# Kora

Copilote IA de terminal pour un étudiant en BTS Gestion de la PME. Un seul fichier Python, rien à installer pour démarrer.

Kora fait huit choses :

- **entretien** : stage, alternance ou admission en école. Un recruteur (ou un jury) te pose des questions, tu réponds comme à l'oral, tu reçois une note et un conseil après chaque réponse.
- **echeance** : tes dates limites avec compte à rebours, affichées à l'ouverture de Kora.
- **anglais** : quiz de vocabulaire professionnel, et en mode IA une conversation corrigée à chaque réponse.
- **point** : préparer un bilan avec ton tuteur (fin de période d'essai, point d'étape) à partir de ton journal.
- **revise** : 38 fiches sur les quatre blocs du BTS, revues par répétition espacée. Ce que tu sais revient rarement, ce que tu rates revient demain.
- **rappro** : rapprochement bancaire entre un export de relevé (Qonto ou autre) et ta liste de factures. Paiements partiels, opérations sans justificatif, factures en retard.
- **relance** : brouillons de relance pour chaque facture en retard, avec un ton qui monte selon le retard.
- **journal** : tu notes ce que tu fais en alternance, Kora classe par bloc du BTS et en tire des fiches de situation professionnelle.

## Version web

Kora existe aussi en site, dans ce même dossier (`index.html`, `web.js`, `web.css`, `data.js`). Une fois sur la branche `main`, GitHub Pages le publie à cette adresse :

https://alioutidianediop-lgtm.github.io/portifolio/kora/

Tout se passe dans le navigateur : tes données restent dans le stockage local de l'appareil. L'onglet Réglages permet d'ajouter une clé API pour l'IA, et d'exporter une sauvegarde pour passer d'un appareil à l'autre. Les questions, fiches et mots d'anglais viennent de `kora.py` : après une modification, relance `python3 generer_data.py` pour mettre `data.js` à jour.

## Lancer dans le terminal

```bash
cd kora
chmod +x kora.py
./kora.py demo
./kora.py
```

`demo` crée des fichiers d'exemple dans `kora-exemples/`. Sans argument, Kora ouvre un menu.

Pour l'avoir partout dans le terminal :

```bash
echo "alias kora='$PWD/kora.py'" >> ~/.bashrc && source ~/.bashrc
```

## Activer l'IA

Sans IA, tout fonctionne avec des règles locales. Avec l'IA, le recruteur rebondit sur tes réponses, les corrections de révision sont plus fines, les relances et les fiches sont rédigées.

Deux possibilités. **Gemini, gratuit** : crée une clé sur aistudio.google.com (bouton « Get API key »), avec des quotas limités par jour. **Claude, payant** : clé sur console.anthropic.com.

Sur le site, colle la clé dans Réglages : Kora reconnaît laquelle c'est. Dans le terminal :

```bash
export GEMINI_API_KEY="ta-clé-gemini"
```

ou, pour Claude :

```bash
pip install anthropic && export ANTHROPIC_API_KEY="ta-clé"
```

`./kora.py profil` indique quelle IA est active. `--local` sur une commande force le mode sans IA. Si Google renomme ses modèles, change le modèle dans Réglages (site) ou avec `export KORA_MODELE_GEMINI=...` (terminal).

## Exemples

```bash
./kora.py entretien --type stage --entreprise "Nom de l'entreprise"
./kora.py entretien --type ecole --entreprise "Nom de la licence"
./kora.py entretien --type alternance --offre kora-exemples/offre.txt
./kora.py echeance ajoute 11/03/2027 "Dossier de candidature" --heure 18:00
./kora.py echeance fait 1
./kora.py anglais --theme entretien
./kora.py anglais --conversation
./kora.py point "Bilan de période d'essai"
./kora.py revise --bloc 3
./kora.py revise --generer "la paie et les cotisations sociales"
./kora.py rappro kora-exemples/releve.csv kora-exemples/factures.csv --export rapport.csv --analyse
./kora.py relance kora-exemples/factures.csv --releve kora-exemples/releve.csv --voir
./kora.py journal ajoute "Saisie de 14 factures fournisseurs sur Pennylane"
./kora.py journal bilan
./kora.py journal fiche --bloc 1
```

## Format des CSV

Séparateur `;` ou `,`, montants au format français ou anglais. Kora reconnaît les colonnes par leur nom.

Relevé : une date, un montant (ou débit et crédit), un libellé ou une contrepartie.

Factures : un numéro, un client ou fournisseur, une date, une échéance, un montant TTC. Une colonne `type` (client ou fournisseur), `statut` et `email` sont facultatives.

## Données

Tout reste sur ta machine, dans `~/.kora/` (profil, échéances, progression de révision, journal, historique d'entretiens et d'anglais). Pour changer d'endroit : `export KORA_HOME=/autre/dossier`.
