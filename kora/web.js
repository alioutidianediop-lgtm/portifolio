'use strict';
/* Kora, version web. Même logique que kora.py, données dans localStorage.
   Les contenus (questions, fiches, vocabulaire) viennent de data.js, généré depuis kora.py
   par generer_data.py : modifie kora.py puis relance ce script. */
{
const MODELE = 'claude-opus-5-5';
const SDK_URL = 'https://esm.sh/@anthropic-ai/sdk@1.20.0';
const D = DATA;
const BLOCS = D.BLOCS;

/* ---------- outils ---------- */
const $ = (id) => document.getElementById(id);
const S = {
  get(k, d) { try { const v = localStorage.getItem('kora_' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('kora_' + k, JSON.stringify(v)); } catch (e) { toast('Stockage du navigateur indisponible.'); } },
};
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
const norm = (s) => String(s ?? '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’‘`]/g, "'");
const mots = (s) => (norm(s).match(/[a-z0-9]+/g) || []).filter((m) => m.length > 2);
const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const TODAY = (() => { const d = new Date(); d.setHours(0, 0, 0, 0); return d; })();
const parseISO = (s) => { const [y, m, d] = String(s).split('-').map(Number); return new Date(y, m - 1, d); };
const jours = (a, b) => Math.round((b - a) / 86400000);
const addDays = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
const fr = (d) => (d ? d.toLocaleDateString('fr-FR') : '-');
const euros = (v) => (v == null ? '-' : v.toLocaleString('fr-FR', { style: 'currency', currency: 'EUR' }));
const pick = (a) => a[Math.floor(Math.random() * a.length)];
const shuffle = (a) => { const b = a.slice(); for (let i = b.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [b[i], b[j]] = [b[j], b[i]]; } return b; };
const sample = (a, n) => shuffle(a).slice(0, n);
let toastT;
function toast(msg) { const t = $('toast'); t.textContent = msg; t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('on'), 2600); }
function bar(v, total) { const p = Math.round(100 * Math.min(v, total || 1) / (total || 1)); return `<div class="bar" role="img" aria-label="${p} %"><i style="width:${p}%"></i></div>`; }
function telecharger(nom, texte, type = 'text/plain') {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([texte], { type: type + ';charset=utf-8' }));
  a.download = nom; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
async function copier(texte) { try { await navigator.clipboard.writeText(texte); toast('Copié.'); } catch (e) { toast('Copie impossible, sélectionne le texte.'); } }
function dice(a, b) { // ressemblance de deux chaînes, 0 à 1
  a = norm(a).replace(/\s+/g, ' ').trim(); b = norm(b).replace(/\s+/g, ' ').trim();
  if (a === b) return 1; if (a.length < 2 || b.length < 2) return 0;
  const big = (s) => { const m = new Map(); for (let i = 0; i < s.length - 1; i++) { const k = s.slice(i, i + 2); m.set(k, (m.get(k) || 0) + 1); } return m; };
  const A = big(a), B = big(b); let inter = 0;
  for (const [k, n] of A) inter += Math.min(n, B.get(k) || 0);
  return (2 * inter) / (a.length + b.length - 2);
}
function similarite(a, b) {
  const A = new Set(mots(a)), B = new Set(mots(b)); if (!A.size || !B.size) return 0;
  let c = 0; A.forEach((m) => B.has(m) && c++);
  return Math.max(c / Math.min(A.size, B.size), 0.9 * dice([...A].sort().join(' '), [...B].sort().join(' ')));
}

/* ---------- profil ---------- */
const profil = () => Object.assign({}, D.PROFIL_DEFAUT, S.get('profil', {}));
function contexteProfil() {
  const p = profil();
  return `La personne s'appelle ${p.nom}. Formation : ${p.formation}. Lieu : ${p.ville}. Outils : ${p.outils.join(', ')}. Expériences : ${p.experiences.join(' ; ')}.`;
}
const STYLE = "Écris en français, comme un humain : phrases courtes et variées, ton direct et naturel, tutoiement. Pas de tiret long, pas d'emojis, pas de formules creuses ni de compliments gratuits. Pas de markdown.";

/* ---------- IA ---------- */
const iaActive = () => !!S.get('cle', '');
// La clé dit qui appeler : celles d'Anthropic commencent par sk-ant, toutes les autres sont
// traitées comme des clés Google (anciennes en AIza, nouvelles en AQ.).
const fournisseur = () => (S.get('cle', '').startsWith('sk-ant') ? 'claude' : 'gemini');
const MODELE_GEMINI = 'gemini-flash-latest';
async function demanderGemini(apiKey, system, messages, max) {
  const modele = S.get('modele_gemini', '') || MODELE_GEMINI;
  let r;
  try {
    r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(modele)}:generateContent`, {
      method: 'POST', headers: { 'content-type': 'application/json', 'x-goog-api-key': apiKey },
      body: JSON.stringify({
        systemInstruction: { parts: [{ text: system }] },
        contents: messages.map((m) => ({ role: m.role === 'assistant' ? 'model' : 'user', parts: [{ text: m.content }] })),
        generationConfig: { maxOutputTokens: max },
      }),
    });
  } catch (e) { throw new Error("Pas de connexion à l'API Gemini."); }
  const d = await r.json().catch(() => ({}));
  if (!r.ok) {
    if (r.status === 429) throw new Error('Quota gratuit Gemini atteint pour le moment. Réessaie plus tard, ou demain.');
    if (r.status === 404) throw new Error(`Modèle « ${modele} » introuvable. Change-le dans Réglages.`);
    if (r.status === 400 || r.status === 403) throw new Error('Clé Gemini refusée ou non autorisée. Vérifie-la dans Réglages.');
    throw new Error(`Erreur Gemini (${r.status}) : ${d.error?.message || ''}`);
  }
  const c = d.candidates?.[0];
  if (!c || c.finishReason === 'SAFETY' || d.promptFeedback?.blockReason) throw new Error('Gemini a bloqué cette demande.');
  return (c.content?.parts || []).map((x) => x.text || '').join('').trim();
}
let Anthropic = null;
async function demanderIA(system, messages, { effort = 'low', max = 4000, onText } = {}) {
  const apiKey = S.get('cle', '');
  if (!apiKey) throw new Error("Ajoute ta clé API dans Réglages pour utiliser l'IA.");
  if (fournisseur() === 'gemini') {
    const t = await demanderGemini(apiKey, system, messages, Math.max(max, 2000));
    if (onText) onText(t);
    return t;
  }
  if (!Anthropic) {
    try { Anthropic = (await import(SDK_URL)).default; } catch (e) { throw new Error("Impossible de charger le module IA. Vérifie ta connexion."); }
  }
  const client = new Anthropic({ apiKey, dangerouslyAllowBrowser: true });
  try {
    const stream = client.beta.messages.stream({
      model: MODELE, max_tokens: max, system, messages,
      output_config: { effort }, betas: ['server-side-fallback-2026-07-01'], fallbacks: 'default',
    });
    if (onText) stream.on('text', (t) => onText(t));
    const final = await stream.finalMessage();
    if (final.stop_reason === 'refusal') throw new Error('Le modèle a refusé cette demande.');
    return final.content.filter((b) => b.type === 'text').map((b) => b.text).join('').trim();
  } catch (e) {
    if (e instanceof Anthropic.AuthenticationError) throw new Error('Clé API refusée. Vérifie-la dans Réglages.');
    if (e instanceof Anthropic.PermissionDeniedError) throw new Error("Cette clé n'a pas accès au modèle.");
    if (e instanceof Anthropic.RateLimitError) throw new Error('Trop de requêtes. Réessaie dans une minute.');
    if (e instanceof Anthropic.APIConnectionError) throw new Error("Pas de connexion à l'API.");
    if (e instanceof Anthropic.APIError) throw new Error(`Erreur de l'API (${e.status}) : ${e.message}`);
    throw e;
  }
}
function majBadge() {
  const b = $('ia-badge'); const on = iaActive();
  b.textContent = on ? (fournisseur() === 'gemini' ? 'IA : Gemini' : 'IA : Claude') : 'Mode local'; b.classList.toggle('on', on);
  b.title = on ? (fournisseur() === 'gemini' ? S.get('modele_gemini', '') || MODELE_GEMINI : MODELE) : 'Ajoute une clé API dans Réglages pour activer l\'IA';
}

/* ---------- navigation ---------- */
function ouvrir(tab) {
  document.querySelectorAll('nav button').forEach((b) => b.classList.toggle('on', b.dataset.tab === tab));
  document.querySelectorAll('main section').forEach((s) => s.classList.toggle('on', s.id === tab));
  const rendus = { accueil: renderAccueil, echeances: renderEcheances, revise: renderStats, journal: renderJournal, reglages: renderReglages, entretien: renderHisto };
  rendus[tab]?.();
  history.replaceState(null, '', '#' + tab);
  window.scrollTo({ top: 0 });
}
$('nav').addEventListener('click', (e) => { const t = e.target.closest('button'); if (t) ouvrir(t.dataset.tab); });
document.addEventListener('click', (e) => { const g = e.target.closest('[data-go]'); if (g) ouvrir(g.dataset.go); });

/* =================== ACCUEIL =================== */
function echeances() { return S.get('echeances', []).slice().sort((a, b) => (a.date + (a.heure || '99')).localeCompare(b.date + (b.heure || '99'))); }
function quand(e) {
  if (e.fait) return '<span class="mute">fait</span>';
  const j = jours(TODAY, parseISO(e.date));
  if (j < 0) return `<span class="ko">dépassée de ${-j} j</span>`;
  if (j === 0) return `<span class="ko"><b>aujourd'hui${e.heure ? ' à ' + esc(e.heure) : ''}</b></span>`;
  if (j === 1) return '<span class="ko">demain</span>';
  if (j <= 7) return `<span class="soon">dans ${j} j</span>`;
  return `dans ${j} j`;
}
function renderAccueil() {
  const p = profil(); const h = new Date().getHours();
  $('salut').textContent = `${h >= 5 && h < 18 ? 'Bonjour' : 'Bonsoir'} ${p.prenom}.`;
  const etat = etatCartes(); const dues = aReviser(etat).length;
  const jr = S.get('journal', []); const semaine = jr.filter((e) => jours(parseISO(e.date), TODAY) < 7).length;
  const ent = S.get('entretiens', []); const ang = S.get('anglais', []);
  const examen = jours(TODAY, new Date(2027, 4, 15));
  const tiles = [
    ['revise', dues, 'fiche(s) à revoir'],
    ['journal', semaine, 'entrée(s) cette semaine'],
    ['entretien', ent.length ? ent[ent.length - 1].moyenne + '/10' : '-', ent.length ? 'dernier entretien simulé' : 'aucun entretien simulé'],
    ['anglais', ang.length ? `${ang[ang.length - 1].score}/${ang[ang.length - 1].total}` : '-', 'dernier quiz d\'anglais'],
  ];
  if (examen > 0) tiles.push(['revise', examen, 'jours avant les épreuves de mai 2027']);
  $('tiles').innerHTML = tiles.map(([go, v, t]) => `<button class="tile" data-go="${go}"><b>${esc(v)}</b><span>${esc(t)}</span></button>`).join('');
  const venir = echeances().filter((e) => !e.fait && jours(TODAY, parseISO(e.date)) <= 120).slice(0, 6);
  $('a-venir').innerHTML = venir.length
    ? `<div class="scroll"><table><tbody>${venir.map((e) => `<tr><td>${fr(parseISO(e.date))}</td><td>${esc(e.titre)}</td><td class="num">${quand(e)}</td></tr>`).join('')}</tbody></table></div>`
    : '<p class="hint">Rien de prévu. Ajoute tes dates dans <a href="#echeances" data-go="echeances">Échéances</a>.</p>';
  const proche = venir.find((e) => norm(e.titre).includes('entretien') && jours(TODAY, parseISO(e.date)) <= 7);
  let c = '';
  if (proche) c = `« ${esc(proche.titre)} » arrive ${quand(proche)}. Fais une simulation par jour d'ici là, dans l'onglet <a href="#entretien" data-go="entretien">Entretien</a>.`;
  else if (dues >= 5) c = `${dues} fiches t'attendent. Dix minutes de révision maintenant valent une heure la veille.`;
  else if (!semaine) c = "Rien dans le journal cette semaine. Note une tâche, même petite : c'est ta matière pour l'oral.";
  $('conseil').innerHTML = c ? `<div class="note">${c}</div>` : '';
}

/* =================== ENTRETIEN =================== */
function analyserReponse(q, rep) {
  const r = norm(rep); const n = r.split(/\s+/).filter(Boolean).length;
  let note = 5; const forces = [], conseils = [];
  if (n < 25) { note -= 2; conseils.push('Trop court. Développe avec un exemple réel, même bref.'); }
  else if (n > 230) { note -= 1; conseils.push("Un peu long. À l'oral, vise une minute et demie."); }
  else note += 0.5;
  if (/\d/.test(r)) { note += 1.5; forces.push('des chiffres concrets'); }
  else if (['experience', 'ouverture', 'technique'].includes(q[0])) conseils.push('Ajoute un chiffre : un volume, une durée, un nombre de dossiers.');
  const outils = D.OUTILS_CONNUS.filter((o) => r.includes(o));
  if (outils.length) { note += 1; forces.push('des outils nommés (' + [...new Set(outils)].slice(0, 3).join(', ') + ')'); }
  else if (q[0] === 'technique') conseils.push('Cite le logiciel que tu utilisais : ça rend la réponse crédible.');
  if (q[0] === 'experience') {
    const manque = Object.entries(D.MARQUEURS_STAR).filter(([, v]) => !v.some((m) => r.includes(m))).map(([k]) => k);
    if (!manque.length) { note += 2; forces.push('une structure situation, action, résultat'); }
    else if (manque.includes('resultat')) conseils.push("Termine par le résultat : qu'est-ce qui a changé grâce à toi ?");
    else conseils.push("Pose d'abord la situation, puis ce que toi tu as fait.");
  }
  const je = (r.match(/\b(je|j')/g) || []).length, on = (r.match(/\bon\b/g) || []).length;
  if (on > je && on >= 3) { note -= 1; conseils.push("Beaucoup de 'on'. Le recruteur veut savoir ce que TOI tu as fait."); }
  const tics = D.TICS.filter((t) => new RegExp('\\b' + t + '\\b').test(r));
  if (tics.length) { note -= 0.5 * tics.length; conseils.push('Tics de langage repérés : ' + tics.join(', ') + '.'); }
  if (['je sais pas', 'je ne sais pas', 'aucune idee', 'pas vraiment'].some((x) => r.includes(x))) { note -= 1; conseils.push("Évite 'je ne sais pas'. Dis plutôt comment tu chercherais la réponse."); }
  if (q[0] === 'cloture' && !rep.includes('?')) { note -= 2; conseils.push('Pose au moins une vraie question.'); }
  if (q[0] === 'motivation' && !['votre', 'vos', 'chez vous', 'entreprise', 'formation', 'groupe', 'programme'].some((m) => r.includes(m))) conseils.push("Parle d'eux (entreprise ou formation), pas seulement de toi.");
  return { note: Math.max(0, Math.min(10, Math.round(note * 10) / 10)), forces, conseils: conseils.slice(0, 3) };
}
function preparerQuestions(offre, nb, genre) {
  const pool = D.QUESTIONS.filter((x) => genre === 'alternance' || !x[1].includes("jours d'école"));
  const q = {}; pool.forEach((x) => (q[x[0]] ||= []).push(x));
  const motiv = D.MOTIVATION[genre];
  const parcours = [q.ouverture[0], ...sample(motiv, genre === 'ecole' ? 2 : 1)];
  let milieu = genre === 'ecole'
    ? [...sample(q.experience, 1), ...sample(motiv, 1), ...q.projet, ...sample(q.soft, 1)]
    : [...sample(q.experience, 2), ...sample(q.technique, 1), ...sample([...q.organisation, ...q.soft, ...q.projet], 1)];
  milieu = [...new Set(milieu)].filter((m) => !parcours.includes(m));
  if (offre && genre !== 'ecole' && milieu.length > 2) {
    const o = norm(offre);
    const cible = ['relance', 'recouvrement', 'impaye'].some((m) => o.includes(m)) ? 'retard de paiement'
      : ['banque', 'rapprochement', 'tresorerie'].some((m) => o.includes(m)) ? 'rapprochement bancaire' : null;
    if (cible) milieu[2] = D.QUESTIONS.find((x) => x[1].includes(cible));
  }
  return [...parcours, ...milieu.slice(0, Math.max(1, nb - parcours.length - 1)), q.cloture[0]];
}
let ENT = null;
function bulle(cls, qui, texte) {
  const d = document.createElement('div'); d.className = 'msg ' + cls;
  d.innerHTML = (qui ? `<span class="who">${esc(qui)}</span>` : '') + `<span class="txt">${esc(texte)}</span>`;
  $('ent-chat').append(d); d.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  return d.querySelector('.txt');
}
$('ent-go').onclick = async () => {
  const genre = $('ent-type').value, entreprise = $('ent-entreprise').value.trim();
  const nb = Math.max(4, Math.min(12, +$('ent-nb').value || 6)), offre = $('ent-offre').value.trim();
  ENT = { genre, entreprise, nb, offre, ia: iaActive(), resultats: [], i: 0, messages: [] };
  $('ent-setup').hidden = true; $('ent-live').hidden = false; $('ent-chat').innerHTML = '';
  $('ent-titre').textContent = `Entretien ${genre === 'ecole' ? "d'admission" : 'de ' + genre}${entreprise ? ' · ' + entreprise : ''} · ${ENT.ia ? 'IA' : 'local'}`;
  if (ENT.ia) {
    const chez = entreprise ? ` chez ${entreprise}` : '';
    ENT.system = `Tu joues le rôle d'${D.ROLES[genre]}${chez}. Si tu connais cette organisation, appuie-toi sur ce que tu sais d'elle pour poser des questions réalistes et vérifier que le candidat s'est renseigné. Tu mènes un vrai entretien : une seule question à la fois, tu rebondis sur ce que le candidat vient de dire, tu creuses quand c'est flou. L'entretien compte environ ${nb} questions. Après chaque réponse du candidat, écris d'abord une ligne qui commence par 'RETOUR :' avec une note sur 10 et un conseil précis, puis une ligne vide, puis ta question suivante en vouvoyant le candidat. Quand l'entretien est fini, écris 'FIN' seul sur une ligne, puis un bilan : trois points forts, trois points à travailler, et la probabilité d'être retenu en une phrase honnête.\n${contexteProfil()}\n${STYLE}${offre ? "\nOffre ou formation visée :\n" + offre : ''}`;
    ENT.messages = [{ role: 'user', content: "Bonjour, je suis prêt pour l'entretien." }];
    await tourIA();
  } else {
    ENT.questions = preparerQuestions(offre, nb, genre);
    if (entreprise) bulle('fb', 'Avant de commencer', `Note pour toi-même trois choses que tu sais sur ${entreprise}, et pourquoi elles te parlent.`);
    bulle('them', `Recruteur (1/${ENT.questions.length})`, ENT.questions[0][1]);
  }
  $('ent-rep').focus();
};
async function tourIA() {
  $('ent-envoi').disabled = true;
  const cible = bulle('them', 'Recruteur', '…'); let txt = '';
  try {
    const texte = await demanderIA(ENT.system, ENT.messages, { onText: (t) => { txt += t; cible.textContent = txt; } });
    cible.textContent = texte;
    ENT.messages.push({ role: 'assistant', content: texte });
    const m = texte.match(/RETOUR\s*:\s*[^\n]*?(\d+(?:[.,]\d)?)\s*\/\s*10/);
    if (m && ENT.resultats.length) ENT.resultats[ENT.resultats.length - 1].note = parseFloat(m[1].replace(',', '.'));
    if (/^\s*FIN\s*$/m.test(texte)) return finEntretien();
  } catch (e) {
    cible.textContent = e.message + ' Je continue en mode local.';
    ENT.ia = false; ENT.questions = preparerQuestions(ENT.offre, ENT.nb, ENT.genre); ENT.i = 0;
    bulle('them', `Recruteur (1/${ENT.questions.length})`, ENT.questions[0][1]);
  } finally { $('ent-envoi').disabled = false; }
}
async function envoyerReponse() {
  if (!ENT || $('ent-envoi').disabled) return;
  const rep = $('ent-rep').value.trim(); if (!rep) return toast('Écris ta réponse avant d\'envoyer.');
  $('ent-rep').value = ''; bulle('me', 'Toi', rep);
  if (ENT.ia) {
    const derniere = ENT.messages[ENT.messages.length - 1].content.split('\n').filter(Boolean).pop() || '';
    ENT.resultats.push({ question: derniere.slice(0, 200), reponse: rep, note: null });
    const fin = ENT.resultats.length >= ENT.nb ? "\n\n(Note de l'application : toutes les questions prévues sont posées, conclus l'entretien maintenant.)" : '';
    ENT.messages.push({ role: 'user', content: rep + fin });
    return tourIA();
  }
  const q = ENT.questions[ENT.i]; const a = analyserReponse(q, rep);
  ENT.resultats.push({ question: q[1], reponse: rep, note: a.note });
  bulle('fb', `Note : ${a.note}/10`, [a.forces.length ? 'Bien : ' + a.forces.join(', ') + '.' : '', ...a.conseils, 'Piste : ' + q[2]].filter(Boolean).join('\n'));
  ENT.i++;
  if (ENT.i >= ENT.questions.length) return finEntretien();
  bulle('them', `Recruteur (${ENT.i + 1}/${ENT.questions.length})`, ENT.questions[ENT.i][1]);
}
$('ent-envoi').onclick = envoyerReponse;
$('ent-rep').addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) envoyerReponse(); });
function finEntretien() {
  const notes = ENT.resultats.map((r) => r.note).filter((n) => n != null);
  $('ent-saisie').hidden = true;
  if (notes.length) {
    const moy = Math.round(10 * notes.reduce((a, b) => a + b, 0) / notes.length) / 10;
    const h = S.get('entretiens', []); const prec = h.length ? h[h.length - 1].moyenne : null;
    h.push({ date: iso(TODAY), moyenne: moy, type: ENT.genre, entreprise: ENT.entreprise, details: ENT.resultats });
    S.set('entretiens', h.slice(-30));
    const faible = ENT.resultats.filter((r) => r.note != null).sort((a, b) => a.note - b.note)[0];
    bulle('fb', 'Bilan', `Moyenne : ${moy}/10 sur ${notes.length} réponses.` + (prec != null ? `\nLa dernière fois : ${prec}/10.` : '') + (faible && faible.note < 6 ? `\nÀ retravailler en priorité : ${faible.question}` : ''));
  }
  const b = document.createElement('button'); b.className = 'p'; b.textContent = 'Nouvel entretien';
  b.onclick = () => { $('ent-live').hidden = true; $('ent-setup').hidden = false; $('ent-saisie').hidden = false; ENT = null; renderHisto(); };
  $('ent-chat').append(b);
}
$('ent-stop').onclick = () => { if (ENT) finEntretien(); };
function renderHisto() {
  const h = S.get('entretiens', []).slice(-8).reverse();
  $('ent-histo').innerHTML = h.length ? `<h3>Derniers entretiens</h3><div class="scroll"><table><thead><tr><th>Date</th><th>Type</th><th>Pour</th><th class="num">Note</th></tr></thead><tbody>${h.map((e) => `<tr><td>${fr(parseISO(e.date))}</td><td>${esc(e.type || '')}</td><td>${esc(e.entreprise || '')}</td><td class="num">${e.moyenne}/10</td></tr>`).join('')}</tbody></table></div>` : '';
}

/* =================== ÉCHÉANCES =================== */
$('ech-ajout').onclick = () => {
  const date = $('ech-date').value, titre = $('ech-titre').value.trim();
  if (!date || !titre) return toast('Il faut une date et un intitulé.');
  const l = S.get('echeances', []); l.push({ id: Date.now(), date, heure: $('ech-heure').value, titre, fait: false });
  S.set('echeances', l); $('ech-titre').value = ''; $('ech-heure').value = ''; toast('Échéance ajoutée.'); renderEcheances();
};
$('ech-tout').onchange = () => renderEcheances();
function renderEcheances() {
  const l = echeances().filter((e) => $('ech-tout').checked || !e.fait);
  $('ech-liste').innerHTML = l.length ? `<div class="scroll"><table><thead><tr><th>Date</th><th>Heure</th><th>Quoi</th><th>Quand</th><th></th></tr></thead><tbody>${l.map((e) => `<tr><td>${fr(parseISO(e.date))}</td><td>${esc(e.heure || '')}</td><td>${esc(e.titre)}</td><td>${quand(e)}</td><td class="num">${e.fait ? '' : `<button class="s" data-fait="${e.id}">Fait</button> `}<button class="s" data-suppr="${e.id}" aria-label="Supprimer">Suppr.</button></td></tr>`).join('')}</tbody></table></div>` : '<p class="hint">Aucune échéance.</p>';
}
$('ech-liste').addEventListener('click', (e) => {
  const f = e.target.dataset.fait, s = e.target.dataset.suppr; if (!f && !s) return;
  let l = S.get('echeances', []);
  if (f) { l.forEach((x) => { if (String(x.id) === f) x.fait = true; }); toast("C'est bouclé."); }
  else l = l.filter((x) => String(x.id) !== s);
  S.set('echeances', l); renderEcheances();
});

/* =================== RÉVISER =================== */
const INTERVALLES = { 1: 1, 2: 1, 3: 3, 4: 7, 5: 16 };
function toutesCartes(etat) {
  const c = {}; D.CARTES.forEach((x, i) => (c[String(i)] = x)); (etat.perso || []).forEach((x, i) => (c['p' + i] = x)); return c;
}
function etatCartes() {
  const e = S.get('revision', { cartes: {}, sessions: [], perso: [] });
  Object.keys(toutesCartes(e)).forEach((k) => (e.cartes[k] ||= { boite: 1, prochaine: iso(TODAY), vues: 0, ok: 0 }));
  return e;
}
function aReviser(etat, bloc) {
  const c = toutesCartes(etat);
  return shuffle(Object.keys(c).filter((k) => parseISO(etat.cartes[k].prochaine) <= TODAY && (!bloc || c[k][0] === bloc)))
    .sort((a, b) => etat.cartes[a].boite - etat.cartes[b].boite);
}
let REV = null;
$('rev-go').onclick = () => {
  const etat = etatCartes(); const file = aReviser(etat, +$('rev-bloc').value || null).slice(0, 10);
  if (!file.length) { $('rev-carte').innerHTML = '<div class="note ok">Rien à revoir aujourd\'hui. Reviens demain.</div>'; return; }
  REV = { etat, file, i: 0, bons: 0 }; montrerCarte();
};
function montrerCarte() {
  const k = REV.file[REV.i], c = toutesCartes(REV.etat)[k], s = REV.etat.cartes[k];
  $('rev-carte').innerHTML = `<div class="flash"><span class="hint">${REV.i + 1}/${REV.file.length} · Bloc ${c[0]} · ${esc(BLOCS[c[0]])} · boîte ${s.boite}</span>
    <p class="q">${esc(c[1])}</p><textarea id="rev-rep" class="short" placeholder="Ta réponse (tu peux laisser vide)"></textarea>
    <div class="acts"><button class="p" id="rev-check">Vérifier</button></div><div id="rev-res"></div></div>`;
  $('rev-check').onclick = verifierCarte; $('rev-rep').focus();
}
async function verifierCarte() {
  const k = REV.file[REV.i], c = toutesCartes(REV.etat)[k], rep = $('rev-rep').value.trim();
  $('rev-check').disabled = true; let score = null, detail = '';
  if (rep && iaActive()) {
    try {
      const t = await demanderIA("Tu corriges un étudiant de BTS Gestion de la PME. Compare sa réponse à la réponse de référence. Première ligne : 'NOTE: x/3' (3 = juste et complet, 0 = faux). Ensuite deux phrases maximum : ce qui manque ou ce qui est faux, et une astuce pour retenir. " + STYLE,
        [{ role: 'user', content: `Question : ${c[1]}\nRéférence : ${c[2]}\nRéponse de l'étudiant : ${rep}` }], { max: 600 });
      const m = t.match(/NOTE\s*:\s*(\d)/); if (m) score = +m[1] / 3; detail = t.replace(/NOTE\s*:\s*\d\s*\/\s*3\s*/, '');
    } catch (e) { toast(e.message); }
  }
  if (rep && score == null) {
    const r = norm(rep); const manq = c[3].filter((m) => !r.includes(norm(m)));
    score = (c[3].length - manq.length) / c[3].length; if (manq.length && score < 1) detail = 'Il manquait : ' + manq.join(', ');
  }
  const juste = score != null && score >= 0.6;
  $('rev-res').innerHTML = `${detail ? `<p class="hint">${esc(detail)}</p>` : ''}<div class="note ${score == null ? '' : juste ? 'ok' : 'ko'}"><b>Réponse :</b> ${esc(c[2])}</div>
    <div class="acts"><button class="p" id="rev-oui">${score == null ? "Je l'avais" : juste ? 'Suivante' : 'Compter juste quand même'}</button><button class="s" id="rev-non">${score == null || juste ? 'À revoir' : 'Suivante'}</button></div>`;
  $('rev-oui').onclick = () => noterCarte(true);
  $('rev-non').onclick = () => noterCarte(false);
}
function noterCarte(juste) {
  const k = REV.file[REV.i], s = REV.etat.cartes[k];
  s.vues++; if (juste) { REV.bons++; s.ok++; s.boite = Math.min(5, s.boite + 1); } else s.boite = 1;
  s.prochaine = iso(addDays(TODAY, INTERVALLES[s.boite])); S.set('revision', REV.etat);
  REV.i++;
  if (REV.i < REV.file.length) return montrerCarte();
  REV.etat.sessions.push({ date: iso(TODAY), vues: REV.file.length, bonnes: REV.bons }); S.set('revision', REV.etat);
  $('rev-carte').innerHTML = `<div class="note ok">Session terminée : ${REV.bons}/${REV.file.length}.</div>`; renderStats();
}
function renderStats() {
  const etat = etatCartes(), c = toutesCartes(etat);
  let html = '<div class="blocs">';
  for (const b of [1, 2, 3, 4]) {
    const ks = Object.keys(c).filter((k) => c[k][0] === b); const m = ks.filter((k) => etat.cartes[k].boite >= 4).length;
    html += `<div><span>Bloc ${b} · ${esc(BLOCS[b])}</span>${bar(m, ks.length)}<span>${m}/${ks.length}</span></div>`;
  }
  const jrs = new Set(etat.sessions.map((s) => s.date)); let serie = 0, d = TODAY;
  while (jrs.has(iso(d))) { serie++; d = addDays(d, -1); }
  $('rev-stats').innerHTML = html + '</div>' + `<p class="hint">Maîtrisées = boîte 4 ou plus.${serie ? ` Série en cours : ${serie} jour(s) d'affilée.` : ''}</p>`;
}
$('rev-gen').onclick = async () => {
  const theme = $('rev-theme').value.trim(); if (!theme) return toast('Indique un thème.');
  if (!iaActive()) return toast("La génération demande l'IA (Réglages).");
  $('rev-gen').disabled = true; $('rev-gen-out').innerHTML = '<p class="hint">Rédaction en cours…</p>';
  try {
    const t = await demanderIA("Tu crées des fiches de révision pour le BTS Gestion de la PME, exactes et conformes au droit français en vigueur. Réponds uniquement avec un tableau JSON, sans texte autour : [{\"bloc\": 1-4, \"question\": \"...\", \"reponse\": \"...\", \"mots_cles\": [\"3 à 5 mots en minuscules sans accents\"]}]. Blocs : 1 relation clients et fournisseurs, 2 risques et finance, 3 ressources humaines, 4 organisation et numérique.",
      [{ role: 'user', content: `5 fiches sur : ${theme}` }], { effort: 'medium', max: 3000 });
    const brut = JSON.parse((t.match(/\[[\s\S]*\]/) || ['[]'])[0]);
    const nouvelles = brut.filter((x) => x && x.question && x.reponse).map((x) => [[1, 2, 3, 4].includes(x.bloc) ? x.bloc : 4, x.question, x.reponse, (x.mots_cles || []).map(norm).slice(0, 5)]);
    const etat = etatCartes(); etat.perso = [...(etat.perso || []), ...nouvelles]; S.set('revision', etat);
    $('rev-gen-out').innerHTML = nouvelles.map((n) => `<p>✔ [Bloc ${n[0]}] ${esc(n[1])}</p>`).join('') || '<p class="ko">Aucune fiche exploitable reçue.</p>';
    renderStats();
  } catch (e) { $('rev-gen-out').innerHTML = `<p class="ko">${esc(e.message)}</p>`; }
  $('rev-gen').disabled = false;
};

/* =================== ANGLAIS =================== */
function correctEn(rep, attendu) {
  const r = norm(rep).replace(/[.!?]+$/, '').trim(); const opts = attendu.split(' / ').map((o) => norm(o).replace(/[.!?]+$/, '').trim());
  if (opts.includes(r)) return 1;
  const sa = (x) => x.replace(/^(the|a|an|to) /, '');
  if (opts.map(sa).includes(sa(r))) return 0.9;
  return Math.max(...opts.map((o) => dice(r, o)));
}
function phraseSemaine() { const [f, e] = pick(D.PHRASES); $('ang-phrase').innerHTML = `<b>Phrase à placer cette semaine</b><br><span class="mute">${esc(f)}</span><br>${esc(e)}`; }
$('ang-quiz').onclick = () => {
  const th = $('ang-theme').value; const cartes = sample(D.VOCAB.filter((v) => !th || v[0] === th), 10);
  const Q = { cartes, i: 0, bons: 0 };
  const suivante = () => {
    if (Q.i >= Q.cartes.length) {
      const h = S.get('anglais', []); h.push({ date: iso(TODAY), score: Q.bons, total: Q.cartes.length }); S.set('anglais', h.slice(-100));
      $('ang-zone').innerHTML = `<div class="note ok">Score : ${Q.bons}/${Q.cartes.length}</div>`; phraseSemaine(); return;
    }
    const [, f, e] = Q.cartes[Q.i]; const versEn = Math.random() < 0.7;
    const question = versEn ? f : e.split(' / ')[0], attendu = versEn ? e : f;
    $('ang-zone').innerHTML = `<div class="flash"><span class="hint">${Q.i + 1}/${Q.cartes.length} · ${versEn ? 'français vers anglais' : 'anglais vers français'}</span><p class="q">${esc(question)}</p>
      <input id="ang-rep" autocomplete="off" autocapitalize="off" spellcheck="false"><div class="acts"><button class="p" id="ang-ok">Vérifier</button></div><div id="ang-res"></div></div>`;
    const valider = () => {
      const s = correctEn($('ang-rep').value, attendu); const b = $('ang-ok');
      if (b.dataset.done) { Q.i++; return suivante(); }
      if (s >= 0.8) Q.bons++;
      $('ang-res').innerHTML = `<div class="note ${s >= 0.8 ? 'ok' : 'ko'}">${s >= 0.95 ? 'Exact.' : s >= 0.8 ? 'Presque, attention à l\'orthographe : ' + esc(attendu) : 'Réponse : ' + esc(attendu)}</div>`;
      b.textContent = 'Suivant (Entrée)'; b.dataset.done = '1'; $('ang-rep').readOnly = true;
    };
    $('ang-ok').onclick = valider;
    $('ang-rep').addEventListener('keydown', (ev) => { if (ev.key === 'Enter') { ev.preventDefault(); valider(); } });
    $('ang-rep').focus();
  };
  suivante();
};
$('ang-conv').onclick = async () => {
  if (!iaActive()) return toast("La conversation demande l'IA. Ajoute ta clé dans Réglages.");
  const theme = $('ang-theme').value || 'a job interview for an internship';
  const sys = `Tu es professeur d'anglais pour un francophone de niveau B1 qui vise le B2 et des entretiens en anglais. Thème de la leçon : ${theme}. Tu mènes une conversation en anglais simple, une question à la fois. Après chaque réponse de l'élève, écris une ligne 'Correction :' en français qui reprend ses erreurs (grammaire, vocabulaire, tournure plus naturelle), puis ta question suivante en anglais. Au bout de 6 échanges, écris 'END' seul sur une ligne puis, en français, les 5 mots ou expressions à retenir avec leur traduction et l'erreur la plus fréquente de l'élève. Pas de markdown, pas d'emojis.`;
  const msgs = [{ role: 'user', content: "Hello! I'm ready for my English lesson." }];
  $('ang-zone').innerHTML = '<div class="chat" id="ang-chat"></div><div id="ang-in"><textarea id="ang-txt" class="short" placeholder="Your answer…"></textarea><div class="acts"><button class="p" id="ang-send">Send</button></div></div>';
  const add = (cls, t) => { const d = document.createElement('div'); d.className = 'msg ' + cls; d.textContent = t; $('ang-chat').append(d); d.scrollIntoView({ block: 'nearest' }); return d; };
  const tour = async () => {
    $('ang-send').disabled = true; const d = add('them', '…'); let acc = '';
    try {
      const t = await demanderIA(sys, msgs, { onText: (x) => { acc += x; d.textContent = acc; } });
      d.textContent = t; msgs.push({ role: 'assistant', content: t });
      if (/^\s*END\s*$/m.test(t)) $('ang-in').hidden = true;
    } catch (e) { d.textContent = e.message; $('ang-in').hidden = true; }
    $('ang-send').disabled = false;
  };
  const envoyer = () => { const v = $('ang-txt').value.trim(); if (!v) return; $('ang-txt').value = ''; add('me', v); msgs.push({ role: 'user', content: v }); tour(); };
  $('ang-send').onclick = envoyer; $('ang-txt').addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) envoyer(); });
  tour();
};

/* =================== JOURNAL =================== */
function classer(t) {
  const n = norm(t); const sc = Object.fromEntries(Object.entries(D.MOTS_BLOCS).map(([b, ms]) => [b, ms.filter((m) => n.includes(m)).length]));
  const max = Math.max(...Object.values(sc)); return max ? Object.keys(sc).filter((b) => sc[b] === max).map(Number) : [4];
}
$('jou-ajout').onclick = () => {
  const t = $('jou-texte').value.trim(); if (!t) return;
  const blocs = classer(t), outils = D.OUTILS_JOURNAL.filter((o) => norm(t).includes(norm(o)));
  const j = S.get('journal', []); j.push({ date: iso(TODAY), texte: t, blocs, outils }); S.set('journal', j);
  $('jou-texte').value = ''; toast(`Noté, bloc ${blocs.join(', ')}.` + (/\d/.test(t) ? '' : ' Ajoute un chiffre la prochaine fois.')); renderJournal();
};
function renderJournal() {
  const j = S.get('journal', []);
  const compte = { 1: 0, 2: 0, 3: 0, 4: 0 }; j.forEach((e) => e.blocs.forEach((b) => compte[b]++));
  const max = Math.max(1, ...Object.values(compte));
  const vides = [1, 2, 3, 4].filter((b) => !compte[b]);
  $('jou-bilan').innerHTML = '<div class="blocs">' + [1, 2, 3, 4].map((b) => `<div><span>Bloc ${b} · ${esc(BLOCS[b])}</span>${bar(compte[b], max)}<span>${compte[b]}</span></div>`).join('') + '</div>'
    + (j.length && vides.length ? `<div class="note">Aucune situation pour le bloc ${vides.join(', ')}. Demande à ton tuteur une mission dessus : il te faut de la matière pour l'examen.</div>` : '');
  $('jou-liste').innerHTML = j.length ? `<div class="scroll"><table><thead><tr><th>Date</th><th>Bloc</th><th>Ce que tu as fait</th><th></th></tr></thead><tbody>${j.map((e, i) => ({ e, i })).reverse().slice(0, 30).map(({ e, i }) => `<tr><td>${fr(parseISO(e.date))}</td><td>${e.blocs.join(', ')}</td><td>${esc(e.texte)}</td><td class="num"><button class="s" data-jsuppr="${i}" aria-label="Supprimer">Suppr.</button></td></tr>`).join('')}</tbody></table></div>` : '<p class="hint">Journal vide.</p>';
}
$('jou-liste').addEventListener('click', (e) => { const i = e.target.dataset.jsuppr; if (i == null) return; const j = S.get('journal', []); j.splice(+i, 1); S.set('journal', j); renderJournal(); });
function ficheLocale(entrees, bloc) {
  const p = profil(); const outils = [...new Set(entrees.flatMap((e) => e.outils || []))];
  const dates = entrees.map((e) => e.date).sort(); const chiffres = entrees.filter((e) => /\d/.test(e.texte));
  return `# Fiche de situation professionnelle, bloc ${bloc}\n\nINTITULÉ\n[À formuler en une ligne : l'action principale et son but]\n\nCONTEXTE\nEntreprise : [nom, activité, effectif]\nPériode : du ${fr(parseISO(dates[0]))} au ${fr(parseISO(dates[dates.length - 1]))}\nÉtudiant : ${p.nom}, ${p.formation}\n\nOBJECTIF\n[Pourquoi cette mission ? Quel problème fallait-il régler ?]\n\nDÉMARCHE\n${entrees.map((e, i) => `${i + 1}. ${e.texte.replace(/\.$/, '')}.`).join('\n')}\n\nOUTILS\n${outils.join(', ') || '[logiciels et documents utilisés]'}\n\nRÉSULTATS\n${chiffres.map((e) => '- ' + e.texte).join('\n') || '[Ajoute au moins un chiffre : volume traité, délai, montant récupéré]'}\n\nCOMPÉTENCES DU BLOC ${bloc} : ${BLOCS[bloc].toUpperCase()}\n[Relie chaque étape à une compétence du référentiel]\n\nDIFFICULTÉS ET SOLUTIONS\n[Un obstacle rencontré et comment tu l'as surmonté]\n`;
}
function zoneTexte(cible, nom) {
  cible.innerHTML = `<pre class="out" id="${cible.id}-txt"></pre><div class="acts"><button class="s" data-copy>Copier</button><button class="s" data-dl>Télécharger</button></div>`;
  const pre = cible.querySelector('pre');
  cible.querySelector('[data-copy]').onclick = () => copier(pre.textContent);
  cible.querySelector('[data-dl]').onclick = () => telecharger(nom, pre.textContent, 'text/markdown');
  return pre;
}
$('fiche-go').onclick = async () => {
  const j = S.get('journal', []); if (!j.length) return toast('Ton journal est vide.');
  let bloc = +$('fiche-bloc').value;
  if (!bloc) bloc = [1, 2, 3, 4].sort((a, b) => j.filter((e) => e.blocs.includes(b)).length - j.filter((e) => e.blocs.includes(a)).length)[0];
  const ent = j.filter((e) => e.blocs.includes(bloc)); if (!ent.length) return toast(`Aucune entrée pour le bloc ${bloc}.`);
  const pre = zoneTexte($('fiche-out'), `fiche-bloc${bloc}-${iso(TODAY)}.md`);
  if (iaActive()) {
    $('fiche-go').disabled = true;
    try {
      pre.textContent = await demanderIA(`Tu aides un étudiant de BTS Gestion de la PME à rédiger une fiche de situation professionnelle pour son passeport professionnel. À partir de ses notes de journal, rédige une fiche avec ces rubriques, en titres simples en majuscules : INTITULÉ, CONTEXTE, OBJECTIF, DÉMARCHE (étapes numérotées, à la première personne), OUTILS, RÉSULTATS (chiffrés si les notes le permettent, sinon indique entre crochets ce qu'il faut compléter), COMPÉTENCES DU BLOC MOBILISÉES, DIFFICULTÉS ET SOLUTIONS. N'invente aucun fait absent des notes. ${STYLE}`,
        [{ role: 'user', content: `Bloc ${bloc} : ${BLOCS[bloc]}\nNotes :\n${ent.map((e) => `- ${e.date} : ${e.texte}`).join('\n')}` }],
        { effort: 'medium', onText: (t) => (pre.textContent += t) });
    } catch (e) { toast(e.message); pre.textContent = ficheLocale(ent, bloc); }
    $('fiche-go').disabled = false;
  } else pre.textContent = ficheLocale(ent, bloc);
};

