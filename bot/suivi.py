"""Petit tableau de bord local (127.0.0.1) : offres, lettres, statuts."""
import html, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import engine, cv

PORT = 8765
STATUTS = [("nouvelle", "Nouvelle"), ("postulee", "Postulé"), ("entretien", "Entretien"),
           ("refus", "Refus"), ("ignoree", "Ignorée")]
e = html.escape


CSS = """body{font:16px system-ui;max-width:820px;margin:2rem auto;padding:0 1rem;background:#f6f7f9;color:#1a1d23}
article,.card{background:#fff;border:1px solid #e1e4ea;border-radius:12px;padding:1rem;margin:.8rem 0}
.top{display:flex;gap:1rem;align-items:center}.top div{flex:1}h3{margin:0 0 .2rem;font-size:1.05rem}p{color:#555}
.sc{background:#e8f7ee;color:#137a3e;border-radius:10px;padding:.5rem .7rem;font-weight:700}.act{margin:.7rem 0}
.b{display:inline-block;margin:.2rem .5rem .2rem 0;padding:.5rem .9rem;border:0;border-radius:8px;background:#1a1d23;color:#fff;text-decoration:none;font:inherit;font-size:.9rem;cursor:pointer}
.b.alt{background:#fff;color:#1a1d23;border:1px solid #1a1d23}
pre{white-space:pre-wrap;font:inherit;background:#f6f7f9;padding:.8rem;border-radius:8px}
input,textarea{width:100%;box-sizing:border-box;font:inherit;padding:.5rem;border:1px solid #cdd2db;border-radius:8px}
textarea{min-height:240px}label{display:block;margin:.8rem 0 .2rem;font-weight:600}
.tag{display:inline-block;background:#e8f7ee;color:#137a3e;border-radius:99px;padding:.15rem .7rem;margin:.15rem}
.big{display:flex;gap:1rem;text-align:center}.big div{flex:1}.big b{font-size:2rem;display:block}
.up{color:#137a3e}small{color:#777}"""


def _age(o):
    d = engine.age_jours(o["publiee"]) if o["publiee"] else None
    return "" if d is None else f" · publiée il y a {d} j"


def enveloppe(titre, corps):
    return (f'<!DOCTYPE html><html lang="fr"><meta charset="utf-8"><title>{e(titre)}</title><style>{CSS}</style>'
            f'<p><a href="/">Suivi</a> · <a href="/analyser">Analyser une offre</a></p>{corps}')


def formulaire(titre="", entreprise="", texte=""):
    return enveloppe("Analyser une offre", f"""<h1>Analyser une offre</h1>
<p>Colle l'annonce. Je compare avec ton CV et je prépare une version optimisée.</p>
<form method="post" action="/analyser"><label>Intitulé du poste</label><input name="titre" value="{e(titre)}">
<label>Entreprise</label><input name="entreprise" value="{e(entreprise)}">
<label>Texte de l'offre</label><textarea name="offre" required>{e(texte)}</textarea>
<p><button class="b">Analyser</button></p></form>""")


def resultat(titre, entreprise, texte, confirmes):
    r = cv.analyser(texte, titre, confirmes)
    if not r["mots"]:
        return enveloppe("Analyse", "<h1>Analyse</h1><p>Je n'ai trouvé aucun mot-clé connu dans cette offre. Colle l'annonce complète.</p>")
    champs = "".join(f'<input type="hidden" name="{n}" value="{e(v)}">' for n, v in
                     (("titre", titre), ("entreprise", entreprise), ("offre", texte)))
    ok = "".join(f'<span class="tag">{e(v)}</span>' for v in r["ok"].values())
    manq = "".join(f'<label style="font-weight:400"><input type="checkbox" name="confirme" value="{e(k)}" '
                   f'style="width:auto"{" checked" if k in confirmes else ""}> {e(v)} : je maîtrise vraiment</label>'
                   for k, v in r["manquants"].items())
    bloc_manq = (f"<h3>Demandé par l'offre et absent de ton profil</h3><p><small>Coche seulement ce que tu sais faire. "
                 f"On te le demandera en entretien.</small></p>{manq}") if manq else ""
    tout_ok = "<p>Tout ce que demande l'offre est déjà dans ton profil.</p>"
    lettre = engine.lettre_ia({"titre": titre or "le poste", "entreprise": entreprise or "votre entreprise",
                               "description": texte}, engine.config(), list(r["ok"].values()))
    return enveloppe("Analyse", f"""<h1>{e(titre or 'Offre')}</h1><p>{e(entreprise)}</p>
<div class="card big"><div><b>{r['avant']}%</b>CV de base</div><div><b class="up">{r['apres']}%</b>CV optimisé</div></div>
<form method="post">{champs}
<div class="card"><h3>Déjà dans ton profil</h3>{ok or '<p>Aucun mot-clé en commun.</p>'}</div>
<div class="card">{bloc_manq or tout_ok}</div>
<p><button class="b alt" formaction="/analyser">Recalculer le score</button>
<button class="b" formaction="/cv.pdf">Télécharger le CV optimisé (PDF)</button></p></form>
<details><summary>Lettre de motivation (à relire)</summary><pre>{e(lettre)}</pre></details>""")


