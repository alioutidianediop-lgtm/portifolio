#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KORA : copilote IA de terminal pour un alternant en BTS Gestion de la PME.

Huit modules, pensés pour ce que tu vis en ce moment :
  entretien   simulateur d'entretien de stage, d'alternance ou d'école, retour à chaque réponse
  echeance    tes dates limites avec compte à rebours (candidatures, oraux, démarches)
  anglais     quiz de vocabulaire pro et conversation corrigée, niveau B1 vers B2
  point       préparer un bilan avec ton tuteur (fin de période d'essai, point d'étape)
  revise      révision du BTS GPME par répétition espacée (boîtes de Leitner)
  rappro      rapprochement bancaire : relevé (export Qonto ou autre) contre factures
  relance     brouillons de relance pour les factures en retard, ton adapté au retard
  journal     carnet d'alternance qui se transforme en fiches de situation pro pour le BTS

Fonctionne sans rien installer (mode local). Avec le paquet `anthropic` et une clé,
les modules passent en mode IA : le recruteur te relance, les corrections sont fines,
les fiches sont rédigées.

Usage rapide :
  ./kora.py                 menu interactif
  ./kora.py demo            crée des fichiers d'exemple pour tout essayer
  ./kora.py --aide          toutes les commandes
"""

import argparse
import csv
import datetime as dt
import difflib
import json
import os
import random
import re
import shutil
import sys
import textwrap
import unicodedata
from pathlib import Path

VERSION = "1.2.0"
SOURCE = ("https://raw.githubusercontent.com/alioutidianediop-lgtm/portifolio/"
          "claude/busy-ritchie-e21sa5/kora/kora.py")
MODELE = "claude-opus-5-5"
DOSSIER = Path(os.environ.get("KORA_HOME", Path.home() / ".kora"))
AUJOURDHUI = dt.date.today()

# ═══════════════════════════════════════════════════════════════════════════
#  Affichage terminal
# ═══════════════════════════════════════════════════════════════════════════

COULEURS = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def _c(code):
    return (lambda s: f"\033[{code}m{s}\033[0m") if COULEURS else (lambda s: str(s))


gras, dim, rouge, vert, jaune = _c("1"), _c("2"), _c("31"), _c("32"), _c("33")
bleu, magenta, cyan, ocre = _c("34"), _c("35"), _c("36"), _c("38;5;178")


def largeur():
    return max(60, min(100, shutil.get_terminal_size((90, 24)).columns))


def visible(s):
    return len(re.sub(r"\033\[[0-9;]*m", "", str(s)))


def ligne(car="─"):
    print(dim(car * largeur()))


def titre(texte, sous=""):
    print()
    print(ocre(gras("◆ " + texte.upper())) + (dim("  " + sous) if sous else ""))
    ligne()


def para(texte, retrait=2):
    for bloc in str(texte).split("\n"):
        if not bloc.strip():
            print()
            continue
        print(textwrap.fill(bloc, width=largeur() - retrait, initial_indent=" " * retrait,
                            subsequent_indent=" " * retrait))


def info(t):
    print(cyan("  › ") + t)


def ok(t):
    print(vert("  ✔ ") + t)


def alerte(t):
    print(jaune("  ! ") + t)


def erreur(t):
    print(rouge("  ✘ ") + t)


def barre(valeur, total, n=24):
    total = total or 1
    plein = int(round(n * min(valeur, total) / total))
    ratio = valeur / total
    coul = vert if ratio >= 0.7 else jaune if ratio >= 0.4 else rouge
    return coul("█" * plein) + dim("░" * (n - plein))


def tableau(entetes, lignes, alignes=None):
    """Tableau simple en texte, colonnes tronquées pour tenir dans la fenêtre."""
    if not lignes:
        print(dim("  (rien à afficher)"))
        return
    alignes = alignes or ["<"] * len(entetes)
    cols = [[str(e)] + [str(l[i]) for l in lignes] for i, e in enumerate(entetes)]
    tailles = [max(visible(x) for x in col) for col in cols]
    dispo = largeur() - 2 - 3 * (len(entetes) - 1)
    while sum(tailles) > dispo:
        i = tailles.index(max(tailles))
        tailles[i] -= 1

    def cellule(txt, t, a):
        txt = str(txt)
        if visible(txt) > t:
            brut = re.sub(r"\033\[[0-9;]*m", "", txt)
            txt = brut[: max(1, t - 1)] + "…"
        pad = " " * (t - visible(txt))
        return pad + txt if a == ">" else txt + pad

    print("  " + dim(" │ ").join(gras(cellule(e, tailles[i], alignes[i])) for i, e in enumerate(entetes)))
    print("  " + dim("─┼─".join("─" * t for t in tailles)))
    for l in lignes:
        print("  " + dim(" │ ").join(cellule(l[i], tailles[i], alignes[i]) for i in range(len(entetes))))


def demander(question, defaut=""):
    suffixe = dim(f" [{defaut}]") if defaut else ""
    try:
        rep = input(magenta("  ? ") + question + suffixe + " ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        raise SystemExit(0)
    return rep or defaut


def saisir_long(consigne):
    """Saisie sur plusieurs lignes, terminée par une ligne vide."""
    print(dim("  " + consigne + " (ligne vide pour valider)"))
    lignes = []
    while True:
        try:
            l = input(dim("  │ "))
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not l.strip():
            break
        lignes.append(l)
    return "\n".join(lignes).strip()


def choix(options, question="Ton choix"):
    for i, (cle, libelle) in enumerate(options, 1):
        print(f"  {ocre(str(i))}  {libelle}")
    while True:
        r = demander(question)
        if r.isdigit() and 1 <= int(r) <= len(options):
            return options[int(r) - 1][0]
        for cle, _ in options:
            if r.lower() == str(cle).lower():
                return cle
        alerte("Tape le numéro d'une option.")


# ═══════════════════════════════════════════════════════════════════════════
#  Stockage local (~/.kora)
# ═══════════════════════════════════════════════════════════════════════════

def charger(nom, defaut):
    f = DOSSIER / f"{nom}.json"
    if not f.exists():
        return defaut
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        alerte(f"{f} est illisible, je repars de zéro pour ce fichier.")
        return defaut


def sauver(nom, donnees):
    DOSSIER.mkdir(parents=True, exist_ok=True)
    f = DOSSIER / f"{nom}.json"
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(donnees, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(f)


PROFIL_DEFAUT = {
    "prenom": "Aliou",
    "nom": "Aliou Tidiane Diop",
    "formation": "BTS Gestion de la PME (SKALE, Antony), session 2027",
    "rythme": "2 jours école, 3 jours entreprise",
    "ville": "Sucy-en-Brie, mobile en Île-de-France",
    "outils": ["Odoo", "Pennylane", "Qonto", "Excel", "Google Workspace", "HTML/CSS/JS"],
    "experiences": [
        "Assistant de gestion chez Hetep-Iaout Services : environ 17 factures par semaine sur "
        "Pennylane, 169 dossiers salariés suivis sur Excel, rapprochements bancaires sur Qonto",
        "Assistant de direction chez MJM Post Prod : agendas de 7 collaborateurs, comptes rendus, "
        "dossiers de réunion, standard (environ 13 appels et courriers par semaine)",
        "Conseiller client chez Jumia Sénégal : commandes, litiges, suivi multicanal",
    ],
    "entreprise": "",
    "signature": "",
}


def profil():
    p = dict(PROFIL_DEFAUT)
    p.update(charger("profil", {}))
    return p


# ═══════════════════════════════════════════════════════════════════════════
#  Outils texte, montants, dates
# ═══════════════════════════════════════════════════════════════════════════

def norm(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[’‘`]", "'", s)


def mots(s):
    return [m for m in re.findall(r"[a-z0-9]+", norm(s)) if len(m) > 2]


def similarite(a, b):
    """Proximité entre deux libellés, entre 0 et 1, robuste à l'ordre des mots."""
    ma, mb = set(mots(a)), set(mots(b))
    if not ma or not mb:
        return 0.0
    commun = len(ma & mb) / min(len(ma), len(mb))
    seq = difflib.SequenceMatcher(None, " ".join(sorted(ma)), " ".join(sorted(mb))).ratio()
    return max(commun, seq * 0.9)


def montant(txt):
    """'1 234,56 €', '-89.90', '1.234,56' -> float. None si vide."""
    if txt is None:
        return None
    s = str(txt).strip().replace(" ", "").replace("\xa0", "").replace(" ", "")
    s = s.replace("€", "").replace("EUR", "")
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    else:
        s = s.replace(",", ".")
    try:
        v = float(s)
    except ValueError:
        return None
    return -v if neg else v


def euros(v):
    if v is None:
        return "-"
    s = f"{abs(v):,.2f}".replace(",", " ").replace(".", ",")
    return ("-" if v < 0 else "") + s + " €"


def date_fr(txt):
    if not txt:
        return None
    s = str(txt).strip()[:19]
    for f in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%Y/%m/%d", "%Y-%m-%dT%H:%M:%S",
              "%Y-%m-%d %H:%M:%S", "%d.%m.%Y"):
        try:
            return dt.datetime.strptime(s[: len(dt.datetime.now().strftime(f))], f).date()
        except ValueError:
            continue
    return None


def jour(d):
    return d.strftime("%d/%m/%Y") if d else "-"


# ═══════════════════════════════════════════════════════════════════════════
#  Couche IA (optionnelle)
# ═══════════════════════════════════════════════════════════════════════════

class Gemini:
    """Accès gratuit à Gemini (clé Google AI Studio), sans dépendance : appel HTTP direct."""

    def __init__(self, cle):
        self.cle = cle
        self.modele = os.environ.get("KORA_MODELE_GEMINI", "gemini-flash-latest")

    def repondre(self, systeme, messages, max_tokens):
        import urllib.error
        import urllib.request
        corps = {
            "systemInstruction": {"parts": [{"text": systeme}]},
            "contents": [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
                         for m in messages],
            "generationConfig": {"maxOutputTokens": max(max_tokens, 2000)},
        }
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.modele}:generateContent",
            data=json.dumps(corps).encode("utf-8"),
            headers={"content-type": "application/json", "x-goog-api-key": self.cle}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                raise RuntimeError("quota gratuit Gemini atteint pour le moment, réessaie plus tard ou demain")
            if e.code == 404:
                raise RuntimeError(f"modèle {self.modele} introuvable (change KORA_MODELE_GEMINI)")
            if e.code in (400, 403):
                raise RuntimeError("clé Gemini refusée, vérifie GEMINI_API_KEY")
            raise RuntimeError(f"erreur Gemini {e.code}")
        except OSError:
            raise RuntimeError("pas de connexion à l'API Gemini")
        cand = (d.get("candidates") or [{}])[0]
        if not cand or cand.get("finishReason") == "SAFETY" or d.get("promptFeedback", {}).get("blockReason"):
            raise RuntimeError("Gemini a bloqué cette demande")
        return "".join(x.get("text", "") for x in cand.get("content", {}).get("parts", [])).strip()


class IA:
    """Accès à l'IA : Gemini (gratuit) si GEMINI_API_KEY est défini, sinon Claude via le SDK
    officiel. Si quelque chose manque, Kora reste en mode local."""

    def __init__(self):
        self.client = None
        self.gemini = None
        self.raison = ""
        if os.environ.get("KORA_SANS_IA"):
            self.raison = "désactivée par KORA_SANS_IA"
            return
        cle_gemini = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if cle_gemini:
            self.gemini = Gemini(cle_gemini)
            return
        try:
            import anthropic  # noqa: F401
        except ImportError:
            self.raison = "aucune clé (GEMINI_API_KEY gratuite, ou pip install anthropic pour Claude)"
            return
        self.anthropic = anthropic
        try:
            self.client = anthropic.Anthropic()
        except Exception as e:  # identifiants introuvables, configuration invalide
            self.raison = f"identifiants introuvables ({type(e).__name__})"
            self.client = None

    @property
    def active(self):
        return self.client is not None or self.gemini is not None

    @property
    def nom(self):
        return f"Gemini ({self.gemini.modele})" if self.gemini else f"Claude ({MODELE})"

    def demander(self, systeme, messages, effort="low", afficher=True, max_tokens=4000):
        """Envoie la conversation, affiche la réponse au fil de l'eau, renvoie le texte.
        Renvoie None en cas d'échec : l'appelant bascule alors en mode local."""
        if not self.active:
            return None
        if self.gemini:
            try:
                texte = self.gemini.repondre(systeme, messages, max_tokens)
            except RuntimeError as e:
                erreur(str(e)[:1].upper() + str(e)[1:] + ".")
                self.gemini = None
                self.raison = "erreur pendant la session"
                return None
            if afficher:
                print(cyan("  ┃ ") + texte.replace("\n", "\n" + cyan("  ┃ ")))
            return texte
        a = self.anthropic
        params = dict(model=MODELE, max_tokens=max_tokens, system=systeme, messages=messages,
                      output_config={"effort": effort},
                      betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        try:
            try:
                flux = self.client.beta.messages.stream(**params)
            except TypeError:  # SDK trop ancien : on retire les options récentes
                for k in ("betas", "fallbacks", "output_config"):
                    params.pop(k, None)
                flux = self.client.messages.stream(**params)
            morceaux = []
            with flux as stream:
                if afficher:
                    print(cyan("  ┃ "), end="", flush=True)
                for t in stream.text_stream:
                    morceaux.append(t)
                    if afficher:
                        print(t.replace("\n", "\n" + cyan("  ┃ ")), end="", flush=True)
                final = stream.get_final_message()
            if afficher:
                print()
            if final.stop_reason == "refusal":
                alerte("Le modèle a refusé cette demande. Je passe en mode local.")
                return None
            if final.stop_reason == "max_tokens":
                alerte("Réponse coupée (limite de longueur atteinte).")
            return "".join(morceaux).strip()
        except a.AuthenticationError:
            erreur("Clé API refusée. Vérifie ANTHROPIC_API_KEY ou lance `ant auth login`.")
        except a.PermissionDeniedError:
            erreur("Cette clé n'a pas accès au modèle demandé.")
        except a.RateLimitError:
            erreur("Trop de requêtes pour l'instant. Réessaie dans une minute.")
        except a.APIStatusError as e:
            erreur(f"Erreur de l'API ({e.status_code}) : {getattr(e, 'message', e)}")
        except a.APIConnectionError:
            erreur("Pas de connexion à l'API. Vérifie ton réseau.")
        self.client = None
        self.raison = "erreur pendant la session"
        return None


def contexte_profil():
    p = profil()
    return (f"La personne s'appelle {p['nom']}. Formation : {p['formation']}, rythme {p['rythme']}. "
            f"Lieu : {p['ville']}. Outils maîtrisés : {', '.join(p['outils'])}. "
            "Expériences : " + " ; ".join(p["experiences"]) + ".")


STYLE = ("Écris en français, comme un humain : phrases courtes et variées, ton direct et naturel, "
         "tutoiement. Pas de tiret long, pas d'emojis, pas de formules creuses ni de compliments "
         "gratuits. Pas de markdown : c'est affiché dans un terminal.")

# ═══════════════════════════════════════════════════════════════════════════
#  Module 1 : simulateur d'entretien
# ═══════════════════════════════════════════════════════════════════════════

QUESTIONS = [
    ("ouverture", "Présentez-vous en deux minutes.",
     "Trois temps : qui tu es (BTS GPME, rythme), ce que tu as déjà fait avec un chiffre, "
     "pourquoi cette entreprise."),
    ("experience", "Racontez-moi une journée type pendant votre dernier stage.",
     "Pense Pennylane le matin, Qonto pour le rapprochement, les dossiers salariés sur Excel."),
    ("experience", "Quelle tâche avez-vous le mieux réussie en stage ? Avec quel résultat ?",
     "Méthode STAR : situation, tâche, action, résultat. Le résultat avec un chiffre."),
    ("experience", "Parlez-moi d'une situation difficile avec un client ou un fournisseur.",
     "Les litiges chez Jumia sont parfaits : le problème, ce que tu as fait, comment ça s'est fini."),
    ("experience", "Vous avez fait une erreur au travail. Racontez.",
     "Une vraie erreur, petite. Surtout : comment tu l'as repérée et ce que tu as changé après."),
    ("technique", "Comment faites-vous un rapprochement bancaire ?",
     "Relevé d'un côté, écritures du compte 512 de l'autre, on pointe, on explique chaque écart."),
    ("technique", "Un client a 45 jours de retard de paiement. Que faites-vous ?",
     "Vérifier d'abord (paiement reçu ? litige ?), puis relance écrite, appel, escalade si besoin."),
    ("technique", "Sur quels logiciels êtes-vous opérationnel ?",
     "Pour chaque outil, une action concrète : 'sur Pennylane je saisissais et suivais les factures'."),
    ("organisation", "Trois personnes vous demandent quelque chose d'urgent en même temps. Que faites-vous ?",
     "Urgence réelle, impact, délai. Tu priorises, tu préviens ceux qui attendent."),
    ("organisation", "Comment organisez-vous votre semaine avec 2 jours d'école ?",
     "Montre que tu as pensé au suivi : passation, liste de tâches partagée, rien ne reste en plan."),
    ("soft", "Quels sont vos trois principaux défauts ?",
     "Un vrai défaut, pas une qualité déguisée, et ce que tu fais pour le corriger."),
    ("soft", "Comment vos tuteurs de stage vous décriraient-ils ?",
     "Des mots qu'ils ont vraiment dits, avec un exemple pour chacun."),
    ("projet", "Où vous voyez-vous dans trois ans ?",
     "Cohérent avec la PME : monter en responsabilité, pourquoi pas la RH ou la gestion."),
    ("cloture", "Avez-vous des questions pour nous ?",
     "Toujours oui. Les outils utilisés, qui sera ton tuteur, à quoi ressemble une bonne première année."),
]

# Questions de motivation propres à chaque type d'entretien
MOTIVATION = {
    "stage": [
        ("motivation", "Pourquoi un stage chez nous, et pas dans une autre entreprise ?",
         "Un fait précis sur l'entreprise (activité, site, actualité récente) relié à ce que tu sais faire."),
        ("motivation", "Qu'attendez-vous de ce stage, et que pouvez-vous nous apporter en deux mois ?",
         "Deux mois, c'est court : montre que tu es opérationnel vite (facturation, Excel, suivi de dossiers)."),
        ("motivation", "Que savez-vous de notre groupe et de nos métiers ?",
         "Activité, taille, un chiffre, une actualité. Puis le lien avec le service où tu postules."),
        ("motivation", "Comment un grand groupe peut-il vous servir après une formation tournée vers la PME ?",
         "Les process sont plus cadrés, les volumes plus gros : c'est exactement ce qui te manque pour progresser."),
    ],
    "alternance": [
        ("motivation", "Pourquoi l'alternance, et pourquoi notre entreprise ?",
         "Cite un détail précis de l'entreprise : son activité, sa taille, un outil qu'elle utilise."),
        ("motivation", "Pourquoi le BTS Gestion de la PME ?",
         "Relie le diplôme à ce que tu as aimé en stage : la facturation, le contact, l'organisation."),
    ],
    "ecole": [
        ("motivation", "Pourquoi cette formation, et pourquoi dans notre établissement ?",
         "Un cours ou une spécialité précise du programme, et le lien avec ton projet."),
        ("motivation", "Pourquoi poursuivre en Bac+3 en apprentissage ?",
         "Tu as déjà vu le terrain en BTS : tu veux la théorie du management sans quitter l'entreprise."),
        ("motivation", "Quel est votre projet professionnel à cinq ans ?",
         "Un métier visé, un type de structure, et pourquoi cette formation est l'étape logique."),
        ("motivation", "Un sujet d'actualité économique qui vous a marqué ces derniers mois ?",
         "Choisis-en un que tu maîtrises, donne ton avis, relie-le à la gestion d'une organisation."),
    ],
}

ROLES = {
    "stage": "un ou une responsable qui recrute un stagiaire en gestion pour au moins deux mois",
    "alternance": "un ou une responsable de PME qui recrute un alternant en BTS Gestion de la PME",
    "ecole": ("un membre du jury d'admission d'une licence 3 ou d'un Bac+3 en management en "
              "apprentissage, qui évalue la motivation, le projet et la capacité à suivre"),
}

OUTILS_CONNUS = ["odoo", "pennylane", "qonto", "excel", "sage", "ebp", "cegid", "word", "outlook",
                 "crm", "erp", "google", "tableau croise", "tcd", "powerpoint", "teams"]
TICS = ["euh", "genre", "du coup", "en fait", "voila", "bah", "trop bien", "grave", "enfin bref"]
MARQUEURS_STAR = {
    "situation": ["quand", "lors de", "chez", "pendant", "en stage", "a l'epoque", "un jour"],
    "action": ["j'ai", "je me suis", "j'ai mis", "j'ai propose", "j'ai organise", "j'ai pris"],
    "resultat": ["resultat", "ce qui a permis", "au final", "grace a", "du coup on a", "j'ai obtenu",
                 "a permis", "on a gagne", "reduit", "ameliore", "satisf"],
}


def analyser_reponse(question, reponse):
    """Note une réponse sur 10 sans IA, avec trois conseils au maximum."""
    r = norm(reponse)
    n = len(r.split())
    note, conseils, forces = 5.0, [], []

    if n < 25:
        note -= 2
        conseils.append("Trop court. Développe avec un exemple réel, même bref.")
    elif n > 230:
        note -= 1
        conseils.append("Un peu long. À l'oral, vise une minute et demie : coupe les détails secondaires.")
    else:
        note += 0.5

    if re.search(r"\d", r):
        note += 1.5
        forces.append("des chiffres concrets")
    elif question[0] in ("experience", "ouverture", "technique"):
        conseils.append("Ajoute un chiffre : un volume, une durée, un nombre de dossiers.")

    outils = [o for o in OUTILS_CONNUS if o in r]
    if outils:
        note += 1
        forces.append("des outils nommés (" + ", ".join(sorted(set(outils))[:3]) + ")")
    elif question[0] == "technique":
        conseils.append("Cite le logiciel que tu utilisais : ça rend la réponse crédible.")

    star = {k: any(m in r for m in v) for k, v in MARQUEURS_STAR.items()}
    if question[0] == "experience":
        manque = [k for k, v in star.items() if not v]
        if not manque:
            note += 2
            forces.append("une structure situation, action, résultat")
        elif "resultat" in manque:
            conseils.append("Termine par le résultat : qu'est-ce qui a changé grâce à toi ?")
        else:
            conseils.append("Pose d'abord la situation, puis ce que toi tu as fait.")

    nb_je = len(re.findall(r"\b(je|j')", r))
    nb_on = len(re.findall(r"\bon\b", r))
    if nb_on > nb_je and nb_on >= 3:
        note -= 1
        conseils.append("Beaucoup de 'on'. Le recruteur veut savoir ce que TOI tu as fait.")

    tics = [t for t in TICS if re.search(r"\b" + t + r"\b", r)]
    if tics:
        note -= 0.5 * len(tics)
        conseils.append("Tics de langage repérés : " + ", ".join(tics) + ". À l'écrit c'est visible, à l'oral encore plus.")

    if any(x in r for x in ["je sais pas", "je ne sais pas", "aucune idee", "pas vraiment"]):
        note -= 1
        conseils.append("Évite 'je ne sais pas'. Dis plutôt comment tu chercherais la réponse.")
    if question[0] == "cloture" and "?" not in reponse:
        note -= 2
        conseils.append("Pose au moins une vraie question. Ne pas en avoir, c'est un signal négatif.")
    if question[0] == "motivation" and not any(m in r for m in ["votre", "vos", "chez vous", "entreprise",
                                                                  "formation", "groupe", "programme"]):
        conseils.append("Parle d'eux (entreprise ou formation), pas seulement de toi.")

    return max(0.0, min(10.0, round(note, 1))), forces, conseils[:3]


def preparer_questions(offre, nb, genre="stage"):
    """Sélectionne un parcours réaliste : ouverture, motivation, expériences, technique, clôture."""
    pool = [x for x in QUESTIONS if genre == "alternance" or "jours d'école" not in x[1]]
    q = {c: [x for x in pool if x[0] == c] for c in {x[0] for x in pool}}
    motiv = MOTIVATION[genre]
    parcours = [q["ouverture"][0]] + random.sample(motiv, 2 if genre == "ecole" else 1)
    if genre == "ecole":
        milieu = random.sample(q["experience"], 1) + random.sample(motiv, 1) + q["projet"]
        milieu += random.sample(q["soft"], 1)
    else:
        milieu = random.sample(q["experience"], 2) + random.sample(q["technique"], 1)
        milieu += random.sample(q["organisation"] + q["soft"] + q["projet"], 1)
    milieu = list(dict.fromkeys(m for m in milieu if m not in parcours))
    if offre and genre != "ecole":
        o = norm(offre)
        cible = None
        if any(m in o for m in ["relance", "recouvrement", "impaye"]):
            cible = "retard de paiement"
        elif any(m in o for m in ["banque", "rapprochement", "tresorerie"]):
            cible = "rapprochement bancaire"
        if cible:
            milieu[2] = next(x for x in QUESTIONS if cible in x[1])
    parcours += milieu[: max(1, nb - len(parcours) - 1)]
    parcours.append(q["cloture"][0])
    return parcours


def entretien_local(offre, nb, genre="stage"):
    resultats = []
    for i, question in enumerate(preparer_questions(offre, nb, genre), 1):
        print()
        print(gras(f"  Recruteur ({i}) : ") + question[1])
        rep = saisir_long("Ta réponse")
        if not rep:
            alerte("Question passée.")
            continue
        note, forces, conseils = analyser_reponse(question, rep)
        print(f"  {barre(note, 10, 20)} {gras(str(note))}/10")
        if forces:
            ok("Bien : " + ", ".join(forces) + ".")
        for c in conseils:
            info(c)
        print(dim("  Piste : " + question[2]))
        resultats.append({"question": question[1], "reponse": rep, "note": note})
    return resultats


def entretien_ia(ia, offre, nb, genre="stage", entreprise=""):
    chez = f" chez {entreprise}" if entreprise else ""
    systeme = (
        f"Tu joues le rôle d'{ROLES[genre]}{chez}. Si tu connais cette organisation, appuie-toi sur "
        "ce que tu sais d'elle pour poser des questions réalistes et vérifier que le candidat s'est "
        "renseigné. Tu mènes un vrai entretien : une seule question à la fois, "
        "tu rebondis sur ce que le candidat vient de dire, tu creuses quand c'est flou. "
        f"L'entretien compte environ {nb} questions. Après chaque réponse du candidat, écris d'abord "
        "une ligne qui commence par 'RETOUR :' avec une note sur 10 et un conseil précis, puis une "
        "ligne vide, puis ta question suivante en vouvoyant le candidat. Quand l'entretien est fini, "
        "écris 'FIN' seul sur une ligne, puis un bilan : trois points forts, trois points à "
        "travailler, et la probabilité d'être retenu en une phrase honnête.\n"
        + contexte_profil() + "\n" + STYLE
        + ("\nOffre ou formation visée :\n" + offre if offre else "")
    )
    messages = [{"role": "user", "content": "Bonjour, je suis prêt pour l'entretien."}]
    resultats = []
    for tour in range(nb + 2):
        print()
        print(gras("  Recruteur :"))
        texte = ia.demander(systeme, messages, effort="low")
        if texte is None:
            return None
        messages.append({"role": "assistant", "content": texte})
        m = re.search(r"RETOUR\s*:\s*.*?(\d+(?:[.,]\d)?)\s*/\s*10", texte)
        if m and resultats:
            resultats[-1]["note"] = float(m.group(1).replace(",", "."))
        if re.search(r"^\s*FIN\s*$", texte, re.M):
            break
        rep = saisir_long("Ta réponse")
        if not rep:
            rep = "(Je préfère passer cette question.)"
        resultats.append({"question": texte.split("\n")[-1][:200], "reponse": rep, "note": None})
        messages.append({"role": "user", "content": rep})
    return resultats


def cmd_entretien(args, ia):
    genre = getattr(args, "type", None) or "stage"
    entreprise = getattr(args, "entreprise", None) or ""
    titre("Simulateur d'entretien", f"{genre}{' · ' + entreprise if entreprise else ''} · "
          + ("mode IA" if ia.active and not args.local else "mode local"))
    offre = ""
    if args.offre:
        try:
            offre = Path(args.offre).read_text(encoding="utf-8")
            ok(f"Offre chargée ({len(offre.split())} mots).")
        except OSError as e:
            erreur(f"Impossible de lire l'offre : {e}")
    para("Réponds comme à l'oral. Écris naturellement, ligne vide pour passer à la suite. "
         "Ctrl+C pour quitter à tout moment.")
    resultats = None
    if ia.active and not args.local:
        resultats = entretien_ia(ia, offre, args.questions, genre, entreprise)
    if resultats is None:
        if entreprise:
            info(f"Avant de commencer : trois choses que tu sais sur {entreprise}, et pourquoi elles te parlent.")
        resultats = entretien_local(offre, args.questions, genre)
    notes = [r["note"] for r in resultats if r.get("note") is not None]
    if not notes:
        return
    moyenne = round(sum(notes) / len(notes), 1)
    titre("Bilan de l'entretien")
    print(f"  Moyenne : {barre(moyenne, 10)} {gras(str(moyenne))}/10 sur {len(notes)} réponses")
    historique = charger("entretiens", [])
    if historique:
        precedente = historique[-1]["moyenne"]
        delta = round(moyenne - precedente, 1)
        signe = vert(f"+{delta}") if delta > 0 else rouge(str(delta)) if delta < 0 else "stable"
        print(f"  Par rapport à la dernière fois ({precedente}/10) : {signe}")
    faible = min(resultats, key=lambda r: r["note"] if r.get("note") is not None else 99)
    if faible.get("note") is not None and faible["note"] < 6:
        info("À retravailler en priorité : " + faible["question"][:120])
    historique.append({"date": AUJOURDHUI.isoformat(), "moyenne": moyenne, "offre": bool(offre),
                       "type": genre, "entreprise": entreprise,
                       "details": resultats})
    sauver("entretiens", historique[-30:])
    ok("Entretien enregistré dans ton historique.")


# ═══════════════════════════════════════════════════════════════════════════
#  Module 2 : révision BTS GPME (répétition espacée)
# ═══════════════════════════════════════════════════════════════════════════

BLOCS = {
    1: "Relation clients et fournisseurs",
    2: "Gestion des risques et finance",
    3: "Ressources humaines",
    4: "Organisation et numérique",
}

# (bloc, question, réponse attendue, mots-clés pour la vérification locale)
CARTES = [
    (1, "Cite six mentions obligatoires d'une facture entre professionnels.",
     "Numéro unique et chronologique, date d'émission, identité et SIREN du vendeur et du client, "
     "désignation et quantité, prix unitaire HT, taux et montant de TVA, total HT et TTC, date "
     "d'échéance, taux des pénalités de retard, indemnité forfaitaire de 40 €.",
     ["numero", "date", "siren", "tva", "ht", "ttc", "echeance", "penalite"]),
    (1, "Quel est le délai de paiement maximal entre entreprises en France ?",
     "60 jours à compter de la date d'émission de la facture, ou 45 jours fin de mois si c'est "
     "prévu au contrat.", ["60", "45", "fin de mois"]),
    (1, "Combien vaut l'indemnité forfaitaire pour frais de recouvrement ?",
     "40 € par facture payée en retard, due de plein droit par le client professionnel.", ["40"]),
    (1, "Qu'est-ce qu'un avoir ?",
     "Un document qui annule ou réduit une facture déjà émise : erreur, retour, remise accordée après coup.",
     ["annule", "reduit", "facture"]),
    (1, "Différence entre remise, rabais et ristourne ?",
     "Remise : réduction liée au client ou à la quantité. Rabais : compense un défaut de qualité "
     "ou de conformité. Ristourne : calculée sur le chiffre d'affaires d'une période.",
     ["remise", "rabais", "defaut", "ristourne", "periode"]),
    (1, "Qu'est-ce que l'escompte ?",
     "Une réduction financière accordée quand le client paie avant l'échéance.",
     ["paiement", "anticipe", "avant"]),
    (1, "Qu'est-ce que le lettrage d'un compte client ?",
     "Associer dans le compte 411 chaque facture au règlement qui la solde, pour voir ce qui reste dû.",
     ["facture", "reglement", "411"]),
    (1, "Dans quel ordre circulent devis, bon de commande, bon de livraison et facture ?",
     "Devis, puis bon de commande, puis bon de livraison, puis facture.",
     ["devis", "commande", "livraison", "facture"]),
    (1, "Qu'est-ce que l'administration des ventes (ADV) ?",
     "Le suivi administratif d'une vente, de la commande à l'encaissement : saisie, livraison, "
     "facturation, relances.", ["commande", "facturation", "encaissement"]),
    (2, "À quoi sert un rapprochement bancaire ?",
     "À comparer le relevé de la banque avec le compte 512 de l'entreprise et à expliquer chaque "
     "écart : chèque non encaissé, frais bancaires, virement non saisi.",
     ["releve", "512", "ecart"]),
    (2, "Formule du besoin en fonds de roulement d'exploitation ?",
     "Stocks plus créances clients moins dettes fournisseurs.",
     ["stock", "creance", "dette", "fournisseur"]),
    (2, "Quelle relation lie fonds de roulement, BFR et trésorerie ?",
     "Trésorerie nette = fonds de roulement moins besoin en fonds de roulement.",
     ["fonds de roulement", "bfr", "tresorerie", "moins"]),
    (2, "Comment calcule-t-on le seuil de rentabilité ?",
     "Charges fixes divisées par le taux de marge sur coût variable.",
     ["charges fixes", "taux", "marge", "variable"]),
    (2, "Qu'est-ce que la marge sur coût variable ?",
     "Le chiffre d'affaires moins les charges variables.", ["chiffre", "moins", "variable"]),
    (2, "Comment calcule-t-on la TVA à décaisser ?",
     "TVA collectée sur les ventes moins TVA déductible sur les achats.",
     ["collectee", "deductible", "moins"]),
    (2, "Que représentent les comptes 401, 411, 512, 607 et 707 ?",
     "401 fournisseurs, 411 clients, 512 banque, 607 achats de marchandises, 707 ventes de marchandises.",
     ["fournisseur", "client", "banque", "achat", "vente"]),
    (2, "Combien de temps conserver les pièces comptables ?",
     "10 ans, selon le Code de commerce.", ["10"]),
    (2, "Qu'est-ce qu'un plan de trésorerie ?",
     "Un tableau qui prévoit, mois par mois, les encaissements et les décaissements pour anticiper "
     "les besoins de financement.", ["encaissement", "decaissement", "mois", "prevision"]),
    (2, "Qu'est-ce que l'affacturage ?",
     "Céder ses créances clients à une société d'affacturage qui avance l'argent contre une commission.",
     ["creance", "ceder", "commission"]),
    (2, "Cite trois risques qu'une PME doit surveiller.",
     "Risque client (impayés), risque de trésorerie, risque informatique et données, risque "
     "fournisseur, risque juridique.", ["impaye", "tresorerie", "informatique", "fournisseur"]),
    (3, "Qu'est-ce que la DPAE et quand la faire ?",
     "La déclaration préalable à l'embauche, auprès de l'URSSAF, au plus tôt 8 jours avant "
     "l'embauche et au plus tard avant la prise de poste.", ["urssaf", "avant", "embauche"]),
    (3, "Qu'est-ce que le registre unique du personnel ?",
     "Un registre obligatoire dès le premier salarié qui liste chaque salarié : identité, emploi, "
     "type de contrat, dates d'entrée et de sortie.", ["obligatoire", "salarie", "entree", "sortie"]),
    (3, "Durée maximale de la période d'essai d'un employé en CDI ?",
     "2 mois, renouvelable une fois si un accord de branche le prévoit. 3 mois pour les agents de "
     "maîtrise et techniciens, 4 mois pour les cadres.", ["2 mois", "renouvel"]),
    (3, "Combien de jours de congés payés acquiert un salarié par mois ?",
     "2,5 jours ouvrables par mois de travail effectif, soit 30 jours ouvrables (5 semaines) par an.",
     ["2,5", "30", "5 semaines"]),
    (3, "À quoi sert l'entretien professionnel et à quelle fréquence ?",
     "Tous les 2 ans, pour parler des perspectives d'évolution et de formation du salarié. Ce n'est "
     "pas une évaluation.", ["2 ans", "evolution", "formation"]),
    (3, "Qu'est-ce que la DSN ?",
     "La déclaration sociale nominative : transmise chaque mois à partir de la paie, elle remplace "
     "la plupart des déclarations sociales.", ["mensuel", "paie", "declaration"]),
    (3, "Cite quatre éléments variables de paie.",
     "Heures supplémentaires, absences, primes, congés pris, indemnités, avantages en nature.",
     ["heures", "absence", "prime", "conge"]),
    (3, "Différence entre contrat d'apprentissage et contrat de professionnalisation ?",
     "L'apprentissage prépare un diplôme ou titre et relève de la formation initiale. La "
     "professionnalisation vise une qualification reconnue par la branche et relève de la "
     "formation continue.", ["diplome", "initiale", "qualification", "continue"]),
    (3, "Qu'est-ce que le document unique (DUERP) ?",
     "Le document unique d'évaluation des risques professionnels, obligatoire dès le premier "
     "salarié et mis à jour régulièrement.", ["risques", "obligatoire", "salarie"]),
    (4, "Qu'est-ce que le RGPD ?",
     "Le règlement européen sur la protection des données personnelles, appliqué depuis le 25 mai "
     "2018 : finalité, minimisation, sécurité, droits des personnes.",
     ["donnees", "personnelles", "2018"]),
    (4, "Quelles sont les échéances de la facture électronique en France ?",
     "Réception obligatoire pour toutes les entreprises depuis le 1er septembre 2026, émission "
     "obligatoire pour les grandes entreprises et ETI à la même date, puis pour les PME et "
     "micro-entreprises au 1er septembre 2027.", ["2026", "2027", "reception", "emission"]),
    (4, "Qu'est-ce qu'un ERP ?",
     "Un progiciel de gestion intégré : une base de données unique pour la vente, les achats, "
     "la compta, les stocks. Exemple : Odoo.", ["progiciel", "integre", "base"]),
    (4, "Comment calcule-t-on le délai moyen de paiement clients ?",
     "Créances clients divisées par le chiffre d'affaires TTC, multiplié par 365 jours.",
     ["creances", "chiffre", "ttc", "365"]),
    (4, "Qu'est-ce que la règle de sauvegarde 3-2-1 ?",
     "3 copies des données, sur 2 supports différents, dont 1 hors site.",
     ["3", "2", "1", "hors site"]),
    (4, "À quoi sert un diagramme de Gantt ?",
     "À planifier un projet : les tâches sur un calendrier, leur durée et leur enchaînement.",
     ["taches", "duree", "planning", "calendrier"]),
    (4, "Qu'est-ce qu'un tableau de bord ?",
     "Un ensemble réduit d'indicateurs clés, mis à jour régulièrement, pour piloter l'activité et "
     "réagir vite.", ["indicateurs", "piloter"]),
    (4, "Qu'est-ce qu'un logigramme ?",
     "La représentation graphique d'une procédure : étapes, décisions, acteurs, dans l'ordre.",
     ["procedure", "etapes", "graphique"]),
    (4, "Qu'est-ce que la veille informationnelle ?",
     "Surveiller de façon organisée les informations utiles à l'entreprise : concurrents, "
     "réglementation, technologies.", ["surveiller", "concurrent", "reglementation"]),
]

INTERVALLES = {1: 0, 2: 1, 3: 3, 4: 7, 5: 16}  # jours avant de revoir une carte de la boîte N


def etat_cartes():
    etat = charger("revision", {"cartes": {}, "sessions": []})
    for i, c in enumerate(CARTES):
        etat["cartes"].setdefault(str(i), {"boite": 1, "prochaine": AUJOURDHUI.isoformat(), "vues": 0, "ok": 0})
    for i, c in enumerate(etat.get("perso", [])):
        etat["cartes"].setdefault(f"p{i}", {"boite": 1, "prochaine": AUJOURDHUI.isoformat(), "vues": 0, "ok": 0})
    return etat


def toutes_cartes(etat):
    base = {str(i): c for i, c in enumerate(CARTES)}
    for i, c in enumerate(etat.get("perso", [])):
        base[f"p{i}"] = tuple(c)
    return base


def a_reviser(etat, bloc=None):
    cartes = toutes_cartes(etat)
    dues = [k for k, s in etat["cartes"].items()
            if k in cartes and date_fr(s["prochaine"]) <= AUJOURDHUI and (bloc is None or cartes[k][0] == bloc)]
    return sorted(dues, key=lambda k: (etat["cartes"][k]["boite"], random.random()))


def corriger_local(carte, rep):
    r = norm(rep)
    cles = carte[3]
    trouves = [k for k in cles if norm(k) in r]
    return len(trouves) / len(cles), [k for k in cles if norm(k) not in r]


def corriger_ia(ia, carte, rep):
    systeme = ("Tu corriges un étudiant de BTS Gestion de la PME. Compare sa réponse à la réponse "
               "de référence. Première ligne : 'NOTE: x/3' (3 = juste et complet, 0 = faux). Ensuite "
               "deux phrases maximum : ce qui manque ou ce qui est faux, et une astuce pour retenir. "
               + STYLE)
    msg = f"Question : {carte[1]}\nRéférence : {carte[2]}\nRéponse de l'étudiant : {rep}"
    texte = ia.demander(systeme, [{"role": "user", "content": msg}], effort="low", max_tokens=600)
    if texte is None:
        return None
    m = re.search(r"NOTE\s*:\s*(\d)", texte)
    return int(m.group(1)) / 3 if m else None


def generer_cartes_ia(ia, theme, n=5):
    systeme = ("Tu crées des fiches de révision pour le BTS Gestion de la PME, exactes et conformes "
               "au droit français en vigueur. Réponds uniquement avec un tableau JSON, sans texte "
               "autour : [{\"bloc\": 1-4, \"question\": \"...\", \"reponse\": \"...\", "
               "\"mots_cles\": [\"3 à 5 mots en minuscules sans accents\"]}]. Blocs : 1 relation "
               "clients et fournisseurs, 2 risques et finance, 3 ressources humaines, 4 organisation "
               "et numérique.")
    texte = ia.demander(systeme, [{"role": "user", "content": f"{n} fiches sur : {theme}"}],
                        effort="medium", afficher=False, max_tokens=3000)
    if not texte:
        return []
    m = re.search(r"\[.*\]", texte, re.S)
    try:
        brut = json.loads(m.group(0)) if m else []
    except ValueError:
        return []
    cartes = []
    for c in brut:
        if isinstance(c, dict) and c.get("question") and c.get("reponse"):
            bloc = c.get("bloc") if c.get("bloc") in BLOCS else 4
            cles = [norm(x) for x in c.get("mots_cles", []) if isinstance(x, str)][:5] or mots(c["reponse"])[:4]
            cartes.append([bloc, c["question"], c["reponse"], cles])
    return cartes


def cmd_revise(args, ia):
    etat = etat_cartes()
    if args.generer:
        titre("Nouvelles fiches", args.generer)
        if not ia.active:
            erreur("La génération de fiches demande le mode IA (" + ia.raison + ").")
            return
        info("Rédaction en cours…")
        nouvelles = generer_cartes_ia(ia, args.generer, args.nombre)
        if not nouvelles:
            erreur("Aucune fiche exploitable reçue.")
            return
        etat.setdefault("perso", []).extend(nouvelles)
        sauver("revision", etat)
        for c in nouvelles:
            ok(f"[Bloc {c[0]}] {c[1]}")
        info("Elles arrivent dans ta prochaine session.")
        return
    if args.stats:
        return stats_revision(etat)

    bloc = args.bloc
    dues = a_reviser(etat, bloc)
    cartes = toutes_cartes(etat)
    titre("Révision BTS GPME", f"{len(dues)} fiche(s) à revoir aujourd'hui")
    if not dues:
        ok("Rien à revoir aujourd'hui. Reviens demain, ou ajoute --bloc pour cibler.")
        return stats_revision(etat)
    session = dues[: args.nombre]
    bonnes = 0
    for n, k in enumerate(session, 1):
        carte, s = cartes[k], etat["cartes"][k]
        print()
        print(dim(f"  {n}/{len(session)} · Bloc {carte[0]} · {BLOCS[carte[0]]} · boîte {s['boite']}"))
        print(gras("  " + carte[1]))
        rep = demander("Ta réponse (Entrée pour voir directement) :")
        score = None
        if rep:
            if ia.active and not args.local:
                score = corriger_ia(ia, carte, rep)
            if score is None:
                score, manquants = corriger_local(carte, rep)
                if manquants and score < 1:
                    info("Il manquait : " + ", ".join(manquants))
        print(vert("  Réponse : ") + carte[2])
        if score is None or not rep:
            juste = demander("Tu l'avais ? (o/n)", "n").lower().startswith("o")
        else:
            juste = score >= 0.6
            print(f"  {barre(score, 1, 12)} " + (vert("validée") if juste else rouge("à revoir")))
            if not juste and demander("Je te la compte juste quand même ? (o/n)", "n").lower().startswith("o"):
                juste = True
        s["vues"] += 1
        if juste:
            bonnes += 1
            s["ok"] += 1
            s["boite"] = min(5, s["boite"] + 1)
        else:
            s["boite"] = 1
        attente = INTERVALLES[s["boite"]] or 1
        s["prochaine"] = (AUJOURDHUI + dt.timedelta(days=attente)).isoformat()
        sauver("revision", etat)  # rien n'est perdu si tu quittes en cours de route
    etat["sessions"].append({"date": AUJOURDHUI.isoformat(), "vues": len(session), "bonnes": bonnes})
    sauver("revision", etat)
    titre("Fin de session")
    print(f"  {barre(bonnes, len(session))} {bonnes}/{len(session)}")
    stats_revision(etat)


def stats_revision(etat):
    cartes = toutes_cartes(etat)
    print()
    lignes = []
    for b, nom in BLOCS.items():
        ks = [k for k, c in cartes.items() if c[0] == b]
        maitrise = sum(1 for k in ks if etat["cartes"][k]["boite"] >= 4)
        lignes.append([f"Bloc {b}", nom, f"{barre(maitrise, len(ks), 16)} {maitrise}/{len(ks)}"])
    tableau(["", "Domaine", "Maîtrisées (boîte 4+)"], lignes)
    jours = {s["date"] for s in etat["sessions"]}
    serie, d = 0, AUJOURDHUI
    while d.isoformat() in jours:
        serie += 1
        d -= dt.timedelta(days=1)
    if serie:
        print()
        ok(f"Série en cours : {serie} jour(s) d'affilée.")


# ═══════════════════════════════════════════════════════════════════════════
#  Module 3 : rapprochement bancaire
# ═══════════════════════════════════════════════════════════════════════════

ALIAS = {
    "date": ["date de valeur", "date de l'operation", "date operation", "settlement date", "date"],
    "libelle": ["contrepartie", "counterparty", "libelle", "label", "description", "intitule", "beneficiaire"],
    "montant": ["montant", "amount", "montant ttc", "montant (eur)", "valeur"],
    "debit": ["debit", "sortie"],
    "credit": ["credit", "entree"],
    "reference": ["reference", "ref", "note", "commentaire", "memo"],
    "numero": ["numero", "n°", "facture", "invoice", "piece", "num"],
    "tiers": ["client", "fournisseur", "tiers", "societe", "nom", "raison sociale"],
    "echeance": ["echeance", "date d'echeance", "due date", "date limite"],
    "type": ["type", "sens", "nature"],
    "statut": ["statut", "status", "etat"],
    "email": ["email", "e-mail", "mail", "courriel"],
}


def lire_csv(chemin):
    brut = Path(chemin).read_bytes()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            texte = brut.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    try:
        dialecte = csv.Sniffer().sniff(texte[:4096], delimiters=";,\t|")
    except csv.Error:
        dialecte = csv.excel
        dialecte.delimiter = ";" if texte.count(";") > texte.count(",") else ","
    lignes = list(csv.reader(texte.splitlines(), dialecte))
    lignes = [l for l in lignes if any(x.strip() for x in l)]
    if len(lignes) < 2:
        raise ValueError(f"{chemin} ne contient pas de données")
    return [norm(e).strip() for e in lignes[0]], lignes[1:]


def colonnes(entetes, voulues):
    """Associe chaque champ voulu à l'indice de colonne le plus probable."""
    pris, res = set(), {}
    for champ in voulues:
        meilleur = None
        for alias in ALIAS[champ]:
            for i, e in enumerate(entetes):
                if i in pris:
                    continue
                if e == alias or (len(alias) > 3 and alias in e):
                    meilleur = i
                    break
            if meilleur is not None:
                break
        if meilleur is not None:
            res[champ] = meilleur
            pris.add(meilleur)
    return res


def lire_releve(chemin):
    entetes, lignes = lire_csv(chemin)
    col = colonnes(entetes, ["date", "montant", "debit", "credit", "libelle", "reference"])
    if "date" not in col or not ({"montant"} <= col.keys() or {"debit", "credit"} <= col.keys()):
        raise ValueError("relevé : il me faut au moins une colonne date et un montant (ou débit/crédit). "
                         f"Colonnes vues : {', '.join(entetes)}")
    ops = []
    for n, l in enumerate(lignes, 2):
        get = lambda c: l[col[c]] if c in col and col[c] < len(l) else ""
        if "montant" in col:
            m = montant(get("montant"))
        else:
            m = (montant(get("credit")) or 0) - abs(montant(get("debit")) or 0)
        d = date_fr(get("date"))
        if m is None or d is None:
            continue
        ops.append({"ligne": n, "date": d, "montant": round(m, 2),
                    "libelle": (get("libelle") + " " + get("reference")).strip()})
    return ops


def lire_factures(chemin):
    entetes, lignes = lire_csv(chemin)
    col = colonnes(entetes, ["numero", "tiers", "date", "echeance", "montant", "type", "statut", "email"])
    if "montant" not in col or "tiers" not in col:
        raise ValueError("factures : il me faut au moins une colonne client (ou fournisseur) et un montant. "
                         f"Colonnes vues : {', '.join(entetes)}")
    sens_defaut = "fournisseur" if "fournisseur" in entetes[col["tiers"]] else "client"
    facs = []
    for n, l in enumerate(lignes, 2):
        get = lambda c: l[col[c]].strip() if c in col and col[c] < len(l) else ""
        m = montant(get("montant"))
        if m is None:
            continue
        t = norm(get("type"))
        sens = "fournisseur" if "fourn" in t or "achat" in t else "client" if t else sens_defaut
        d = date_fr(get("date"))
        e = date_fr(get("echeance")) or (d + dt.timedelta(days=30) if d else None)
        facs.append({"ligne": n, "numero": get("numero") or f"L{n}", "tiers": get("tiers"), "date": d,
                     "echeance": e, "montant": round(abs(m), 2), "sens": sens,
                     "statut": norm(get("statut")), "email": get("email")})
    return facs


def score_paire(fac, op):
    attendu = fac["montant"] if fac["sens"] == "client" else -fac["montant"]
    if (attendu > 0) != (op["montant"] > 0):
        return 0, ""
    lib = norm(op["libelle"])
    num = norm(fac["numero"])
    a_numero = len(num) >= 3 and num.replace(" ", "") in lib.replace(" ", "")
    sim = similarite(fac["tiers"], op["libelle"])
    s, motif = 0, []
    if abs(op["montant"] - attendu) < 0.01:
        s += 55
        motif.append("montant exact")
    elif a_numero and abs(op["montant"]) < abs(attendu):
        s += 25
        motif.append("paiement partiel")
    else:
        return 0, ""
    if a_numero:
        s += 35
        motif.append("n° de facture")
    s += int(sim * 30)
    if sim >= 0.5:
        motif.append("nom proche")
    if fac["date"]:
        ecart = (op["date"] - fac["date"]).days
        if 0 <= ecart <= 120:
            s += 10
        elif ecart < -5:
            s -= 15
    return s, ", ".join(motif)


def rapprocher(ops, facs):
    paires = []
    for i, f in enumerate(facs):
        for j, o in enumerate(ops):
            s, motif = score_paire(f, o)
            if s >= 55:
                paires.append((s, i, j, motif))
    paires.sort(reverse=True)
    fac_prises, op_prises, liens = set(), set(), []
    for s, i, j, motif in paires:
        if i in fac_prises or j in op_prises:
            continue
        fac_prises.add(i)
        op_prises.add(j)
        liens.append({"facture": facs[i], "op": ops[j], "score": s, "motif": motif,
                      "sur": s >= 80 and "partiel" not in motif})
    return (liens, [f for i, f in enumerate(facs) if i not in fac_prises],
            [o for j, o in enumerate(ops) if j not in op_prises])


def cmd_rappro(args, ia):
    titre("Rapprochement bancaire")
    try:
        ops, facs = lire_releve(args.releve), lire_factures(args.factures)
    except (OSError, ValueError) as e:
        erreur(str(e))
        return 1
    info(f"{len(ops)} opérations bancaires, {len(facs)} factures lues.")
    liens, facs_libres, ops_libres = rapprocher(ops, facs)
    surs = [l for l in liens if l["sur"]]
    doutes = [l for l in liens if not l["sur"]]

    titre("Rapprochées", f"{len(surs)}")
    tableau(["Facture", "Tiers", "Montant", "Payée le", "Indices"],
            [[l["facture"]["numero"], l["facture"]["tiers"], euros(l["op"]["montant"]),
              jour(l["op"]["date"]), l["motif"]] for l in surs], ["<", "<", ">", "<", "<"])
    if doutes:
        titre("À vérifier", f"{len(doutes)} correspondance(s) probable(s)")
        tableau(["Facture", "Tiers", "Attendu", "Opération", "Libellé banque", "Indices"],
                [[l["facture"]["numero"], l["facture"]["tiers"], euros(l["facture"]["montant"]),
                  euros(l["op"]["montant"]), l["op"]["libelle"], l["motif"]] for l in doutes],
                ["<", "<", ">", ">", "<", "<"])
    titre("Factures sans paiement", f"{len(facs_libres)}")
    lignes = []
    for f in sorted(facs_libres, key=lambda f: f["echeance"] or AUJOURDHUI):
        retard = (AUJOURDHUI - f["echeance"]).days if f["echeance"] else 0
        etat = rouge(f"{retard} j de retard") if retard > 0 else dim(f"échéance dans {-retard} j")
        lignes.append([f["numero"], f["tiers"], f["sens"], euros(f["montant"]), jour(f["echeance"]), etat])
    tableau(["Facture", "Tiers", "Sens", "Montant", "Échéance", "État"], lignes, ["<", "<", "<", ">", "<", "<"])
    titre("Opérations sans justificatif", f"{len(ops_libres)}")
    tableau(["Date", "Libellé", "Montant"],
            [[jour(o["date"]), o["libelle"], euros(o["montant"])] for o in ops_libres], ["<", "<", ">"])

    encaisse = sum(l["op"]["montant"] for l in liens if l["op"]["montant"] > 0)
    du_clients = sum(f["montant"] for f in facs_libres if f["sens"] == "client")
    en_retard = sum(f["montant"] for f in facs_libres if f["sens"] == "client" and f["echeance"]
                    and f["echeance"] < AUJOURDHUI)
    taux = len(liens) / len(facs) if facs else 0
    titre("Synthèse")
    print(f"  Taux de rapprochement  {barre(len(liens), len(facs))} {round(taux * 100)} %")
    print(f"  Encaissé rapproché     {gras(euros(encaisse))}")
    print(f"  Reste dû par clients   {gras(euros(du_clients))}  dont en retard {rouge(euros(en_retard))}")
    if ops_libres:
        alerte(f"{len(ops_libres)} mouvement(s) sans pièce : frais bancaires, abonnement, oubli de saisie ? "
               "Demande le justificatif avant la clôture.")

    if args.export:
        with open(args.export, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, delimiter=";")
            w.writerow(["statut", "facture", "tiers", "montant_facture", "date_paiement", "montant_banque",
                        "libelle_banque", "indices"])
            for l in liens:
                w.writerow(["rapprochee" if l["sur"] else "a_verifier", l["facture"]["numero"],
                            l["facture"]["tiers"], l["facture"]["montant"], l["op"]["date"],
                            l["op"]["montant"], l["op"]["libelle"], l["motif"]])
            for f in facs_libres:
                w.writerow(["non_payee", f["numero"], f["tiers"], f["montant"], "", "", "", ""])
            for o in ops_libres:
                w.writerow(["sans_justificatif", "", "", "", o["date"], o["montant"], o["libelle"], ""])
        ok(f"Rapport exporté : {args.export} (s'ouvre dans Excel).")

    if args.analyse and ia.active:
        titre("Lecture de l'IA")
        resume = {
            "a_verifier": [f"{l['facture']['numero']} {l['facture']['tiers']} attendu {l['facture']['montant']} "
                           f"reçu {l['op']['montant']} ({l['op']['libelle']})" for l in doutes],
            "non_payees": [f"{f['numero']} {f['tiers']} {f['montant']} échéance {f['echeance']}" for f in facs_libres],
            "sans_justificatif": [f"{o['date']} {o['libelle']} {o['montant']}" for o in ops_libres],
        }
        ia.demander("Tu es un comptable de PME qui forme un alternant. À partir de ce résultat de "
                    "rapprochement, explique en 6 phrases maximum ce qu'il faut faire en premier, "
                    "les hypothèses probables pour chaque écart et les écritures éventuelles. " + STYLE,
                    [{"role": "user", "content": json.dumps(resume, ensure_ascii=False, default=str)}],
                    effort="medium")
    elif args.analyse:
        alerte("Analyse IA indisponible : " + ia.raison)
    return 0


# ═══════════════════════════════════════════════════════════════════════════
#  Module 4 : relances clients
# ═══════════════════════════════════════════════════════════════════════════

NIVEAUX = [
    (1, "rappel", "Rappel amical"),
    (15, "relance", "Relance ferme"),
    (45, "dernier", "Dernier rappel avant mise en demeure"),
]


def niveau(retard):
    choisi = None
    for seuil, code, libelle in NIVEAUX:
        if retard >= seuil:
            choisi = (code, libelle)
    return choisi


def modele_relance(f, retard, code, p):
    sig = p.get("signature") or f"{p['nom']}\n{p.get('entreprise') or 'Service administratif'}"
    tete = f"Objet : facture {f['numero']} du {jour(f['date'])}, {euros(f['montant'])}"
    if code == "rappel":
        corps = (f"Bonjour,\n\nSauf erreur de notre part, la facture {f['numero']} d'un montant de "
                 f"{euros(f['montant'])}, arrivée à échéance le {jour(f['echeance'])}, n'apparaît pas "
                 "encore comme réglée.\n\nIl s'agit peut-être d'un simple oubli. Pourriez-vous vérifier "
                 "de votre côté et nous indiquer la date de règlement prévue ? Si le paiement est déjà "
                 "parti, merci de ne pas tenir compte de ce message.\n\nJe reste disponible si besoin.")
    elif code == "relance":
        corps = (f"Bonjour,\n\nMalgré notre premier rappel, la facture {f['numero']} de "
                 f"{euros(f['montant'])} reste impayée, avec désormais {retard} jours de retard sur "
                 f"l'échéance du {jour(f['echeance'])}.\n\nMerci de procéder au règlement sous 8 jours. "
                 "Si un point bloque (litige, erreur sur la facture, bon de commande manquant), "
                 "dites-le moi pour qu'on le règle rapidement.\n\nJe vous joins une copie de la facture.")
    else:
        corps = (f"Bonjour,\n\nLa facture {f['numero']} de {euros(f['montant'])}, échue le "
                 f"{jour(f['echeance'])}, reste impayée malgré nos relances ({retard} jours de retard)."
                 "\n\nSans règlement sous 8 jours, nous serons contraints d'engager une procédure de "
                 "recouvrement. Pour rappel, tout retard de paiement entraîne de plein droit des "
                 "pénalités de retard et une indemnité forfaitaire de 40 € pour frais de recouvrement, "
                 "conformément à l'article L441-10 du Code de commerce.\n\nNous préférons bien sûr "
                 "trouver une solution amiable : un échéancier est envisageable si vous nous contactez.")
    return f"{tete}\nÀ : {f['email'] or f['tiers']}\n\n{corps}\n\nCordialement,\n{sig}\n"


def cmd_relance(args, ia):
    titre("Relances clients")
    try:
        facs = [f for f in lire_factures(args.factures) if f["sens"] == "client"]
        if args.releve:
            _, facs, _ = rapprocher(lire_releve(args.releve), facs)
            info("Les factures déjà payées d'après le relevé sont écartées.")
    except (OSError, ValueError) as e:
        erreur(str(e))
        return 1
    payees = ("pay", "regle", "solde", "encaiss")
    cibles = []
    for f in facs:
        if any(p in f["statut"] for p in payees) or not f["echeance"]:
            continue
        retard = (AUJOURDHUI - f["echeance"]).days
        nv = niveau(retard)
        if nv:
            cibles.append((retard, f, nv))
    cibles.sort(key=lambda x: -x[0])
    if not cibles:
        ok("Aucune facture client en retard. Rien à relancer.")
        return 0
    tableau(["Facture", "Client", "Montant", "Retard", "Niveau"],
            [[f["numero"], f["tiers"], euros(f["montant"]), f"{r} j", nv[1]] for r, f, nv in cibles],
            ["<", "<", ">", ">", "<"])
    total = sum(f["montant"] for _, f, _ in cibles)
    print(f"\n  Total en retard : {rouge(gras(euros(total)))}")

    dossier = Path(args.sortie)
    dossier.mkdir(parents=True, exist_ok=True)
    p = profil()
    personnaliser = ia.active and not args.local
    for retard, f, (code, libelle) in cibles:
        texte = modele_relance(f, retard, code, p)
        if personnaliser:
            print()
            info(f"{f['numero']} · {f['tiers']} · réécriture par l'IA")
            rendu = ia.demander(
                "Tu rédiges des mails de relance de factures pour une PME française. Garde tous les "
                "faits (numéro, montants, dates, mentions légales) exactement. Rends le texte plus "
                "humain et adapté au niveau de fermeté demandé, sans menacer au-delà de ce qui est "
                "écrit. Réponds avec le mail seul, objet compris. Pas de markdown.",
                [{"role": "user", "content": f"Niveau : {libelle}\n\n{texte}"}], effort="low", afficher=False)
            texte = rendu or texte
        nom = re.sub(r"[^a-z0-9]+", "-", norm(f"{code}-{f['numero']}-{f['tiers']}")).strip("-")
        (dossier / f"{nom}.txt").write_text(texte, encoding="utf-8")
    ok(f"{len(cibles)} brouillon(s) dans {dossier}/. Relis-les avant envoi.")
    if args.voir:
        print()
        para(modele_relance(cibles[0][1], cibles[0][0], cibles[0][2][0], p), 4)
    return 0


# ═══════════════════════════════════════════════════════════════════════════
#  Module 5 : journal d'alternance et fiches de situation professionnelle
# ═══════════════════════════════════════════════════════════════════════════

MOTS_BLOCS = {
    1: ["facture", "devis", "client", "fournisseur", "relance", "commande", "litige", "prospect", "crm",
        "avoir", "vente", "achat", "livraison", "reclamation", "fidelis", "accueil"],
    2: ["banque", "rapprochement", "tresorerie", "qonto", "compta", "tva", "justificatif", "budget",
        "risque", "impaye", "encaissement", "note de frais", "cloture", "bilan", "saisie", "pennylane"],
    3: ["salarie", "paie", "rh", "recrutement", "absence", "conge", "contrat", "dpae", "entretien",
        "formation", "planning equipe", "onboarding", "mutuelle", "arret", "personnel", "registre"],
    4: ["agenda", "reunion", "archivage", "classement", "procedure", "tableau de bord", "excel",
        "courrier", "mail", "compte rendu", "projet", "outil", "site", "rgpd", "sauvegarde", "odoo"],
}

OUTILS_JOURNAL = ["Odoo", "Pennylane", "Qonto", "Excel", "Word", "Outlook", "Google Sheets", "Teams",
                  "Sage", "EBP", "Cegid", "Canva", "WordPress", "CRM"]


def classer(texte):
    t = norm(texte)
    scores = {b: sum(1 for m in ms if m in t) for b, ms in MOTS_BLOCS.items()}
    meilleur = max(scores.values())
    return [b for b, s in scores.items() if s == meilleur and s > 0] or [4]


def cmd_journal(args, ia):
    journal = charger("journal", [])
    action = args.action or "liste"

    if action == "ajoute":
        texte = " ".join(args.texte) if args.texte else saisir_long("Qu'as-tu fait aujourd'hui ?")
        if not texte:
            return
        blocs = classer(texte)
        outils = [o for o in OUTILS_JOURNAL if norm(o) in norm(texte)]
        journal.append({"date": AUJOURDHUI.isoformat(), "texte": texte, "blocs": blocs, "outils": outils})
        sauver("journal", journal)
        ok(f"Noté. Classé en bloc {', '.join(map(str, blocs))}" +
           (f", outils : {', '.join(outils)}" if outils else "") + ".")
        if not re.search(r"\d", texte):
            info("Astuce : ajoute un chiffre (combien de factures, de dossiers, de temps gagné). "
                 "Le jury du BTS adore ça.")
        return

    if action == "liste":
        titre("Journal d'alternance", f"{len(journal)} entrée(s)")
        recents = journal[-args.nombre:]
        tableau(["Date", "Bloc", "Ce que tu as fait"],
                [[jour(date_fr(e["date"])), ",".join(map(str, e["blocs"])), e["texte"]] for e in recents])
        if not journal:
            info('Commence par : ./kora.py journal ajoute "Saisie de 12 factures fournisseurs sur Pennylane"')
        return

    if action == "bilan":
        titre("Bilan par bloc du BTS")
        compte = {b: sum(1 for e in journal if b in e["blocs"]) for b in BLOCS}
        echelle = max(compte.values()) or 1
        for b, nom in BLOCS.items():
            print(f"  Bloc {b}  {nom:<34} {barre(compte[b], echelle, 20)} {compte[b]}")
        outils = {}
        for e in journal:
            for o in e.get("outils", []):
                outils[o] = outils.get(o, 0) + 1
        if outils:
            print()
            info("Outils les plus utilisés : " + ", ".join(f"{o} ({n})" for o, n in
                                                          sorted(outils.items(), key=lambda x: -x[1])[:5]))
        vides = [b for b in BLOCS if not any(b in e["blocs"] for e in journal)]
        faible = min(BLOCS, key=lambda b: sum(1 for e in journal if b in e["blocs"]))
        print()
        if vides:
            alerte("Aucune situation pour le bloc " + ", ".join(map(str, vides)) +
                   ". Demande à ton tuteur une mission dessus : il te faut de la matière pour l'examen.")
        elif journal:
            info(f"Le bloc {faible} est le moins nourri. C'est là qu'il faut chercher des missions.")
        semaine = [e for e in journal if (AUJOURDHUI - date_fr(e["date"])).days < 7]
        print()
        print(f"  Cette semaine : {len(semaine)} entrée(s).")
        return

    if action == "fiche":
        choisis = [e for e in journal if args.bloc is None or args.bloc in e["blocs"]]
        if args.depuis:
            depuis = date_fr(args.depuis)
            choisis = [e for e in choisis if depuis and date_fr(e["date"]) >= depuis]
        if not choisis:
            erreur("Pas d'entrée correspondante dans le journal.")
            return
        bloc = args.bloc or max(BLOCS, key=lambda b: sum(1 for e in choisis if b in e["blocs"]))
        choisis = [e for e in choisis if bloc in e["blocs"]]
        titre("Fiche de situation professionnelle", f"bloc {bloc} · {len(choisis)} entrée(s)")
        p = profil()
        fiche = None
        if ia.active and not args.local:
            notes = "\n".join(f"- {e['date']} : {e['texte']}" for e in choisis)
            fiche = ia.demander(
                "Tu aides un étudiant de BTS Gestion de la PME à rédiger une fiche de situation "
                "professionnelle pour son passeport professionnel. À partir de ses notes de journal, "
                "rédige une fiche avec ces rubriques, en titres simples en majuscules : INTITULÉ, "
                "CONTEXTE (entreprise, service, période), OBJECTIF, DÉMARCHE (étapes numérotées, à la "
                "première personne), OUTILS, RÉSULTATS (chiffrés si les notes le permettent, sinon "
                "indique entre crochets ce qu'il faut compléter), COMPÉTENCES DU BLOC MOBILISÉES, "
                "DIFFICULTÉS ET SOLUTIONS. N'invente aucun fait absent des notes. " + STYLE,
                [{"role": "user", "content": f"Bloc {bloc} : {BLOCS[bloc]}\n"
                                             f"Entreprise : {p.get('entreprise') or 'non précisée'}\n"
                                             f"Notes :\n{notes}"}],
                effort="medium")
        if not fiche:
            fiche = fiche_locale(choisis, bloc, p)
            print()
            para(fiche, 4)
        dossier = Path(args.sortie)
        dossier.mkdir(parents=True, exist_ok=True)
        nom = dossier / f"fiche-bloc{bloc}-{AUJOURDHUI.isoformat()}.md"
        nom.write_text(fiche, encoding="utf-8")
        print()
        ok(f"Fiche enregistrée : {nom}")
        return


def fiche_locale(entrees, bloc, p):
    outils = sorted({o for e in entrees for o in e.get("outils", [])})
    dates = sorted(date_fr(e["date"]) for e in entrees)
    chiffres = [e["texte"] for e in entrees if re.search(r"\d", e["texte"])]
    etapes = "\n".join(f"{i}. {e['texte'].rstrip('.')}." for i, e in enumerate(entrees, 1))
    return (
        f"# Fiche de situation professionnelle, bloc {bloc}\n\n"
        f"INTITULÉ\n[À formuler en une ligne : l'action principale et son but]\n\n"
        f"CONTEXTE\nEntreprise : {p.get('entreprise') or '[nom, activité, effectif]'}\n"
        f"Période : du {jour(dates[0])} au {jour(dates[-1])}\nAlternant : {p['nom']}, {p['formation']}\n\n"
        f"OBJECTIF\n[Pourquoi cette mission ? Quel problème fallait-il régler ?]\n\n"
        f"DÉMARCHE\n{etapes}\n\n"
        f"OUTILS\n{', '.join(outils) if outils else '[logiciels et documents utilisés]'}\n\n"
        f"RÉSULTATS\n" + ("\n".join("- " + c for c in chiffres) if chiffres else
                          "[Ajoute au moins un chiffre : volume traité, délai, montant récupéré]") +
        f"\n\nCOMPÉTENCES DU BLOC {bloc} : {BLOCS[bloc].upper()}\n[Relie chaque étape à une compétence du référentiel]\n\n"
        "DIFFICULTÉS ET SOLUTIONS\n[Un obstacle rencontré et comment tu l'as surmonté]\n"
    )


# ═══════════════════════════════════════════════════════════════════════════
#  Module 6 : échéances (candidatures, oraux, démarches)
# ═══════════════════════════════════════════════════════════════════════════

def echeances_triees():
    return sorted(charger("echeances", []), key=lambda e: (e["date"], e.get("heure") or "99:99"))


def compte_a_rebours(e):
    jours = (date_fr(e["date"]) - AUJOURDHUI).days
    if e.get("fait"):
        return dim("fait")
    if jours < 0:
        return rouge(f"dépassée de {-jours} j")
    if jours == 0:
        return rouge(gras("aujourd'hui" + (f" à {e['heure']}" if e.get("heure") else "")))
    if jours == 1:
        return rouge("demain")
    if jours <= 7:
        return jaune(f"dans {jours} j")
    return f"dans {jours} j"


def cmd_echeance(args, ia):
    liste = echeances_triees()
    action = args.action or "liste"
    if action == "ajoute":
        if not args.reste or len(args.reste) < 2:
            erreur('Usage : kora echeance ajoute 11/03/2027 "Candidature L3" --heure 18:00')
            return 1
        d = date_fr(args.reste[0])
        if not d:
            erreur("Date illisible. Écris-la en JJ/MM/AAAA.")
            return 1
        liste.append({"date": d.isoformat(), "heure": args.heure or "", "titre": " ".join(args.reste[1:]),
                      "fait": False})
        sauver("echeances", sorted(liste, key=lambda e: e["date"]))
        ok(f"Ajoutée : {jour(d)}{' ' + args.heure if args.heure else ''}, {' '.join(args.reste[1:])}.")
        return 0
    if action in ("fait", "supprime"):
        if not args.reste or not args.reste[0].isdigit() or not 1 <= int(args.reste[0]) <= len(liste):
            erreur("Donne le numéro affiché par `kora echeance`.")
            return 1
        i = int(args.reste[0]) - 1
        if action == "fait":
            liste[i]["fait"] = True
            ok(f"Bravo, c'est bouclé : {liste[i]['titre']}.")
        else:
            ok(f"Supprimée : {liste.pop(i)['titre']}.")
        sauver("echeances", liste)
        return 0
    titre("Échéances", f"{sum(1 for e in liste if not e.get('fait'))} en cours")
    visibles = [(i, e) for i, e in enumerate(liste, 1) if args.tout or not e.get("fait")]
    tableau(["N°", "Date", "Heure", "Quoi", "Quand"],
            [[i, jour(date_fr(e["date"])), e.get("heure") or "", e["titre"], compte_a_rebours(e)]
             for i, e in visibles], [">", "<", "<", "<", "<"])
    if not liste:
        info('Ajoute ta première : kora echeance ajoute 17/12/2026 "Entretien de stage" --heure 10:00')
    return 0


# ═══════════════════════════════════════════════════════════════════════════
#  Module 7 : anglais professionnel (niveau B1 vers B2)
# ═══════════════════════════════════════════════════════════════════════════

VOCAB = [
    ("entretien", "entretien d'embauche", "job interview"),
    ("entretien", "stage", "internship"),
    ("entretien", "stagiaire", "intern"),
    ("entretien", "apprentissage (alternance)", "apprenticeship / work-study program"),
    ("entretien", "lettre de motivation", "cover letter"),
    ("entretien", "compétences", "skills"),
    ("entretien", "points forts", "strengths"),
    ("entretien", "points faibles", "weaknesses"),
    ("entretien", "tuteur (en entreprise)", "mentor / supervisor"),
    ("entretien", "période d'essai", "probation period / trial period"),
    ("entretien", "être à l'aise avec", "to be comfortable with"),
    ("entretien", "rigoureux", "thorough / rigorous"),
    ("entretien", "ponctuel", "punctual / on time"),
    ("entretien", "postuler à un poste", "to apply for a job / to apply for a position"),
    ("bureau", "réunion", "meeting"),
    ("bureau", "ordre du jour", "agenda"),
    ("bureau", "compte rendu", "minutes / report"),
    ("bureau", "date limite", "deadline"),
    ("bureau", "tableur", "spreadsheet"),
    ("bureau", "tableau de bord", "dashboard"),
    ("bureau", "appel d'offres", "call for tenders / tender"),
    ("bureau", "sous-traitant", "subcontractor"),
    ("bureau", "congés payés", "paid leave"),
    ("bureau", "heures supplémentaires", "overtime"),
    ("bureau", "démissionner", "to resign / to quit"),
    ("bureau", "collègue", "colleague / coworker"),
    ("gestion", "facture", "invoice"),
    ("gestion", "devis", "quote / estimate"),
    ("gestion", "bon de commande", "purchase order"),
    ("gestion", "fournisseur", "supplier"),
    ("gestion", "relance de paiement", "payment reminder"),
    ("gestion", "retard de paiement", "late payment"),
    ("gestion", "échéance (de paiement)", "due date"),
    ("gestion", "rapprochement bancaire", "bank reconciliation"),
    ("gestion", "trésorerie", "cash flow / treasury"),
    ("gestion", "chiffre d'affaires", "turnover / revenue"),
    ("gestion", "bénéfice", "profit"),
    ("gestion", "comptabilité", "accounting"),
    ("gestion", "fiche de paie", "payslip"),
    ("gestion", "salarié", "employee"),
]

PHRASES = [
    ("Je prépare un BTS en gestion de PME, en deuxième année.",
     "I'm in the second year of a two-year degree in SME management."),
    ("J'ai traité environ dix-sept factures par semaine.",
     "I handled about seventeen invoices a week."),
    ("Je suis à l'aise avec Excel et les logiciels de gestion.",
     "I'm comfortable with Excel and business management software."),
    ("Pourriez-vous répéter, s'il vous plaît ?", "Could you repeat that, please?"),
    ("Je vous recontacte d'ici vendredi.", "I'll get back to you by Friday."),
    ("Ce qui me plaît dans ce poste, c'est le contact avec les équipes.",
     "What I like about this position is working closely with the teams."),
    ("Je cherche à progresser en gestion de projet.", "I'm looking to improve my project management skills."),
    ("Vous trouverez ma facture en pièce jointe.", "Please find my invoice attached."),
]


def correct_en(reponse, attendu):
    r = norm(reponse).strip(" .!?")
    options = [norm(o).strip(" .!?") for o in attendu.split(" / ")]
    if r in options:
        return 1.0
    sans_article = lambda x: re.sub(r"^(the|a|an|to) ", "", x)
    if sans_article(r) in [sans_article(o) for o in options]:
        return 0.9
    return max(difflib.SequenceMatcher(None, r, o).ratio() for o in options)


def lecon_ia(ia, theme):
    systeme = (
        "Tu es professeur d'anglais pour un francophone de niveau B1 qui vise le B2 et des entretiens "
        f"en anglais. Thème de la leçon : {theme}. Tu mènes une conversation en anglais simple, une "
        "question à la fois. Après chaque réponse de l'élève, écris une ligne 'Correction :' en "
        "français qui reprend ses erreurs (grammaire, vocabulaire, tournure plus naturelle), puis "
        "ta question suivante en anglais. Au bout de 6 échanges, écris 'END' seul sur une ligne puis, "
        "en français, les 5 mots ou expressions à retenir avec leur traduction et l'erreur la plus "
        "fréquente de l'élève. Pas de markdown, pas d'emojis.")
    messages = [{"role": "user", "content": "Hello! I'm ready for my English lesson."}]
    for _ in range(9):
        print()
        texte = ia.demander(systeme, messages, effort="low")
        if texte is None:
            return False
        messages.append({"role": "assistant", "content": texte})
        if re.search(r"^\s*END\s*$", texte, re.M):
            break
        rep = saisir_long("Your answer")
        messages.append({"role": "user", "content": rep or "(I don't know.)"})
    return True


def cmd_anglais(args, ia):
    titre("Anglais professionnel", f"thème : {args.theme or 'tous'}")
    if args.conversation:
        if ia.active and lecon_ia(ia, args.theme or "a job interview for an internship"):
            return 0
        alerte("La conversation demande le mode IA (" + ia.raison + "). Je lance le quiz à la place.")
    cartes = [v for v in VOCAB if not args.theme or v[0] == args.theme] or VOCAB
    random.shuffle(cartes)
    bons, serie = 0, cartes[: args.nombre]
    for n, (_, fr, en) in enumerate(serie, 1):
        vers_en = random.random() < 0.7
        question, attendu = (fr, en) if vers_en else (en.split(" / ")[0], fr)
        print()
        print(dim(f"  {n}/{len(serie)} · " + ("français vers anglais" if vers_en else "anglais vers français")))
        rep = demander(gras(question) + " :")
        score = correct_en(rep, attendu) if rep else 0
        if score >= 0.95:
            bons += 1
            ok("Exact.")
        elif score >= 0.8:
            bons += 1
            ok(f"Presque, attention à l'orthographe : {attendu}")
        else:
            erreur(f"Réponse : {attendu}")
    titre("Score")
    print(f"  {barre(bons, len(serie))} {bons}/{len(serie)}")
    fr, en = random.choice(PHRASES)
    print()
    info("Phrase à placer cette semaine :")
    print("    " + dim(fr))
    print("    " + gras(en))
    hist = charger("anglais", [])
    hist.append({"date": AUJOURDHUI.isoformat(), "score": bons, "total": len(serie)})
    sauver("anglais", hist[-100:])
    if not ia.active:
        print()
        info("Avec l'IA, `kora anglais --conversation` te fait parler et te corrige à chaque réponse.")
    return 0


# ═══════════════════════════════════════════════════════════════════════════
#  Module 8 : préparer un point avec son tuteur (bilan, fin de période d'essai)
# ═══════════════════════════════════════════════════════════════════════════

QUESTIONS_POINT = [
    ("reussites", "Trois choses que tu as faites et dont tu es fier (avec un chiffre si possible)"),
    ("difficultes", "Ce qui a été difficile, et ce que tu as mis en place pour t'en sortir"),
    ("envies", "Les missions que tu voudrais qu'on te confie dans les prochains mois"),
    ("eviter", "Ce que tu ne veux pas devenir ton quotidien (dis-le en termes positifs)"),
    ("besoins", "Ce dont tu as besoin de ton tuteur : du temps, un retour, un accès, une formation"),
]


def cmd_point(args, ia):
    titre("Préparer un point avec ton tuteur", args.objet)
    journal = charger("journal", [])
    depuis = date_fr(args.depuis) if args.depuis else AUJOURDHUI - dt.timedelta(days=120)
    faits = [e for e in journal if date_fr(e["date"]) >= depuis]
    if faits:
        info(f"{len(faits)} entrée(s) de ton journal depuis le {jour(depuis)} vont nourrir la préparation.")
    else:
        alerte("Ton journal est vide sur la période. Note quelques missions avec `kora journal ajoute` : "
               "un bilan sans faits concrets ne pèse pas.")
    para("Réponds franchement, personne d'autre que toi ne lit ça. Ligne vide pour passer.")
    reponses = {}
    for cle, q in QUESTIONS_POINT:
        print()
        print(gras("  " + q))
        reponses[cle] = saisir_long("Ta réponse")
    blocs_vus = {b: sum(1 for e in faits if b in e["blocs"]) for b in BLOCS}
    texte = None
    if ia.active and not args.local:
        print()
        info("Je prépare tes points de discussion.")
        texte = ia.demander(
            "Tu aides un apprenti à préparer un entretien avec son tuteur en entreprise. Objectif : "
            "montrer ce qu'il a apporté, obtenir des missions plus formatrices, et finir sur un "
            "accord concret. Rédige une préparation en 4 parties titrées en majuscules : CE QUE J'AI "
            "APPORTÉ (faits tirés du journal et des réponses, chiffrés si possible, rien d'inventé), "
            "CE QUE J'AI APPRIS, CE QUE JE PROPOSE POUR LA SUITE (formulé comme une proposition utile "
            "à l'entreprise, jamais comme une plainte), QUESTIONS À POSER. Ajoute à la fin deux "
            "phrases d'ouverture prêtes à dire. " + STYLE,
            [{"role": "user", "content": json.dumps({"objet": args.objet, "journal": [e["texte"] for e in faits],
                                                     "reponses": reponses}, ensure_ascii=False)}],
            effort="medium")
    if not texte:
        lignes = [f"# Préparation : {args.objet}", f"Date : {jour(AUJOURDHUI)}", "", "CE QUE J'AI APPORTÉ"]
        lignes += [f"- {e['texte']}" for e in faits[-8:]] or ["- [à compléter avec tes missions]"]
        lignes += [f"- {reponses['reussites']}"] if reponses["reussites"] else []
        lignes += ["", "CE QUI A ÉTÉ DIFFICILE ET CE QUE J'AI FAIT", reponses["difficultes"] or "[à compléter]",
                   "", "CE QUE JE PROPOSE POUR LA SUITE",
                   reponses["envies"] or "[les missions que tu veux, présentées comme utiles à l'équipe]",
                   "", "CE DONT J'AI BESOIN", reponses["besoins"] or "[à compléter]",
                   "", "QUESTIONS À POSER",
                   "- Qu'est-ce que vous attendez de moi d'ici la fin de l'année ?",
                   "- Sur quoi est-ce que je dois progresser en priorité selon vous ?",
                   "- Est-ce que je peux prendre en charge [mission] de bout en bout ?",
                   "", "PHRASE D'OUVERTURE",
                   "Merci de prendre ce temps. J'ai préparé un point rapide sur ce que j'ai fait, "
                   "ce que j'ai appris, et ce que je pourrais prendre en charge ensuite."]
        if reponses["eviter"]:
            lignes += ["", "NOTE POUR TOI (à ne pas lire tel quel)", reponses["eviter"],
                       "Transforme-le en proposition : 'je serais plus utile sur…' plutôt que 'je ne veux pas…'."]
        texte = "\n".join(lignes)
        print()
        para(texte, 4)
    peu = [b for b, n in blocs_vus.items() if n == 0]
    if faits and peu:
        print()
        info("Pour ton BTS, rien sur le bloc " + ", ".join(map(str, peu)) +
             " pendant la période. C'est un bon argument pour demander une mission dessus.")
    dossier = Path(args.sortie)
    dossier.mkdir(parents=True, exist_ok=True)
    f = dossier / f"point-{AUJOURDHUI.isoformat()}.md"
    f.write_text(texte, encoding="utf-8")
    print()
    ok(f"Préparation enregistrée : {f}")
    return 0


# ═══════════════════════════════════════════════════════════════════════════
#  Données d'exemple, profil, tableau de bord
# ═══════════════════════════════════════════════════════════════════════════

def cmd_demo(args, ia):
    titre("Fichiers d'exemple")
    d = Path(args.dossier)
    d.mkdir(parents=True, exist_ok=True)
    j = lambda n: (AUJOURDHUI - dt.timedelta(days=n)).strftime("%d/%m/%Y")
    factures = [
        ["Numéro", "Client", "Type", "Date", "Échéance", "Montant TTC", "Statut", "Email"],
        ["F2026-101", "Boulangerie Martin", "client", j(75), j(45), "1 250,00", "", "compta@boulangerie-martin.fr"],
        ["F2026-102", "Studio Lumière", "client", j(60), j(30), "3 480,00", "", "admin@studio-lumiere.fr"],
        ["F2026-103", "Garage du Parc", "client", j(50), j(20), "620,40", "", ""],
        ["F2026-104", "Cabinet Ndiaye Conseil", "client", j(40), j(10), "2 100,00", "", "contact@ndiaye-conseil.fr"],
        ["F2026-105", "Studio Lumière", "client", j(35), j(5), "890,00", "", "admin@studio-lumiere.fr"],
        ["F2026-106", "Pharmacie des Lilas", "client", j(20), j(-10), "455,00", "", ""],
        ["F2026-107", "Traiteur Sabor", "client", j(65), j(35), "1 800,00", "", ""],
        ["A-5521", "Bureau Vallée", "fournisseur", j(30), j(0), "189,90", "", ""],
        ["A-5522", "OVHcloud", "fournisseur", j(25), j(25), "35,88", "", ""],
    ]
    releve = [
        ["Date", "Contrepartie", "Référence", "Montant"],
        [j(28), "BOULANGERIE MARTIN SARL", "VIR F2026-101", "1250,00"],
        [j(18), "GARAGE DU PARC", "Reglement facture", "620,40"],
        [j(12), "STUDIO LUMIERE", "Paiement", "890,00"],
        [j(9), "CABINET NDIAYE", "F2026-104 acompte", "1000,00"],
        [j(8), "BUREAU VALLEE", "Prélèvement", "-189,90"],
        [j(25), "OVH SAS", "Prelevement", "-35,88"],
        [j(6), "QONTO", "Abonnement mensuel", "-29,00"],
        [j(3), "SAS TECHNO PLUS", "Virement", "540,00"],
    ]
    offre = ("Alternance Assistant(e) de gestion PME, BTS GPME, H/F, Créteil (94)\n"
             "PME de 25 salariés dans la distribution de matériel médical.\n"
             "Missions : facturation clients et suivi des encaissements, relances des impayés, "
             "rapprochements bancaires, saisie des factures fournisseurs, suivi administratif du "
             "personnel (absences, congés), préparation des éléments de paie, tableaux de bord sur Excel.\n"
             "Profil : rigoureux, organisé, à l'aise avec les ERP. Rythme 2 jours école / 3 jours entreprise.")
    for nom, lignes in (("factures.csv", factures), ("releve.csv", releve)):
        with open(d / nom, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh, delimiter=";").writerows(lignes)
    (d / "offre.txt").write_text(offre, encoding="utf-8")
    for f in ("factures.csv", "releve.csv", "offre.txt"):
        ok(str(d / f))
    print()
    para("À essayer maintenant :")
    for c in (f"./kora.py rappro {d}/releve.csv {d}/factures.csv",
              f"./kora.py relance {d}/factures.csv --releve {d}/releve.csv",
              f"./kora.py entretien --offre {d}/offre.txt",
              "./kora.py revise"):
        print("    " + cyan(c))


def cmd_profil(args, ia):
    p = profil()
    titre("Ton profil", str(DOSSIER / "profil.json"))
    if args.modifier:
        for cle in ("nom", "formation", "rythme", "ville", "entreprise", "signature"):
            p[cle] = demander(cle.capitalize(), p.get(cle, ""))
        sauver("profil", p)
        ok("Profil mis à jour.")
    for cle in ("nom", "formation", "rythme", "ville", "entreprise"):
        print(f"  {dim(cle.ljust(11))} {p.get(cle) or dim('(vide)')}")
    print(f"  {dim('outils'.ljust(11))} {', '.join(p['outils'])}")
    for e in p["experiences"]:
        para("• " + e, 14)
    print()
    print(f"  {dim('IA'.ljust(11))} " + (vert(f"active, {ia.nom}") if ia.active else jaune("locale : " + ia.raison)))


BANNIERE = r"""
   ██╗  ██╗ ██████╗ ██████╗  █████╗
   ██║ ██╔╝██╔═══██╗██╔══██╗██╔══██╗
   █████╔╝ ██║   ██║██████╔╝███████║
   ██╔═██╗ ██║   ██║██╔══██╗██╔══██║
   ██║  ██╗╚██████╔╝██║  ██║██║  ██║
   ╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝"""


def tableau_de_bord(ia):
    p = profil()
    print(ocre(BANNIERE))
    print(dim(f"   copilote d'études et de carrière · BTS GPME · v{VERSION}"))
    heure = dt.datetime.now().hour
    salut = "Bonjour" if 5 <= heure < 18 else "Bonsoir"
    print()
    print(f"  {salut} {p['prenom']}. On est le {AUJOURDHUI.strftime('%d/%m/%Y')}.")
    ligne()
    etat = etat_cartes()
    dues = len(a_reviser(etat))
    journal = charger("journal", [])
    semaine = sum(1 for e in journal if (AUJOURDHUI - date_fr(e["date"])).days < 7)
    entretiens = charger("entretiens", [])
    examen = dt.date(2027, 5, 15)
    reste = (examen - AUJOURDHUI).days
    print(f"  Révision     {dues} fiche(s) à revoir aujourd'hui")
    print(f"  Journal      {semaine} entrée(s) cette semaine, {len(journal)} au total")
    if entretiens:
        print(f"  Entretiens   dernier score {entretiens[-1]['moyenne']}/10 ({len(entretiens)} simulé(s))")
    else:
        print("  Entretiens   aucun simulé pour l'instant")
    if reste > 0:
        print(f"  Examen       environ {reste} jours avant les épreuves de mai 2027")
    anglais = charger("anglais", [])
    if anglais:
        print(f"  Anglais      dernier quiz {anglais[-1]['score']}/{anglais[-1]['total']}")
    print("  IA           " + (vert("active, " + ia.nom) if ia.active else jaune("mode local") + dim(" · " + ia.raison)))
    ligne()
    a_venir = [e for e in echeances_triees() if not e.get("fait")
               and (date_fr(e["date"]) - AUJOURDHUI).days <= 120][:5]
    if a_venir:
        print(gras("  À venir"))
        for e in a_venir:
            print(f"  {jour(date_fr(e['date']))}  {e['titre'][:50]:<50}  {compte_a_rebours(e)}")
        ligne()
    proche = next((e for e in a_venir if "entretien" in norm(e["titre"])
                   and 0 <= (date_fr(e["date"]) - AUJOURDHUI).days <= 7), None)
    conseil = None
    if proche:
        conseil = (f"« {proche['titre']} » arrive {compte_a_rebours(proche)}. Fais une simulation par jour "
                   "d'ici là : kora entretien --entreprise \"Nom\"")
    elif dues >= 5:
        conseil = f"{dues} fiches t'attendent. Dix minutes de révision maintenant valent une heure la veille."
    elif semaine == 0:
        conseil = "Rien dans le journal cette semaine. Note une tâche, même petite : c'est ta matière pour l'oral."
    elif not entretiens:
        conseil = "Tu n'as jamais simulé d'entretien. Essaie une fois, ça prend un quart d'heure."
    if conseil:
        info(conseil)


def menu(ia):
    tableau_de_bord(ia)
    while True:
        print()
        action = choix([
            ("entretien", "Simuler un entretien (stage, alternance, école)"),
            ("echeance", "Voir mes échéances"),
            ("revise", "Réviser le BTS (fiches du jour)"),
            ("journal", "Noter ce que j'ai fait aujourd'hui"),
            ("bilan", "Voir le bilan de mon journal par bloc"),
            ("fiche", "Générer une fiche de situation pro"),
            ("anglais", "Leçon d'anglais"),
            ("point", "Préparer un point avec mon tuteur"),
            ("rappro", "Faire un rapprochement bancaire"),
            ("relance", "Préparer des relances de factures"),
            ("demo", "Créer des fichiers d'exemple"),
            ("quitter", "Quitter"),
        ])
        ns = argparse.Namespace(local=False, offre=None, questions=6, bloc=None, nombre=10, generer=None,
                                stats=False, texte=None, depuis=None, sortie="fiches", export=None,
                                analyse=False, releve=None, voir=False, dossier="kora-exemples",
                                type="stage", entreprise=None, action=None, reste=[], heure=None,
                                tout=False, theme=None, conversation=False, objet="Point d'étape")
        if action == "quitter":
            print(dim("  À plus."))
            return
        if action == "entretien":
            ns.type = choix([("stage", "Stage"), ("alternance", "Alternance"), ("ecole", "École ou licence")],
                            "Type d'entretien")
            ns.entreprise = demander("Entreprise ou formation (facultatif) :") or None
            ns.offre = demander("Fichier d'offre (facultatif) :") or None
            cmd_entretien(ns, ia)
        elif action == "echeance":
            cmd_echeance(ns, ia)
        elif action == "anglais":
            ns.conversation = ia.active and demander("Conversation avec correction ? (o/n)", "o").startswith("o")
            cmd_anglais(ns, ia)
        elif action == "point":
            ns.objet = demander("Objet du point :", "Bilan de période d'essai")
            ns.sortie = "points"
            cmd_point(ns, ia)
        elif action == "revise":
            cmd_revise(ns, ia)
        elif action == "journal":
            ns.action = "ajoute"
            cmd_journal(ns, ia)
        elif action in ("bilan", "fiche"):
            ns.action = action
            if action == "fiche":
                b = demander("Bloc 1 à 4 (Entrée = automatique) :")
                ns.bloc = int(b) if b in ("1", "2", "3", "4") else None
            cmd_journal(ns, ia)
        elif action == "rappro":
            ns.releve = demander("Relevé bancaire CSV :", "kora-exemples/releve.csv")
            ns.factures = demander("Factures CSV :", "kora-exemples/factures.csv")
            ns.analyse = ia.active
            cmd_rappro(ns, ia)
        elif action == "relance":
            ns.factures = demander("Factures CSV :", "kora-exemples/factures.csv")
            ns.releve = demander("Relevé pour écarter les factures payées (facultatif) :") or None
            ns.sortie = "relances"
            cmd_relance(ns, ia)
        elif action == "demo":
            cmd_demo(ns, ia)


# ═══════════════════════════════════════════════════════════════════════════
#  Ligne de commande
# ═══════════════════════════════════════════════════════════════════════════

def restaurer_terminal():
    """Coupe le mode « collage encadré » que la saisie peut laisser actif après un Ctrl+C.
    Sans ça, bash reçoit ^[[200~ devant chaque commande collée."""
    if sys.stdout.isatty():
        sys.stdout.write("\033[?2004l")
        sys.stdout.flush()


def cmd_maj(args, ia):
    """Télécharge la dernière version de Kora et remplace ce fichier."""
    import urllib.request
    titre("Mise à jour de Kora", f"version actuelle {VERSION}")
    try:
        with urllib.request.urlopen(SOURCE, timeout=30) as r:
            code = r.read().decode("utf-8")
    except OSError as e:
        erreur(f"Téléchargement impossible : {e}")
        return 1
    m = re.search(r'^VERSION = "([^"]+)"', code, re.M)
    try:
        compile(code, "kora.py", "exec")
    except SyntaxError:
        m = None
    if not m:
        erreur("Le fichier reçu n'est pas une version valide de Kora. Rien n'a été modifié.")
        return 1
    if m.group(1) == VERSION and not args.forcer:
        ok(f"Tu as déjà la dernière version ({VERSION}).")
        return 0
    cible = Path(__file__).resolve()
    tmp = cible.with_suffix(".tmp")
    tmp.write_text(code, encoding="utf-8")
    tmp.chmod(cible.stat().st_mode)
    tmp.replace(cible)
    ok(f"Kora est passé de la version {VERSION} à la version {m.group(1)}.")
    return 0


def construire_parseur():
    pa = argparse.ArgumentParser(
        prog="kora", add_help=False,
        description="Kora, copilote IA de terminal pour un étudiant en BTS GPME.",
        epilog="Sans argument, Kora ouvre le menu interactif.")
    pa.add_argument("-h", "--aide", action="help", help="afficher cette aide")
    pa.add_argument("--version", action="version", version=f"kora {VERSION}")
    sp = pa.add_subparsers(dest="commande", metavar="commande")

    e = sp.add_parser("entretien", help="simuler un entretien (stage, alternance, école)")
    e.add_argument("-t", "--type", choices=["stage", "alternance", "ecole"], default="stage",
                   help="type d'entretien (défaut stage)")
    e.add_argument("-e", "--entreprise", help="entreprise ou formation visée")
    e.add_argument("--offre", help="fichier texte de l'offre ou de la formation")
    e.add_argument("-q", "--questions", type=int, default=6, help="nombre de questions (défaut 6)")
    e.add_argument("--local", action="store_true", help="forcer le mode sans IA")

    r = sp.add_parser("revise", help="réviser le BTS GPME (répétition espacée)")
    r.add_argument("-b", "--bloc", type=int, choices=[1, 2, 3, 4], help="ne réviser qu'un bloc")
    r.add_argument("-n", "--nombre", type=int, default=10, help="fiches par session (défaut 10)")
    r.add_argument("--stats", action="store_true", help="afficher la progression")
    r.add_argument("--generer", metavar="THEME", help="créer de nouvelles fiches avec l'IA")
    r.add_argument("--local", action="store_true", help="correction sans IA")

    b = sp.add_parser("rappro", help="rapprocher un relevé bancaire et des factures")
    b.add_argument("releve", help="CSV du relevé (export Qonto ou autre banque)")
    b.add_argument("factures", help="CSV des factures clients et fournisseurs")
    b.add_argument("--export", metavar="FICHIER", help="exporter le résultat en CSV")
    b.add_argument("--analyse", action="store_true", help="faire commenter les écarts par l'IA")

    l = sp.add_parser("relance", help="préparer les relances des factures en retard")
    l.add_argument("factures", help="CSV des factures")
    l.add_argument("--releve", help="relevé bancaire pour écarter les factures déjà payées")
    l.add_argument("-o", "--sortie", default="relances", help="dossier des brouillons (défaut relances/)")
    l.add_argument("--voir", action="store_true", help="afficher le premier brouillon")
    l.add_argument("--local", action="store_true", help="garder les modèles sans réécriture IA")

    j = sp.add_parser("journal", help="carnet d'alternance et fiches pour le BTS")
    j.add_argument("action", nargs="?", choices=["ajoute", "liste", "bilan", "fiche"], help="défaut : liste")
    j.add_argument("texte", nargs="*", help="texte de l'entrée (avec ajoute)")
    j.add_argument("-b", "--bloc", type=int, choices=[1, 2, 3, 4], help="bloc ciblé pour la fiche")
    j.add_argument("--depuis", help="date de début pour la fiche (JJ/MM/AAAA)")
    j.add_argument("-n", "--nombre", type=int, default=15, help="entrées affichées")
    j.add_argument("-o", "--sortie", default="fiches", help="dossier des fiches (défaut fiches/)")
    j.add_argument("--local", action="store_true", help="fiche à trous sans IA")

    c = sp.add_parser("echeance", help="suivre tes dates limites (candidatures, oraux, démarches)")
    c.add_argument("action", nargs="?", choices=["liste", "ajoute", "fait", "supprime"], help="défaut : liste")
    c.add_argument("reste", nargs="*", help="DATE TITRE avec ajoute, NUMÉRO avec fait ou supprime")
    c.add_argument("--heure", help="heure limite, par exemple 18:00")
    c.add_argument("--tout", action="store_true", help="afficher aussi les échéances faites")

    a = sp.add_parser("anglais", help="leçon d'anglais professionnel")
    a.add_argument("--theme", choices=["entretien", "bureau", "gestion"], help="thème du vocabulaire")
    a.add_argument("-n", "--nombre", type=int, default=10, help="mots par quiz (défaut 10)")
    a.add_argument("-c", "--conversation", action="store_true", help="conversation corrigée par l'IA")

    pt = sp.add_parser("point", help="préparer un point avec ton tuteur")
    pt.add_argument("objet", nargs="?", default="Bilan de période d'essai", help="objet du point")
    pt.add_argument("--depuis", help="journal pris en compte depuis cette date (JJ/MM/AAAA)")
    pt.add_argument("-o", "--sortie", default="points", help="dossier de sortie (défaut points/)")
    pt.add_argument("--local", action="store_true", help="préparation sans IA")

    d = sp.add_parser("demo", help="créer des fichiers d'exemple")
    d.add_argument("dossier", nargs="?", default="kora-exemples")

    u = sp.add_parser("maj", help="mettre Kora à jour")
    u.add_argument("--forcer", action="store_true", help="retélécharger même si la version est identique")

    p = sp.add_parser("profil", help="voir ou modifier ton profil")
    p.add_argument("--modifier", action="store_true")
    return pa


def main(argv=None):
    args = construire_parseur().parse_args(argv)
    ia = IA()
    commandes = {"entretien": cmd_entretien, "revise": cmd_revise, "rappro": cmd_rappro,
                 "relance": cmd_relance, "journal": cmd_journal, "demo": cmd_demo, "profil": cmd_profil,
                 "echeance": cmd_echeance, "anglais": cmd_anglais, "point": cmd_point, "maj": cmd_maj}
    try:
        if not args.commande:
            menu(ia)
            return 0
        return commandes[args.commande](args, ia) or 0
    except KeyboardInterrupt:
        print()
        print(dim("  Interrompu."))
        return 130
    finally:
        restaurer_terminal()


if __name__ == "__main__":
    sys.exit(main())