/* =================== POINT TUTEUR =================== */
$('pt-questions').innerHTML = D.QUESTIONS_POINT.map(([k, q]) => `<label>${esc(q)}<textarea class="short" id="pt-${k}"></textarea></label>`).join('');
$('pt-go').onclick = async () => {
  const objet = $('pt-objet').value.trim() || "Point d'étape";
  const rep = Object.fromEntries(D.QUESTIONS_POINT.map(([k]) => [k, $('pt-' + k).value.trim()]));
  const faits = S.get('journal', []).filter((e) => jours(parseISO(e.date), TODAY) <= 120);
  const pre = zoneTexte($('pt-out'), `point-${iso(TODAY)}.md`);
  const local = () => [
    `# Préparation : ${objet}`, `Date : ${fr(TODAY)}`, '', "CE QUE J'AI APPORTÉ",
    ...(faits.slice(-8).map((e) => '- ' + e.texte)), ...(rep.reussites ? ['- ' + rep.reussites] : []), ...(faits.length || rep.reussites ? [] : ['- [à compléter avec tes missions]']),
    '', "CE QUI A ÉTÉ DIFFICILE ET CE QUE J'AI FAIT", rep.difficultes || '[à compléter]',
    '', 'CE QUE JE PROPOSE POUR LA SUITE', rep.envies || "[les missions que tu veux, présentées comme utiles à l'équipe]",
    '', "CE DONT J'AI BESOIN", rep.besoins || '[à compléter]',
    '', 'QUESTIONS À POSER', "- Qu'est-ce que vous attendez de moi d'ici la fin de l'année ?", '- Sur quoi est-ce que je dois progresser en priorité selon vous ?', '- Est-ce que je peux prendre en charge [mission] de bout en bout ?',
    '', "PHRASE D'OUVERTURE", "Merci de prendre ce temps. J'ai préparé un point rapide sur ce que j'ai fait, ce que j'ai appris, et ce que je pourrais prendre en charge ensuite.",
    ...(rep.eviter ? ['', 'NOTE POUR TOI (à ne pas lire tel quel)', rep.eviter, "Transforme-le en proposition : « je serais plus utile sur… » plutôt que « je ne veux pas… »."] : []),
  ].join('\n');
  if (!faits.length) toast('Journal vide sur la période : la préparation sera moins concrète.');
  if (iaActive()) {
    $('pt-go').disabled = true;
    try {
      pre.textContent = await demanderIA(`Tu aides un apprenti à préparer un entretien avec son tuteur en entreprise. Objectif : montrer ce qu'il a apporté, obtenir des missions plus formatrices, et finir sur un accord concret. Rédige une préparation en 4 parties titrées en majuscules : CE QUE J'AI APPORTÉ (faits tirés du journal et des réponses, chiffrés si possible, rien d'inventé), CE QUE J'AI APPRIS, CE QUE JE PROPOSE POUR LA SUITE (formulé comme une proposition utile à l'entreprise, jamais comme une plainte), QUESTIONS À POSER. Ajoute à la fin deux phrases d'ouverture prêtes à dire. ${STYLE}`,
        [{ role: 'user', content: JSON.stringify({ objet, journal: faits.map((e) => e.texte), reponses: rep }) }],
        { effort: 'medium', onText: (t) => (pre.textContent += t) });
    } catch (e) { toast(e.message); pre.textContent = local(); }
    $('pt-go').disabled = false;
  } else pre.textContent = local();
};

