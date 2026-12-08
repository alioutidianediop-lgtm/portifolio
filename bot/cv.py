"""Analyse d'une offre, CV sur mesure lisible par les ATS, génération PDF.
Aucune dépendance : le PDF est écrit à la main (texte pur, une colonne, police standard)."""
import re
import engine

# label affiché -> formes que l'on cherche dans une annonce (la première trouvée sert de mot-clé ATS)
VOCAB = {
    "Facturation": ["facturation", "facture", "factures", "facturer"],
    "Devis": ["devis"],
    "Relances et recouvrement": ["relances", "relance", "recouvrement", "impayés"],
    "Rapprochement bancaire": ["rapprochements bancaires", "rapprochement bancaire"],
    "Trésorerie": ["trésorerie"],
    "Comptabilité": ["comptabilité", "comptable", "écritures comptables", "saisie comptable"],
    "Notes de frais": ["notes de frais", "justificatifs"],
    "Paie": ["paie", "variables de paie"],
    "Ressources humaines": ["ressources humaines", "rh", "administration du personnel"],
    "Odoo": ["odoo"], "Pennylane": ["pennylane"], "Qonto": ["qonto"],
    "ERP": ["erp"], "Sage": ["sage"], "EBP": ["ebp"], "Cegid": ["cegid"], "Dolibarr": ["dolibarr"],
    "Excel": ["excel", "tableur", "tableaux croisés dynamiques", "tcd"],
    "Pack Office": ["pack office", "microsoft office", "office 365", "word", "powerpoint", "outlook"],
    "Google Workspace": ["google workspace", "google sheets"],
    "Power BI": ["power bi"],
    "Tableaux de bord et reporting": ["tableaux de bord", "tableau de bord", "reporting", "indicateurs", "kpi"],
    "CRM": ["crm", "hubspot", "salesforce"],
    "Relation client": ["relation client", "service client", "satisfaction client", "litiges", "clientèle"],
    "Gestion des commandes": ["commandes", "commande"],
    "Suivi commercial": ["suivi commercial", "adv", "administration des ventes"],
    "Prospection": ["prospection"],
    "Relation fournisseurs": ["fournisseurs", "fournisseur", "achats"],
    "Accueil et standard": ["accueil", "standard", "téléphonique", "appels"],
    "Agenda et organisation": ["agendas", "agenda", "planning", "organisation de réunions"],
    "Courriers et comptes rendus": ["comptes rendus", "compte rendu", "courriers", "courrier"],
    "Classement et archivage": ["classement", "archivage"],
    "Gestion administrative": ["gestion administrative", "administratif", "administrative"],
    "Gestion de PME": ["pme"],
    "Anglais": ["anglais"],
}


def _present(forme, texte_norm):
    return re.search(r"(?<![a-z0-9])" + re.escape(engine.norm(forme)) + r"(?![a-z0-9])", texte_norm) is not None


def extraire(offre_texte):
    """Mots-clés de l'offre : {label: forme exacte trouvée dans l'annonce}."""
    t = engine.norm(offre_texte)
    out = {}
    for label, formes in VOCAB.items():
        for f in formes:
            if _present(f, t):
                out[label] = f
                break
    return out


_PROPRES = {"odoo": "Odoo", "excel": "Excel", "pennylane": "Pennylane", "qonto": "Qonto", "erp": "ERP", "crm": "CRM",
            "sage": "Sage", "ebp": "EBP", "cegid": "Cegid", "power bi": "Power BI", "pack office": "Pack Office",
            "anglais": "anglais", "pme": "PME", "rh": "RH", "tcd": "TCD", "kpi": "KPI"}


def _joli(f):
    return _PROPRES.get(f, f)


def possedees():
    return set(engine.config()["cv"]["competences_possedees"])


def _classer(mots, confirmes=()):
    poss = possedees() | set(confirmes)
    return ({k: v for k, v in mots.items() if k in poss}, {k: v for k, v in mots.items() if k not in poss})


def construire(cfg, titre=None, mots=None, confirmes=()):
    """Texte du CV sous forme de blocs (type, texte). Sur mesure si mots est fourni."""
    cv, p = cfg["cv"], cfg["profil"]
    blocs = [("nom", p["nom"].upper())]
    blocs.append(("ligne", f"Candidature : {titre}" if titre else cv["titre_ligne"]))
    contact = " | ".join(x for x in [cv["ville"], cfg.get("telephone", ""), cfg.get("mail_candidat", "")] if x)
    blocs.append(("petit", contact))
    mots_ok, _ = _classer(mots or {}, confirmes)
    formes = list(mots_ok.values())
    if mots:
        blocs.append(("titre", "PROFIL"))
        phrase = "Étudiant en BTS Gestion de la PME, en recherche d'alternance (2 jours école, 3 jours entreprise)."
        if formes:
            phrase += " Expérience pratique de : " + ", ".join(_joli(f) for f in formes[:6]) + "."
        blocs.append(("texte", phrase))
        if formes:
            blocs.append(("titre", "COMPÉTENCES CLÉS POUR CE POSTE"))
            blocs.append(("texte", ", ".join(f[0].upper() + f[1:] for f in formes)))
    blocs.append(("titre", "EXPÉRIENCES PROFESSIONNELLES"))
    for e in cv["experiences"]:
        blocs.append(("poste", f"{e['poste']}, {e['lieu']}, {e['periode']}"))
        puces = e["puces"]
        if mots:  # on remonte les puces qui parlent le plus de l'offre
            puces = sorted(puces, key=lambda b: -sum(1 for f in mots.values() if _present(f, engine.norm(b))))
        for b in puces:
            blocs.append(("puce", b))
    blocs.append(("titre", "FORMATION"))
    blocs.append(("poste", cv["formation"][0]))
    for b in cv["formation"][1:]:
        blocs.append(("puce", b))
    blocs.append(("titre", "COMPÉTENCES"))
    blocs.append(("texte", "Outils : " + cv["outils"]))
    blocs.append(("texte", "Langues : " + cv["langues"]))
    blocs.append(("titre", "CENTRES D'INTÉRÊT"))
    blocs.append(("texte", cv["interets"]))
    return blocs


def texte_brut(blocs):
    return "\n".join(t for _, t in blocs)


def score(mots, blocs):
    """Part des mots-clés de l'offre retrouvés tels quels dans le CV."""
    if not mots:
        return 0
    cvn = engine.norm(texte_brut(blocs))
    return round(100 * sum(1 for f in mots.values() if _present(f, cvn)) / len(mots))


def analyser(offre_texte, titre="", confirmes=()):
    cfg = engine.config()
    mots = extraire(offre_texte)
    ok, manquants = _classer(mots, confirmes)
    base = score(mots, construire(cfg))
    sur_mesure = construire(cfg, titre or None, mots, confirmes)
    return {"mots": mots, "ok": ok, "manquants": manquants, "avant": base,
            "apres": score(mots, sur_mesure), "blocs": sur_mesure}


# ---------- PDF minimal, texte pur ----------
_W = dict(zip(" !\"#$%&'()*+,-./0123456789:;<=>?@", [278,278,355,556,556,889,667,191,333,333,389,584,278,333,278,278]+[556]*10+[278,278,584,584,584,556,1015]))
_W.update(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", [667,667,722,722,667,611,778,722,278,500,667,556,833,722,778,667,778,722,667,611,722,667,944,667,667,611]))
_W.update(zip("[\\]^_`", [278,278,278,469,556,333]))
_W.update(zip("abcdefghijklmnopqrstuvwxyz", [556,556,500,556,556,278,556,556,222,222,500,222,833,556,556,556,556,333,500,278,556,500,722,500,500,500]))
_W.update(zip("{|}~", [334,260,334,584]))


def _larg(s, taille, gras=False):
    return sum(_W.get(c, 556) for c in s) * taille / 1000 * (1.06 if gras else 1)


def _coupe(texte, taille, largeur, gras=False):
    lignes, cur = [], ""
    for mot in texte.split(" "):
        essai = (cur + " " + mot).strip()
        if _larg(essai, taille, gras) <= largeur or not cur:
            cur = essai
        else:
            lignes.append(cur); cur = mot
    return lignes + [cur]


def _pdf_texte(s):
    s = s.replace("’", "'").replace("–", "-").replace("—", "-")
    s = s.encode("cp1252", "replace").decode("latin-1")
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def pdf(blocs, titre_doc="CV"):
    A4W, A4H, M = 595, 842, 48
    L = A4W - 2 * M
    styles = {"nom": (20, True, 6), "ligne": (11, True, 2), "petit": (9, False, 8), "titre": (11, True, 4),
              "poste": (10, True, 2), "texte": (10, False, 3), "puce": (10, False, 1.5)}
    pages, cmds, y = [], [], A4H - M

    def nouvelle():
        nonlocal cmds, y
        if cmds:
            pages.append(cmds)
        cmds, y = [], A4H - M

    for typ, txt in blocs:
        taille, gras, apres = styles[typ]
        x, larg = M, L
        if typ == "puce":
            x, larg, txt = M + 12, L - 12, txt
        if typ == "titre":
            y -= 7
        elif typ == "poste" and cmds and not cmds[-1].startswith("0.6 w"):
            y -= 5
        lignes = _coupe(txt, taille, larg, gras)
        for i, ln in enumerate(lignes):
            h = taille * 1.28
            if y - h < M:
                nouvelle()
            y -= h
            font = "F2" if gras else "F1"
            if typ == "puce" and i == 0:
                cmds.append(f"BT /F1 {taille} Tf {M + 2} {y:.1f} Td ({_pdf_texte('-')}) Tj ET")
            cmds.append(f"BT /{font} {taille} Tf {x} {y:.1f} Td ({_pdf_texte(ln)}) Tj ET")
        if typ == "titre":
            cmds.append(f"0.6 w {M} {y - 2:.1f} m {M + L} {y - 2:.1f} l S")
            y -= 3
        y -= apres
    pages.append(cmds)
    objs = [None, None]  # 1 catalogue, 2 pages (remplis plus bas)
    kids = []
    objs.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")      # 3
    objs.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")  # 4
    for cm in pages:
        flux = "\n".join(cm)
        objs.append(f"<< /Length {len(flux.encode('latin-1'))} >>\nstream\n{flux}\nendstream")
        c_id = len(objs)
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {A4W} {A4H}] /Contents {c_id} 0 R "
                    f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> >>")
        kids.append(f"{len(objs)} 0 R")
    objs[0:2] = ["<< /Type /Catalog /Pages 2 0 R >>", f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"]
    objs.append(f"<< /Title ({_pdf_texte(titre_doc)}) /Producer (Bot candidatures) >>")
    out, pos = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objs, 1):
        pos.append(len(out))
        out += f"{i} 0 obj\n".encode() + o.encode("latin-1") + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for p in pos:
        out += f"{p:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info {len(objs)} 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return bytes(out)
