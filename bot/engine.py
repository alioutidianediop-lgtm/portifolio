"""Moteur du bot : sources d'offres, score, base SQLite, lettres.
Aucune dépendance externe, uniquement la bibliothèque standard."""
import json, os, re, sqlite3, time, unicodedata, urllib.parse, urllib.request
from datetime import datetime

ICI = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(ICI, "bot.db")
CONFIG = os.path.join(ICI, "config.json")


def config():
    with open(CONFIG, encoding="utf-8") as f:
        return json.load(f)


def norm(t):
    t = unicodedata.normalize("NFD", t or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", t.lower())


# ---------- Base de données ----------
def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS offres(
        id TEXT PRIMARY KEY, titre TEXT, entreprise TEXT, lieu TEXT, url TEXT, contact TEXT,
        description TEXT, score INTEGER, trouve TEXT, statut TEXT DEFAULT 'nouvelle',
        lettre TEXT, relance TEXT, publiee TEXT)""")
    if "publiee" not in [r[1] for r in c.execute("PRAGMA table_info(offres)")]:
        c.execute("ALTER TABLE offres ADD COLUMN publiee TEXT")
    return c


def sauver(offre):
    c = db()
    cur = c.execute("SELECT 1 FROM offres WHERE id=?", (offre["id"],))
    if cur.fetchone():
        c.close()
        return False
    c.execute("""INSERT INTO offres(id,titre,entreprise,lieu,url,contact,description,score,trouve,lettre,publiee)
                 VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
              (offre["id"], offre["titre"], offre["entreprise"], offre["lieu"], offre["url"],
               offre.get("contact", ""), offre["description"], offre["score"],
               datetime.now().isoformat(timespec="seconds"), offre.get("lettre", ""), offre.get("publiee", "")))
    c.commit(); c.close()
    return True


def maj_statut(oid, statut):
    c = db()
    relance = ""
    if statut == "postulee":
        from datetime import timedelta
        relance = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
    c.execute("UPDATE offres SET statut=?, relance=? WHERE id=?", (statut, relance, oid))
    c.commit(); c.close()


def lister():
    c = db()
    rows = c.execute("SELECT * FROM offres ORDER BY (statut='nouvelle') DESC, score DESC").fetchall()
    c.close()
    return rows


def age_jours(date_iso):
    try:
        return (datetime.now() - datetime.strptime(date_iso[:10], "%Y-%m-%d")).days
    except (ValueError, TypeError):
        return 0  # date inconnue : on garde l'offre


# ---------- Score ----------
def evaluer(titre, description, cfg):
    texte = norm(titre + " " + description)
    for mot in cfg["a_exclure"]:
        if norm(mot) in norm(titre):
            return 0, []
    total = sum(cfg["competences"].values())
    trouvees = [k for k in cfg["competences"] if norm(k) in texte]
    pts = sum(cfg["competences"][k] for k in trouvees)
    # on normalise sur un plafond réaliste : une offre ne cite jamais tout
    plafond = max(total * 0.35, 1)
    score = min(100, round(100 * pts / plafond))
    return score, trouvees


# ---------- Sources ----------
def _http(url, data=None, headers=None, timeout=20):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def source_france_travail(cfg):
    """API officielle France Travail (gratuite, clé à demander sur francetravail.io)."""
    ft = cfg["france_travail"]
    if not ft["client_id"] or not ft["client_secret"]:
        return []
    corps = urllib.parse.urlencode({
        "grant_type": "client_credentials", "client_id": ft["client_id"],
        "client_secret": ft["client_secret"], "scope": "api_offresdemploiv2 o2dsoffre"}).encode()
    tok = _http("https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=%2Fpartenaire",
                data=corps, headers={"Content-Type": "application/x-www-form-urlencoded"})["access_token"]
    offres = []
    for mot in cfg["recherche"]["mots_cles"]:
        p = {"motsCles": mot, "departement": ",".join(cfg["recherche"]["departements"][:5]), "range": "0-29",
             "publieeDepuis": 31 if cfg["recherche"]["jours_max"] > 14 else 14 if cfg["recherche"]["jours_max"] > 7 else 7}
        if cfg["recherche"]["type"] == "alternance":
            p["natureContrat"] = "E1,E2"
        elif cfg["recherche"]["type"] == "stage":
            p["motsCles"] = mot + " stage"
        try:
            data = _http("https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search?" + urllib.parse.urlencode(p),
                         headers={"Authorization": "Bearer " + tok})
        except Exception:
            continue
        for o in data.get("resultats", []):
            offres.append({
                "id": "ft-" + o["id"], "titre": o.get("intitule", ""),
                "entreprise": (o.get("entreprise") or {}).get("nom", "Entreprise non précisée"),
                "lieu": (o.get("lieuTravail") or {}).get("libelle", ""),
                "url": (o.get("origineOffre") or {}).get("urlOrigine", ""),
                "contact": (o.get("contact") or {}).get("courriel", ""),
                "description": o.get("description", ""), "publiee": (o.get("dateCreation") or "")[:10]})
        time.sleep(0.4)  # l'API limite le débit
    return offres


def source_demo(cfg):
    """Quelques offres fictives pour tester le bot sans clé ni connexion."""
    return [
        {"id": "demo-1", "titre": "Assistant de gestion en alternance (BTS GPME)", "entreprise": "Exemple SARL",
         "lieu": "Créteil (94)", "publiee": (datetime.now() - __import__("datetime").timedelta(days=3)).strftime("%Y-%m-%d"), "url": "https://example.org/offre1", "contact": "rh@example.org",
         "description": "Facturation clients et fournisseurs, relances, rapprochements bancaires, saisie sur Odoo, suivi sous Excel, accueil et standard. PME de 25 personnes."},
        {"id": "demo-2", "titre": "Assistant administratif et comptable alternance", "entreprise": "Atelier Test SAS",
         "lieu": "Paris 12e (75)", "publiee": (datetime.now() - __import__("datetime").timedelta(days=45)).strftime("%Y-%m-%d"), "url": "https://example.org/offre2", "contact": "",
         "description": "Gestion administrative, classement, comptabilité fournisseurs avec Pennylane, courrier, agenda de la direction, reporting mensuel."},
        {"id": "demo-3", "titre": "Alternance CFA Gestion", "entreprise": "CFA Démo",
         "lieu": "Évry (91)", "url": "https://example.org/offre3", "contact": "",
         "description": "Notre centre de formation recrute pour vous."},
    ]


SOURCES = {"france_travail": source_france_travail, "demo": source_demo}


# ---------- Lettre ----------
def lettre_modele(offre, cfg, trouvees):
    p = cfg["profil"]
    exp = p["experiences"][0]
    prop = ", ".join(trouvees[:4]) if trouvees else "la gestion administrative"
    return (f"Madame, Monsieur,\n\n"
            f"Votre offre « {offre['titre']} » chez {offre['entreprise']} correspond à ce que je cherche. "
            f"Je prépare un {p['formation']}, en {p['recherche']} ({p['rythme']}).\n\n"
            f"Sur le terrain, j'ai déjà pratiqué une partie de vos missions. {exp}. "
            f"Votre annonce parle de {prop} : c'est le quotidien que je connais.\n\n"
            f"Je serais heureux de vous rencontrer pour en parler. Je suis disponible rapidement.\n\n"
            f"Cordialement,\n{p['nom']}\n{cfg.get('telephone','')} {cfg.get('mail_candidat','')}".strip())


def lettre_ia(offre, cfg, trouvees):
    """Utilise l'API Claude si ANTHROPIC_API_KEY est défini, sinon le modèle simple."""
    cle = os.environ.get("ANTHROPIC_API_KEY")
    if not (cfg["ia"]["actif"] and cle):
        return lettre_modele(offre, cfg, trouvees)
    p = cfg["profil"]
    consigne = (
        "Rédige une lettre de motivation de 200 à 250 mots, trois paragraphes, phrases courtes, ton direct. "
        "N'invente aucune expérience, aucun chiffre, aucun outil : utilise uniquement le profil fourni. "
        "Pas de tiret long, pas d'emoji, pas de formule creuse.\n\n"
        f"PROFIL\n{p['nom']}\n{p['formation']}\nRecherche : {p['recherche']} ({p['rythme']})\n"
        + "\n".join("- " + e for e in p["experiences"])
        + f"\n\nOFFRE\n{offre['titre']} chez {offre['entreprise']}\n{offre['description'][:3000]}")
    try:
        r = _http("https://api.anthropic.com/v1/messages",
                  data=json.dumps({"model": cfg["ia"]["modele"], "max_tokens": 900,
                                   "messages": [{"role": "user", "content": consigne}]}).encode(),
                  headers={"x-api-key": cle, "anthropic-version": "2023-06-01", "content-type": "application/json"}, timeout=60)
        return r["content"][0]["text"]
    except Exception:
        return lettre_modele(offre, cfg, trouvees)


# ---------- Un cycle complet ----------
def cycle(sources=None, journal=print):
    cfg = config()
    nouvelles = 0
    for nom in sources or ["france_travail"]:
        try:
            offres = SOURCES[nom](cfg)
        except Exception as e:
            journal(f"source {nom} : {e}")
            continue
        for o in offres:
            if age_jours(o.get("publiee")) > cfg["recherche"]["jours_max"]:
                continue  # trop ancienne
            score, trouvees = evaluer(o["titre"], o["description"], cfg)
            o["score"] = score
            if score < cfg["recherche"]["score_minimum"]:
                continue
            o["lettre"] = lettre_ia(o, cfg, trouvees)
            if sauver(o):
                nouvelles += 1
    journal(f"{nouvelles} nouvelle(s) offre(s)")
    return nouvelles