/* =================== RAPPRO ET RELANCES =================== */
function montant(t) {
  if (t == null) return null; let s = String(t).replace(/[\s  €]|EUR/g, ''); if (!s) return null;
  const neg = /^\(.*\)$/.test(s); s = s.replace(/[()]/g, '');
  if (s.includes(',') && s.includes('.')) s = s.lastIndexOf(',') > s.lastIndexOf('.') ? s.replace(/\./g, '').replace(',', '.') : s.replace(/,/g, '');
  else s = s.replace(',', '.');
  const v = parseFloat(s); return isNaN(v) ? null : neg ? -v : v;
}
function dateFr(t) {
  const s = String(t || '').trim(); let m;
  if ((m = s.match(/^(\d{4})[-/](\d{1,2})[-/](\d{1,2})/))) return new Date(+m[1], m[2] - 1, +m[3]);
  if ((m = s.match(/^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})/))) return new Date(m[3].length === 2 ? 2000 + +m[3] : +m[3], m[2] - 1, +m[1]);
  return null;
}
function lireCSV(texte) {
  texte = texte.replace(/^﻿/, ''); const tete = texte.split('\n')[0];
  const sep = [';', ',', '\t', '|'].sort((a, b) => tete.split(b).length - tete.split(a).length)[0];
  const lignes = []; let l = [], champ = '', q = false;
  for (let i = 0; i < texte.length; i++) {
    const c = texte[i];
    if (q) { if (c === '"' && texte[i + 1] === '"') { champ += '"'; i++; } else if (c === '"') q = false; else champ += c; }
    else if (c === '"') q = true; else if (c === sep) { l.push(champ); champ = ''; }
    else if (c === '\n' || c === '\r') { if (c === '\r' && texte[i + 1] === '\n') i++; l.push(champ); champ = ''; if (l.some((x) => x.trim())) lignes.push(l); l = []; }
    else champ += c;
  }
  l.push(champ); if (l.some((x) => x.trim())) lignes.push(l);
  if (lignes.length < 2) throw new Error('Le fichier ne contient pas de données.');
  return { entetes: lignes[0].map((e) => norm(e).trim()), lignes: lignes.slice(1) };
}
function colonnes(entetes, voulues) {
  const pris = new Set(), res = {};
  for (const champ of voulues) {
    for (const alias of D.ALIAS[champ]) {
      const i = entetes.findIndex((e, j) => !pris.has(j) && (e === alias || (alias.length > 3 && e.includes(alias))));
      if (i >= 0) { res[champ] = i; pris.add(i); break; }
    }
  }
  return res;
}
function lireReleve(texte) {
  const { entetes, lignes } = lireCSV(texte); const col = colonnes(entetes, ['date', 'montant', 'debit', 'credit', 'libelle', 'reference']);
  if (!('date' in col) || !('montant' in col || ('debit' in col && 'credit' in col))) throw new Error('Relevé : il faut une colonne date et un montant (ou débit et crédit). Colonnes vues : ' + entetes.join(', '));
  return lignes.map((l) => {
    const g = (c) => (c in col ? l[col[c]] || '' : '');
    const m = 'montant' in col ? montant(g('montant')) : (montant(g('credit')) || 0) - Math.abs(montant(g('debit')) || 0);
    const d = dateFr(g('date')); return m == null || !d ? null : { date: d, montant: Math.round(m * 100) / 100, libelle: (g('libelle') + ' ' + g('reference')).trim() };
  }).filter(Boolean);
}
function lireFactures(texte) {
  const { entetes, lignes } = lireCSV(texte); const col = colonnes(entetes, ['numero', 'tiers', 'date', 'echeance', 'montant', 'type', 'statut', 'email']);
  if (!('montant' in col) || !('tiers' in col)) throw new Error('Factures : il faut une colonne client (ou fournisseur) et un montant. Colonnes vues : ' + entetes.join(', '));
  const defaut = entetes[col.tiers].includes('fournisseur') ? 'fournisseur' : 'client';
  return lignes.map((l, n) => {
    const g = (c) => (c in col ? (l[col[c]] || '').trim() : ''); const m = montant(g('montant')); if (m == null) return null;
    const t = norm(g('type')); const d = dateFr(g('date'));
    return { numero: g('numero') || 'L' + (n + 2), tiers: g('tiers'), date: d, echeance: dateFr(g('echeance')) || (d ? addDays(d, 30) : null), montant: Math.abs(m),
      sens: t.includes('fourn') || t.includes('achat') ? 'fournisseur' : t ? 'client' : defaut, statut: norm(g('statut')), email: g('email') };
  }).filter(Boolean);
}
function scorePaire(f, o) {
  const attendu = f.sens === 'client' ? f.montant : -f.montant; if ((attendu > 0) !== (o.montant > 0)) return [0, ''];
  const lib = norm(o.libelle).replace(/\s/g, ''), num = norm(f.numero).replace(/\s/g, '');
  const aNum = num.length >= 3 && lib.includes(num); const sim = similarite(f.tiers, o.libelle);
  let s = 0; const motif = [];
  if (Math.abs(o.montant - attendu) < 0.01) { s += 55; motif.push('montant exact'); }
  else if (aNum && Math.abs(o.montant) < Math.abs(attendu)) { s += 25; motif.push('paiement partiel'); }
  else return [0, ''];
  if (aNum) { s += 35; motif.push('n° de facture'); }
  s += Math.floor(sim * 30); if (sim >= 0.5) motif.push('nom proche');
  if (f.date) { const e = jours(f.date, o.date); if (e >= 0 && e <= 120) s += 10; else if (e < -5) s -= 15; }
  return [s, motif.join(', ')];
}
function rapprocher(ops, facs) {
  const paires = [];
  facs.forEach((f, i) => ops.forEach((o, j) => { const [s, m] = scorePaire(f, o); if (s >= 55) paires.push([s, i, j, m]); }));
  paires.sort((a, b) => b[0] - a[0]);
  const fp = new Set(), op = new Set(), liens = [];
  for (const [s, i, j, m] of paires) { if (fp.has(i) || op.has(j)) continue; fp.add(i); op.add(j); liens.push({ f: facs[i], o: ops[j], s, motif: m, sur: s >= 80 && !m.includes('partiel') }); }
  return { liens, facsLibres: facs.filter((_, i) => !fp.has(i)), opsLibres: ops.filter((_, j) => !op.has(j)) };
}
const NIVEAUX = [[1, 'rappel', 'Rappel amical'], [15, 'relance', 'Relance ferme'], [45, 'dernier', 'Dernier rappel avant mise en demeure']];
function modeleRelance(f, retard, code) {
  const p = profil(); const sig = p.signature || p.nom;
  const tete = `Objet : facture ${f.numero} du ${fr(f.date)}, ${euros(f.montant)}`;
  const corps = code === 'rappel'
    ? `Bonjour,\n\nSauf erreur de notre part, la facture ${f.numero} d'un montant de ${euros(f.montant)}, arrivée à échéance le ${fr(f.echeance)}, n'apparaît pas encore comme réglée.\n\nIl s'agit peut-être d'un simple oubli. Pourriez-vous vérifier de votre côté et nous indiquer la date de règlement prévue ? Si le paiement est déjà parti, merci de ne pas tenir compte de ce message.`
    : code === 'relance'
      ? `Bonjour,\n\nMalgré notre premier rappel, la facture ${f.numero} de ${euros(f.montant)} reste impayée, avec désormais ${retard} jours de retard sur l'échéance du ${fr(f.echeance)}.\n\nMerci de procéder au règlement sous 8 jours. Si un point bloque (litige, erreur sur la facture, bon de commande manquant), dites-le moi pour qu'on le règle rapidement.\n\nJe vous joins une copie de la facture.`
      : `Bonjour,\n\nLa facture ${f.numero} de ${euros(f.montant)}, échue le ${fr(f.echeance)}, reste impayée malgré nos relances (${retard} jours de retard).\n\nSans règlement sous 8 jours, nous serons contraints d'engager une procédure de recouvrement. Pour rappel, tout retard de paiement entraîne de plein droit des pénalités de retard et une indemnité forfaitaire de 40 € pour frais de recouvrement, conformément à l'article L441-10 du Code de commerce.\n\nNous préférons bien sûr trouver une solution amiable : un échéancier est envisageable si vous nous contactez.`;
  return { objet: tete.replace('Objet : ', ''), texte: `${tete}\n\n${corps}\n\nCordialement,\n${sig}\n` };
}
const table = (tete, lignes, nums = []) => lignes.length
  ? `<div class="scroll"><table><thead><tr>${tete.map((h, i) => `<th${nums.includes(i) ? ' class="num"' : ''}>${h}</th>`).join('')}</tr></thead><tbody>${lignes.map((l) => `<tr>${l.map((c, i) => `<td${nums.includes(i) ? ' class="num"' : ''}>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
  : '<p class="hint">Rien.</p>';
function afficherRappro(ops, facs) {
  const { liens, facsLibres, opsLibres } = rapprocher(ops, facs);
  const surs = liens.filter((l) => l.sur), doutes = liens.filter((l) => !l.sur);
  const du = facsLibres.filter((f) => f.sens === 'client').reduce((a, f) => a + f.montant, 0);
  const retard = facsLibres.filter((f) => f.sens === 'client' && f.echeance && f.echeance < TODAY).reduce((a, f) => a + f.montant, 0);
  const taux = facs.length ? Math.round(100 * liens.length / facs.length) : 0;
  let h = `<div class="tiles"><div class="tile"><b>${taux} %</b><span>rapprochées (${liens.length}/${facs.length})</span></div><div class="tile"><b>${euros(du)}</b><span>reste dû par les clients</span></div><div class="tile"><b class="ko">${euros(retard)}</b><span>dont en retard</span></div></div>`;
  h += `<h3>Rapprochées (${surs.length})</h3>` + table(['Facture', 'Tiers', 'Montant', 'Payée le', 'Indices'], surs.map((l) => [esc(l.f.numero), esc(l.f.tiers), euros(l.o.montant), fr(l.o.date), esc(l.motif)]), [2]);
  if (doutes.length) h += `<h3>À vérifier (${doutes.length})</h3>` + table(['Facture', 'Tiers', 'Attendu', 'Reçu', 'Libellé banque', 'Indices'], doutes.map((l) => [esc(l.f.numero), esc(l.f.tiers), euros(l.f.montant), euros(l.o.montant), esc(l.o.libelle), esc(l.motif)]), [2, 3]);
  h += `<h3>Factures sans paiement (${facsLibres.length})</h3>` + table(['Facture', 'Tiers', 'Sens', 'Montant', 'Échéance', 'État'], facsLibres.sort((a, b) => (a.echeance || 0) - (b.echeance || 0)).map((f) => { const r = f.echeance ? jours(f.echeance, TODAY) : 0; return [esc(f.numero), esc(f.tiers), f.sens, euros(f.montant), fr(f.echeance), r > 0 ? `<span class="ko">${r} j de retard</span>` : `<span class="mute">dans ${-r} j</span>`]; }), [3]);
  h += `<h3>Opérations sans justificatif (${opsLibres.length})</h3>` + table(['Date', 'Libellé', 'Montant'], opsLibres.map((o) => [fr(o.date), esc(o.libelle), euros(o.montant)]), [2]);
  if (opsLibres.length) h += `<div class="note">${opsLibres.length} mouvement(s) sans pièce : frais bancaires, abonnement, oubli de saisie ? Demande le justificatif avant la clôture.</div>`;
  h += '<div class="acts"><button class="s" id="g-csv">Exporter le résultat (CSV)</button></div>';
  const cibles = facsLibres.filter((f) => f.sens === 'client' && f.echeance && !['pay', 'regle', 'solde', 'encaiss'].some((p) => f.statut.includes(p)))
    .map((f) => { const r = jours(f.echeance, TODAY); const nv = NIVEAUX.filter((n) => r >= n[0]).pop(); return nv ? { f, r, nv } : null; })
    .filter(Boolean).sort((a, b) => b.r - a.r);
  h += `<h3>Relances à envoyer (${cibles.length})</h3>`;
  h += cibles.length ? cibles.map(({ f, r, nv }, i) => { const m = modeleRelance(f, r, nv[1]); return `<div class="mail"><span class="tag">${esc(nv[2])}</span> <b>${esc(f.tiers)}</b> · ${euros(f.montant)} · ${r} j de retard<pre id="mail-${i}">${esc(m.texte)}</pre><div class="acts"><button class="s" data-mcopy="${i}">Copier</button>${f.email ? `<a class="s" style="text-decoration:none;color:inherit;border:1px solid var(--line);padding:9px 14px;border-radius:7px" href="mailto:${esc(f.email)}?subject=${encodeURIComponent(m.objet)}&body=${encodeURIComponent(m.texte.split('\n').slice(2).join('\n'))}">Ouvrir dans ma messagerie</a>` : ''}</div></div>`; }).join('') : '<p class="hint">Aucune facture client en retard.</p>';
  $('g-out').innerHTML = h;
  $('g-out').querySelectorAll('[data-mcopy]').forEach((b) => (b.onclick = () => copier($('mail-' + b.dataset.mcopy).textContent)));
  $('g-csv').onclick = () => {
    const q = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const rows = [['statut', 'facture', 'tiers', 'montant_facture', 'date_paiement', 'montant_banque', 'libelle_banque', 'indices']];
    liens.forEach((l) => rows.push([l.sur ? 'rapprochee' : 'a_verifier', l.f.numero, l.f.tiers, l.f.montant, iso(l.o.date), l.o.montant, l.o.libelle, l.motif]));
    facsLibres.forEach((f) => rows.push(['non_payee', f.numero, f.tiers, f.montant, '', '', '', '']));
    opsLibres.forEach((o) => rows.push(['sans_justificatif', '', '', '', iso(o.date), o.montant, o.libelle, '']));
    telecharger(`rapprochement-${iso(TODAY)}.csv`, '﻿' + rows.map((r) => r.map(q).join(';')).join('\n'), 'text/csv');
  };
}
$('g-go').onclick = async () => {
  const r = $('g-releve').files[0], f = $('g-factures').files[0];
  if (!r || !f) return toast('Choisis les deux fichiers, ou essaie avec l\'exemple.');
  try { afficherRappro(lireReleve(await r.text()), lireFactures(await f.text())); }
  catch (e) { $('g-out').innerHTML = `<div class="note ko">${esc(e.message)}</div>`; }
};
$('g-demo').onclick = () => {
  const j = (n) => fr(addDays(TODAY, -n));
  const facs = `Numéro;Client;Type;Date;Échéance;Montant TTC;Statut;Email\nF2026-101;Boulangerie Martin;client;${j(75)};${j(45)};1 250,00;;compta@exemple.fr\nF2026-102;Studio Lumière;client;${j(60)};${j(30)};3 480,00;;admin@exemple.fr\nF2026-103;Garage du Parc;client;${j(50)};${j(20)};620,40;;\nF2026-104;Cabinet Ndiaye Conseil;client;${j(40)};${j(10)};2 100,00;;contact@exemple.fr\nF2026-105;Studio Lumière;client;${j(35)};${j(5)};890,00;;\nF2026-106;Pharmacie des Lilas;client;${j(20)};${j(-10)};455,00;;\nF2026-107;Traiteur Sabor;client;${j(65)};${j(35)};1 800,00;;\nA-5521;Bureau Vallée;fournisseur;${j(30)};${j(0)};189,90;;\nA-5522;OVHcloud;fournisseur;${j(25)};${j(25)};35,88;;`;
  const rel = `Date;Contrepartie;Référence;Montant\n${j(28)};BOULANGERIE MARTIN SARL;VIR F2026-101;1250,00\n${j(18)};GARAGE DU PARC;Reglement facture;620,40\n${j(12)};STUDIO LUMIERE;Paiement;890,00\n${j(9)};CABINET NDIAYE;F2026-104 acompte;1000,00\n${j(8)};BUREAU VALLEE;Prélèvement;-189,90\n${j(25)};OVH SAS;Prelevement;-35,88\n${j(6)};QONTO;Abonnement mensuel;-29,00\n${j(3)};SAS TECHNO PLUS;Virement;540,00`;
  afficherRappro(lireReleve(rel), lireFactures(facs)); toast('Exemple chargé.');
};

/* =================== RÉGLAGES =================== */
function renderReglages() {
  const p = profil();
  $('pr-prenom').value = p.prenom; $('pr-nom').value = p.nom; $('pr-formation').value = p.formation; $('pr-ville').value = p.ville;
  $('pr-exp').value = p.experiences.join('\n'); $('pr-sig').value = p.signature || '';
  $('ia-key').value = ''; $('ia-key').placeholder = iaActive() ? `Clé ${fournisseur() === 'gemini' ? 'Gemini' : 'Claude'} enregistrée (masquée)` : 'Clé Gemini (AIza… ou AQ.…) ou Claude (sk-ant-…)';
  $('ia-modele').value = S.get('modele_gemini', '');
}
$('pr-save').onclick = () => {
  const p = profil();
  Object.assign(p, { prenom: $('pr-prenom').value.trim() || p.prenom, nom: $('pr-nom').value.trim() || p.nom, formation: $('pr-formation').value.trim(), ville: $('pr-ville').value.trim(),
    experiences: $('pr-exp').value.split('\n').map((x) => x.trim()).filter(Boolean), signature: $('pr-sig').value.trim() });
  S.set('profil', p); toast('Profil enregistré.');
};
$('ia-save').onclick = () => {
  const k = $('ia-key').value.trim(), m = $('ia-modele').value.trim();
  if (!k && !iaActive()) return toast('Colle ta clé d\'abord.');
  if (k) S.set('cle', k);
  if (m) S.set('modele_gemini', m); else localStorage.removeItem('kora_modele_gemini');
  majBadge(); renderReglages(); toast('Réglages IA enregistrés sur cet appareil.');
};
$('ia-del').onclick = () => { localStorage.removeItem('kora_cle'); majBadge(); renderReglages(); toast('Clé retirée.'); };
const CLES = ['profil', 'echeances', 'revision', 'journal', 'entretiens', 'anglais'];
$('d-export').onclick = () => telecharger(`kora-sauvegarde-${iso(TODAY)}.json`, JSON.stringify(Object.fromEntries(CLES.map((k) => [k, S.get(k, null)])), null, 2), 'application/json');
$('d-import').onchange = async (e) => {
  const f = e.target.files[0]; if (!f) return;
  try { const d = JSON.parse(await f.text()); CLES.forEach((k) => d[k] != null && S.set(k, d[k])); toast('Sauvegarde importée.'); renderAccueil(); }
  catch (err) { toast('Fichier de sauvegarde illisible.'); }
  e.target.value = '';
};
$('d-reset').onclick = () => {
  if (!confirm('Effacer toutes tes données Kora sur ce navigateur ? Exporte une sauvegarde avant si tu veux les garder.')) return;
  [...CLES, 'cle', 'modele_gemini'].forEach((k) => localStorage.removeItem('kora_' + k)); majBadge(); toast('Données effacées.'); ouvrir('accueil');
};

/* ---------- démarrage ---------- */
majBadge(); phraseSemaine();
$('ech-date').value = iso(addDays(TODAY, 7));
const depart = location.hash.slice(1);
ouvrir(document.getElementById(depart)?.tagName === 'SECTION' ? depart : 'accueil');
}