def page():
    cfg = engine.config()
    lignes = []
    for o in engine.lister():
        mail = ""
        if o["contact"]:
            sujet = urllib.parse.quote(f"Candidature : {o['titre']}")
            corps = urllib.parse.quote(o["lettre"] or "")
            mail = f'<a class="b" href="mailto:{e(o["contact"])}?subject={sujet}&body={corps}">Préparer le mail</a>'
        lien = f'<a class="b" href="{e(o["url"])}" target="_blank" rel="noopener">Voir l\'offre</a>' if o["url"] else ""
        opts = "".join(f'<option value="{k}"{" selected" if k == o["statut"] else ""}>{v}</option>' for k, v in STATUTS)
        relance = f'<small>Relance prévue le {e(o["relance"])}</small>' if o["relance"] else ""
        lignes.append(f"""<article>
<div class="top"><b class="sc">{o['score']}%</b><div><h3>{e(o['titre'])}</h3>
<p>{e(o['entreprise'])} · {e(o['lieu'])}{e(_age(o))}</p>{relance}</div>
<select onchange="fetch('/statut?id={urllib.parse.quote(o['id'])}&s='+this.value,{{method:'POST'}})">{opts}</select></div>
<div class="act">{lien}{mail}<a class="b alt" href="/analyser?id={urllib.parse.quote(o['id'])}">CV sur mesure</a></div>
<details><summary>Lettre prête (à relire)</summary><pre>{e(o['lettre'] or '')}</pre></details></article>""")
    vide = "<p>Aucune offre pour l'instant. Le bot cherche toutes les heures.</p>" if not lignes else ""
    return enveloppe("Bot candidatures", f"""<h1>Bot candidatures</h1><p>Profil : {e(cfg['profil']['nom'])} · recherche : {e(cfg['recherche']['type'])} · offres de moins de {cfg['recherche']['jours_max']} jours. Tu relis, tu valides, tu envoies.</p>
{vide}{''.join(lignes)}""")


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _ok(self, corps=b"", typ="text/html; charset=utf-8"):
        self.send_response(200); self.send_header("Content-Type", typ); self.end_headers(); self.wfile.write(corps)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/analyser":
            q = urllib.parse.parse_qs(u.query)
            if "id" in q:
                for o in engine.lister():
                    if o["id"] == q["id"][0]:
                        return self._ok(formulaire(o["titre"], o["entreprise"], o["description"]).encode())
            return self._ok(formulaire().encode())
        self._ok(page().encode())

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/statut":
            q = urllib.parse.parse_qs(u.query)
            if "id" in q and q.get("s", [""])[0] in dict(STATUTS):
                engine.maj_statut(q["id"][0], q["s"][0])
            return self._ok(b"ok", "text/plain")
        n = int(self.headers.get("Content-Length") or 0)
        f = urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8"), keep_blank_values=True)
        titre, ent, offre = (f.get(k, [""])[0] for k in ("titre", "entreprise", "offre"))
        conf = f.get("confirme", [])
        if u.path == "/analyser":
            return self._ok(resultat(titre, ent, offre, conf).encode())
        if u.path == "/cv.pdf":
            r = cv.analyser(offre, titre, conf)
            nom = "CV-" + "".join(c for c in (ent or titre or "offre") if c.isalnum())[:30] + ".pdf"
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Disposition", f'attachment; filename="{nom}"')
            self.end_headers()
            return self.wfile.write(cv.pdf(r["blocs"], "CV " + engine.config()["profil"]["nom"]))
        self._ok(b"ok", "text/plain")


def demarrer():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv
