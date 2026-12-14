# Kora

Copilote IA de terminal pour un alternant en BTS Gestion de la PME. Un seul fichier Python, rien à installer pour démarrer.

Kora fait cinq choses :

- **entretien** : un recruteur de PME te pose des questions, tu réponds comme à l'oral, tu reçois une note et un conseil après chaque réponse.
- **revise** : 38 fiches sur les quatre blocs du BTS, revues par répétition espacée. Ce que tu sais revient rarement, ce que tu rates revient demain.
- **rappro** : rapprochement bancaire entre un export de relevé (Qonto ou autre) et ta liste de factures. Paiements partiels, opérations sans justificatif, factures en retard.
- **relance** : brouillons de relance pour chaque facture en retard, avec un ton qui monte selon le retard.
- **journal** : tu notes ce que tu fais en alternance, Kora classe par bloc du BTS et en tire des fiches de situation professionnelle.

## Lancer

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

Sans IA, tout fonctionne avec des règles locales. Avec l'IA (Claude), le recruteur rebondit sur tes réponses, les corrections de révision sont plus fines, les relances et les fiches sont rédigées.

```bash
pip install anthropic
```

```bash
export ANTHROPIC_API_KEY="ta-clé"
```

`./kora.py profil` indique si l'IA est active. `--local` sur une commande force le mode sans IA.

## Exemples

```bash
./kora.py entretien --offre kora-exemples/offre.txt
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

Tout reste sur ta machine, dans `~/.kora/` (profil, progression de révision, journal, historique d'entretiens). Pour changer d'endroit : `export KORA_HOME=/autre/dossier`.
