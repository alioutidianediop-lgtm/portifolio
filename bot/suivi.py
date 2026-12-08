"""Petit tableau de bord local (127.0.0.1) : offres, lettres, statuts."""
import html, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import engine

PORT = 8765
STATUTS = [("nouvelle", "Nouvelle"), ("postulee", "Postulé"), ("entretien", "Entretien"),
           ("refus", "Refus"), ("ignoree", "Ignorée")]
e = html.escape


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
<p>{e(o['entreprise'])} · {e(o['lieu'])}</p>{relance}</div>
<select onchange="fetch('/statut?id={urllib.parse.quote(o['id'])}&s='+this.value,{{method:'POST'}})">{opts}</select></div>
<div class="act">{lien}{mail}</div>
<details><summary>Lettre prête (à relire)</summary><pre>{e(o['lettre'] or '')}</pre></details></article>""")
    vide = "<p>Aucune offre pour l'instant. Le bot cherche toutes les heures.</p>" if not lignes else ""
    return f"""<!DOCTYPE html><html lang="fr"><meta charset="utf-8"><title>Bot candidatures</title>
<style>body{{font:16px system-ui;max-width:820px;margin:2rem auto;padding:0 1rem;background:#f6f7f9;color:#1a1d23}}
article{{background:#fff;border:1px solid #e1e4ea;border-radius:12px;padding:1rem;margin:.8rem 0}}
.top{{display:flex;gap:1rem;align-items:center}}.top div{{flex:1}}h3{{margin:0 0 .2rem;font-size:1.05rem}}p{{margin:0;color:#555}}
.sc{{background:#e8f7ee;color:#137a3e;border-radius:10px;padding:.5rem .7rem}}.act{{margin:.7rem 0}}
.b{{display:inline-block;margin-right:.5rem;padding:.4rem .8rem;border-radius:8px;background:#1a1d23;color:#fff;text-decoration:none;font-size:.9rem}}
pre{{white-space:pre-wrap;font:inherit;background:#f6f7f9;padding:.8rem;border-radius:8px}}</style>
<h1>Bot candidatures</h1><p>Profil : {e(cfg['profil']['nom'])} · recherche : {e(cfg['recherche']['type'])}. Tu relis, tu valides, tu envoies.</p>
{vide}{''.join(lignes)}"""


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _ok(self, corps=b"", typ="text/html; charset=utf-8"):
        self.send_response(200); self.send_header("Content-Type", typ); self.end_headers(); self.wfile.write(corps)

    def do_GET(self):
        self._ok(page().encode())

    def do_POST(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if "id" in q and q.get("s", [""])[0] in dict(STATUTS):
            engine.maj_statut(q["id"][0], q["s"][0])
        self._ok(b"ok", "text/plain")


def demarrer():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv
