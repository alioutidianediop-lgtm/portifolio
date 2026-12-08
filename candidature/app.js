'use strict';
{
const $ = (id) => document.getElementById(id);
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* stockage indisponible */ } },
};
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
const addDays = (iso, n) => { const [y, m, d] = iso.split('-').map(Number); const x = new Date(y, m - 1, d + n); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`; };

/* ---------- Profils d'origine, repris des CV ---------- */
const EXPERIENCES = `EXPÉRIENCES
Assistant de gestion (stage), Hetep-Iaout Services (HIS), La Courneuve (93), avril à mai 2026
- Facturation : traitement d'environ 17 factures clients et fournisseurs par semaine sur Pennylane, suivi des règlements et relances
- Gestion RH : mise à jour et suivi de 169 dossiers salariés sur une base Excel, collecte des éléments variables de paie
- Trésorerie : rapprochements bancaires et suivi des flux de paiement via Qonto
- ERP : saisie, classement et mise à jour des données sur Odoo

Assistant de direction (stage), MJM Post Prod, Boulogne-Billancourt (92), janvier à mars 2026
- Support direction : gestion des agendas de 7 collaborateurs, rédaction de courriers et comptes rendus, préparation des dossiers de réunion
- Standard et accueil : traitement d'environ 13 appels et courriers par semaine, filtrage et qualification des communications
- Administration : classement, archivage numérique et liaison entre les services

Conseiller client et commercial, Jumia Sénégal, Thiès (Sénégal), sept. 2024 à mars 2025
- Relation client : traitement des commandes et suivi commercial multicanal (téléphone, chat, e-mail)
- Fidélisation : gestion des litiges et amélioration de la satisfaction client

COMPÉTENCES
Outils de gestion : Odoo (ERP), Pennylane, Qonto
Bureautique : Pack Office (Word, Excel, PowerPoint), Google Workspace
Digital : HTML, CSS, JavaScript, WordPress, VS Code
Langues : français (langue maternelle), anglais (notions)
Qualités : rigueur, polyvalence, organisation, sens du service, esprit d'équipe

CENTRES D'INTÉRÊT
Tennis, Formule 1, lecture, technologie, développement personnel`;

const DEFAULTS = {
  stage: {
    head: 'Étudiant BTS Gestion de la PME, recherche de stage',
    edu: "BTS Gestion de la PME (GPME), 2025 à 2027, SKALE Collaborative Business School, Antony (92)\n- Gestion administrative, comptable et commerciale d'une PME\n- Communication interne et externe, gestion des risques, participation à la gestion des ressources humaines\n- Préparation à l'examen BTS, session 2027",
    base: EXPERIENCES,
  },
  alternance: {
    head: "Étudiant BTS Gestion de la PME, recherche d'alternance (2 jours école, 3 jours entreprise)",
    edu: "BTS Gestion de la PME (GPME), 2025 à 2027, SKALE Collaborative Business School, Antony (92)\n- Gestion administrative, comptable et commerciale d'une PME\n- Communication interne et externe, gestion des risques, participation à la gestion des ressources humaines\n- Rythme : 2 jours école, 3 jours entreprise",
    base: EXPERIENCES,
  },
};
const COMMON = { name: 'Aliou Tidiane Diop', mail: '', tel: '', city: 'Sucy-en-Brie (94), mobile en Île-de-France', web: '', key: '' };

/* ancienne version : on récupère les coordonnées déjà saisies */
const legacy = store.get('cand_profile', null);
const common = Object.assign({}, COMMON, store.get('cand_common', legacy ? { name: legacy.name, mail: legacy.mail, tel: legacy.tel, key: legacy.key } : {}));
let kind = store.get('cand_kind', 'stage');
const prof = (k = kind) => Object.assign({}, DEFAULTS[k], store.get('cand_prof_' + k, {}));

/* ---------- Mots-clés (variantes sans accents) ---------- */
const KW = [
  ['Facturation', ['facturation', 'facture', 'factures', 'facturer']],
  ['Devis', ['devis']],
  ['Suivi des règlements et relances', ['relance', 'relances', 'recouvrement', 'reglement', 'reglements', 'impayes']],
  ['Rapprochement bancaire', ['rapprochement bancaire', 'rapprochements bancaires', 'rapprochement', 'rapprochements']],
  ['Trésorerie', ['tresorerie']],
  ['Comptabilité', ['comptabilite', 'comptable', 'ecritures', 'saisie comptable']],
  ['Justificatifs et notes de frais', ['justificatif', 'justificatifs', 'pieces comptables', 'notes de frais']],
  ['Odoo', ['odoo']],
  ['Pennylane', ['pennylane']],
  ['Qonto', ['qonto']],
  ['ERP', ['erp', 'sage', 'ebp', 'cegid', 'dolibarr']],
  ['Excel', ['excel', 'tableur', 'tcd', 'tableaux croises']],
  ['Pack Office', ['pack office', 'office 365', 'word', 'powerpoint', 'outlook']],
  ['Google Workspace', ['google workspace', 'google sheets', 'google docs']],
  ['Tableaux de bord et reporting', ['tableau de bord', 'tableaux de bord', 'reporting', 'indicateurs', 'kpi']],
  ['CRM', ['crm', 'hubspot', 'salesforce']],
  ['Relation client', ['relation client', 'relations clients', 'service client', 'clientele', 'satisfaction client', 'litiges', 'commandes']],
  ['Commercial et ADV', ['commercial', 'commerciale', 'adv', 'administration des ventes', 'prospection']],
  ['Relation fournisseurs', ['fournisseur', 'fournisseurs', 'achats']],
  ['Accueil et standard', ['accueil', 'standard', 'telephone', 'telephonique', 'appels']],
  ['Gestion d\'agendas', ['agenda', 'agendas', 'planning', 'plannings', 'rendez-vous', 'planification']],
  ['Courrier et mails', ['courrier', 'courriers', 'mails', 'e-mails', 'emails', 'correspondance']],
  ['Rédaction et comptes rendus', ['redaction', 'rediger', 'comptes rendus', 'compte rendu', 'notes internes']],
  ['Réunions', ['reunion', 'reunions']],
  ['Classement et archivage', ['archivage', 'classement', 'archiver', 'gestion documentaire']],
  ['Gestion administrative', ['gestion administrative', 'administratif', 'administrative', 'secretariat', 'assistanat', 'assistant', 'assistante']],
  ['Ressources humaines', ['ressources humaines', 'rh', 'dossiers salaries', 'personnel', 'absences', 'conges', 'recrutement', 'onboarding']],
  ['Paie', ['paie', 'elements variables', 'variables de paie']],
  ['Communication', ['communication interne', 'communication']],
  ['Coordination entre services', ['coordination', 'coordonner', 'liaison', 'interlocuteurs', 'transverse']],
  ['Procédures et conformité', ['procedure', 'procedures', 'conformite', 'rgpd', 'confidentialite']],
  ['Gestion de projet', ['gestion de projet', 'chef de projet', 'suivi de projet', 'pilotage']],
  ['Rigueur et organisation', ['rigueur', 'rigoureux', 'rigoureuse', 'organisation', 'organise', 'organisee', 'methodique']],
  ['Autonomie', ['autonomie', 'autonome', 'initiative']],
  ['Polyvalence', ['polyvalence', 'polyvalent', 'polyvalente']],
  ['Esprit d\'équipe', ['esprit d\'equipe', 'travail en equipe', 'collaboratif']],
  ['Sens du service', ['sens du service']],
  ['Anglais', ['anglais', 'english']],
  ['Site web et digital', ['wordpress', 'html', 'site web', 'site internet', 'digital']],
];
const norm = (s) => String(s).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’‘]/g, "'");
const rx = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const hits = (text, variants) => variants.reduce((n, v) => n + (text.match(new RegExp('(^|[^a-z0-9])' + rx(v) + '($|[^a-z0-9])', 'g')) || []).length, 0);

function analyseOffer(text, p) {
  const offer = norm(text); const mine = norm(p.base + ' ' + p.edu);
  const have = [], miss = [];
  for (const [label, variants] of KW) {
    const n = hits(offer, variants); if (!n) continue;
    (hits(mine, variants) ? have : miss).push({ label, variants, w: n >= 2 ? 2 : 1 });
  }
  return { have, miss, extra: new Set() };
}
function scoreOf(a) {
  const tot = [...a.have, ...a.miss].reduce((s, k) => s + k.w, 0);
  const got = a.have.reduce((s, k) => s + k.w, 0) + [...a.extra].reduce((s, i) => s + a.miss[i].w, 0);
  return tot ? Math.round((got / tot) * 100) : 0;
}
const guessJob = (t) => { const m = t.match(/(stagiaire|stage|alternance|assistant|gestionnaire|secr[eé]taire)[^\n.,|:]{0,60}/i); return m ? m[0].replace(/\s*[-–]\s*$/, '').trim() : ''; };

/* ---------- Génération sans IA ---------- */
function parseBase(base) {
  const exps = [], blocks = {}; let cur = null, sec = '';
  for (const raw of base.split('\n')) {
    const line = raw.trim(); if (!line) continue;
    if (/^[A-ZÉÈÊÀÂÎÔÛÇ'’ ]{5,}$/.test(line)) { sec = line; if (!/^EXP/.test(sec)) blocks[sec] = []; continue; }
    if (/^EXP/.test(sec)) {
      if (line.startsWith('- ')) { if (cur) cur.bullets.push(line.slice(2)); } else { cur = { title: line, bullets: [] }; exps.push(cur); }
    } else if (sec) blocks[sec].push(line);
  }
  return { exps, blocks };
}
const rel = (t, kws) => { const n = norm(t); return kws.reduce((s, k) => s + (hits(n, k.variants) ? k.w : 0), 0); };
const lower1 = (s) => (/^(Excel|Odoo|Pennylane|Qonto|ERP|CRM|Pack|Google|ADV|HTML)/.test(s) ? s : s.charAt(0).toLowerCase() + s.slice(1));
const de = (w) => (/^[aeiouyhéèêàâîïôûAEIOUYHÉÈÊÀÂÎ]/.test(w) ? "d'" : 'de ') + w;
const companyOf = (title) => { const parts = title.split(','); return parts.length > 1 ? parts[1].trim() : ''; };

function genLocal({ co, job, a, k }) {
  const p = prof(k); const { exps, blocks } = parseBase(p.base);
  const covered = [...a.have, ...[...a.extra].map((i) => a.miss[i])];
  const top = covered.slice().sort((x, y) => y.w - x.w).map((x) => x.label);
  const contact = [common.city, common.tel, common.mail, common.web].filter(Boolean).join(' | ');
  const ranked = (e) => e.bullets.map((b) => ({ b, r: rel(b, covered) })).sort((x, y) => y.r - x.r);
  const goal = k === 'stage' ? 'un stage' : 'une alternance';
  const target = job || (k === 'stage' ? 'Stage assistant de gestion' : 'Alternance assistant de gestion');

  let cv = `${common.name.toUpperCase()}\n${target}\n${p.head}\n${contact}\n\nPROFIL\n`;
  cv += `Étudiant en BTS Gestion de la PME, je recherche ${goal}${co ? ' chez ' + co : ''}. `;
  cv += top.length ? `Expérience concrète en ${top.slice(0, 3).map(lower1).join(', ')}, ` : 'Deux stages en gestion et une expérience en relation client, ';
  cv += 'avec des outils utilisés en PME (Odoo, Pennylane, Qonto). Rigoureux, organisé et rapidement opérationnel.\n\n';
  if (top.length) cv += `COMPÉTENCES CLÉS POUR CE POSTE\n${top.join(', ')}\n\n`;
  cv += 'EXPÉRIENCES PROFESSIONNELLES\n';
  for (const e of exps) cv += `${e.title}\n${ranked(e).map((x) => '- ' + x.b).join('\n')}\n\n`;
  cv += `FORMATION\n${p.edu}\n\n`;
  for (const [name, lines] of Object.entries(blocks)) cv += `${name}\n${lines.join('\n')}\n\n`;

  const best = exps.map((e) => ({ e, items: ranked(e).filter((x) => x.r > 0).slice(0, 2) })).filter((x) => x.items.length)
    .sort((x, y) => y.items.reduce((s, i) => s + i.r, 0) - x.items.reduce((s, i) => s + i.r, 0)).slice(0, 2);
  let lm = `${common.name}\n${contact}\n\n${co ? co + '\n\n' : ''}Objet : candidature, ${lower1(target)}\n\nMadame, Monsieur,\n\n`;
  lm += `Étudiant en 2e année de BTS Gestion de la PME, je vous propose ma candidature pour ${goal} au sein ${co ? de(co) : 'de votre entreprise'}. `;
  lm += top.length ? `Votre offre demande notamment : ${top.slice(0, 3).map(lower1).join(', ')}. Ce sont des missions que j'ai déjà menées en entreprise.\n\n` : "Les missions que vous décrivez correspondent à ce que j'ai déjà pratiqué en entreprise.\n\n";
  if (best.length) {
    lm += best.map((x, i) => {
      const who = companyOf(x.e.title) || 'cette expérience';
      const what = x.items.map((it) => lower1(it.b.replace(/^[^:]{2,30} : /, ''))).join(' ; ');
      return `Chez ${who}, j'ai ${i ? 'aussi ' : 'notamment '}assuré : ${what}.`;
    }).join(' ');
    lm += '\n\n';
  }
  lm += k === 'stage'
    ? 'Je travaille avec méthode, je vérifie ce que je produis et je signale ce qui bloque. Je peux être opérationnel rapidement sur vos outils et vos procédures.\n\n'
    : 'Je travaille avec méthode, je vérifie ce que je produis et je signale ce qui bloque. Mon rythme de 2 jours en école et 3 jours en entreprise me permet de suivre vos dossiers dans la durée.\n\n';
  lm += `Je serais heureux d'échanger avec vous pour vous présenter mon parcours. Je vous remercie pour l'attention portée à ma candidature.\n\nCordialement,\n${common.name}`;
  return { cv: cv.trim(), lm };
}

/* ---------- Génération avec Claude ---------- */
async function genAI({ co, job, a, k, offer }) {
  if (!common.key) throw new Error('Ajoute ta clé API dans « Mon profil », ou choisis le mode sans IA.');
  const p = prof(k); const extras = [...a.extra].map((i) => a.miss[i].label);
  const system = `Tu rédiges des candidatures en français pour un étudiant en BTS Gestion de la PME qui cherche ${k === 'stage' ? 'un stage' : 'une alternance'}. Règles strictes :
1. Tu n'inventes RIEN : ni expérience, ni chiffre, ni outil, ni date. Tu utilises uniquement le profil fourni et les compétences que le candidat a confirmées.
2. Tu reprends le vocabulaire exact de l'offre quand le candidat a la compétence, pour passer les filtres ATS.
3. CV en texte simple, une colonne. Ligne 1 : le nom. Ligne 2 : l'intitulé visé. Ligne 3 : le titre. Ligne 4 : les coordonnées. Puis les rubriques en MAJUSCULES : PROFIL, COMPÉTENCES CLÉS POUR CE POSTE, EXPÉRIENCES PROFESSIONNELLES, FORMATION, COMPÉTENCES, CENTRES D'INTÉRÊT. Puces avec « - ». Pas de tableau. Ordonne les puces par pertinence. Une page.
4. Lettre de 200 à 260 mots, trois paragraphes, phrases courtes et variées, ton direct et naturel, des faits précis et chiffrés tirés du profil. Aucun tiret long, aucune formule creuse (« je me permets », « dynamique et motivé »), pas d'emoji.
5. Réponds exactement ainsi : une ligne =====CV=====, le CV, une ligne =====LETTRE=====, la lettre. Rien d'autre.`;
  const user = `CANDIDAT\nNom : ${common.name}\nCoordonnées : ${[common.city, common.tel, common.mail, common.web].filter(Boolean).join(' | ')}\nTitre : ${p.head}\nFormation :\n${p.edu}\n\n${p.base}\n\nCOMPÉTENCES CONFIRMÉES EN PLUS\n${extras.join(', ') || 'aucune'}\n\nOFFRE\nEntreprise : ${co || 'non précisée'}\nPoste : ${job || 'non précisé'}\n${offer}`;
  const r = await fetch('https://api.anthropic.com/v1/messages', {
    method: 'POST',
    headers: { 'content-type': 'application/json', 'x-api-key': common.key, 'anthropic-version': '2023-06-01', 'anthropic-dangerous-direct-browser-access': 'true' },
    body: JSON.stringify({ model: 'claude-sonnet-5-5', max_tokens: 3000, system, messages: [{ role: 'user', content: user }] }),
  });
  if (!r.ok) throw new Error('Erreur API ' + r.status + ' : ' + (await r.text()).slice(0, 200));
  const data = await r.json();
  const text = (data.content || []).map((c) => c.text || '').join('');
  const m = text.match(/=====CV=====\s*([\s\S]*?)\s*=====LETTRE=====\s*([\s\S]*)/);
  if (!m) throw new Error("Réponse inattendue de l'IA, réessaie.");
  return { cv: m[1].trim(), lm: m[2].trim() };
}

/* ---------- Affichage d'un résultat ---------- */
const RESULTS = {};
let uid = 0;
function outputHTML(res, meta) {
  const id = ++uid; RESULTS[id] = meta;
  const box = (what, key, label) => `<div><label for="${key}${id}">${label}</label><textarea id="${key}${id}">${esc(res[key])}</textarea>
    <div class="acts"><button class="s" data-copy="${key}${id}">Copier</button><button class="s" data-print="${key}${id}" data-what="${what}">Mettre en page / PDF</button><button class="s" data-dl="${key}${id}" data-what="${what}" data-r="${id}">Télécharger .doc</button></div></div>`;
  return `<div class="out">${box('CV', 'cv', 'CV adapté, lisible par les ATS')}${box('Lettre', 'lm', 'Lettre de motivation')}</div>
    <div class="acts"><button class="p" data-track="${id}">Ajouter au suivi comme « Envoyée »</button><span class="hint">Relis avant d'envoyer, tout est modifiable.</span></div>`;
}

/* ---------- Onglets et profil ---------- */
document.querySelectorAll('#tabs button').forEach((b) => b.addEventListener('click', () => {
  document.querySelectorAll('#tabs button').forEach((x) => x.classList.toggle('on', x === b));
  document.querySelectorAll('section').forEach((s) => s.classList.toggle('on', s.id === b.dataset.t));
  if (b.dataset.t === 'track') renderTrack();
}));
const FIELDS = ['name', 'mail', 'tel', 'city', 'web', 'key'];
function fillProfile() {
  for (const f of FIELDS) $('c_' + f).value = common[f] || '';
  const p = prof(); $('p_head').value = p.head; $('p_edu').value = p.edu; $('p_base').value = p.base;
  $('ptitle').textContent = kind === 'stage' ? 'Profil stage' : 'Profil alternance';
  $('kind').value = kind;
  $('q').value = kind === 'stage' ? 'stage assistant de gestion' : 'alternance assistant de gestion PME';
  renderLinks();
}
$('kind').addEventListener('change', () => { kind = $('kind').value; store.set('cand_kind', kind); fillProfile(); });
$('saveprofile').addEventListener('click', () => {
  for (const f of FIELDS) common[f] = $('c_' + f).value.trim();
  store.set('cand_common', common);
  store.set('cand_prof_' + kind, { head: $('p_head').value.trim(), edu: $('p_edu').value.trim(), base: $('p_base').value });
  $('saved').textContent = 'Enregistré dans ce navigateur.'; setTimeout(() => ($('saved').textContent = ''), 2500);
});
$('resetprofile').addEventListener('click', () => {
  try { localStorage.removeItem('cand_prof_' + kind); } catch (e) { /* rien */ }
  fillProfile(); $('saved').textContent = "Profil d'origine rétabli.";
});

/* ---------- Recherche ---------- */
function renderLinks() {
  const q = encodeURIComponent($('q').value.trim()); const l = encodeURIComponent($('loc').value.trim());
  const sites = [
    ['La bonne alternance', 'https://labonnealternance.apprentissage.beta.gouv.fr/'],
    ['France Travail', `https://candidat.francetravail.fr/offres/recherche?motsCles=${q}`],
    ['Indeed', `https://fr.indeed.com/jobs?q=${q}&l=${l}`],
    ['HelloWork', `https://www.hellowork.com/fr-fr/emploi/recherche.html?k=${q}&l=${l}`],
    ['LinkedIn', `https://www.linkedin.com/jobs/search/?keywords=${q}&location=${l}`],
    ['Welcome to the Jungle', `https://www.welcometothejungle.com/fr/jobs?query=${q}`],
    ['1jeune1solution', 'https://www.1jeune1solution.gouv.fr/stages'],
    ['JobTeaser', 'https://www.jobteaser.com/fr/job-offers'],
    ['Google Emploi', `https://www.google.com/search?q=${q}+${l}&ibp=htl;jobs`],
  ];
  $('sitelinks').innerHTML = sites.map(([n, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(n)}</a>`).join('');
}
['q', 'loc'].forEach((i) => $(i).addEventListener('input', renderLinks));

/* ---------- Une offre ---------- */
let one = null;
$('analyse').addEventListener('click', () => {
  const t = $('offer').value;
  $('result').hidden = false;
  if (t.trim().length < 40) { $('status').textContent = "Colle le texte complet de l'offre."; return; }
  one = analyseOffer(t, prof());
  if (!$('job').value) $('job').value = guessJob(t);
  $('status').textContent = ''; $('oneout').innerHTML = '';
  $('have').innerHTML = one.have.length ? one.have.map((k) => `<span class="tag">${esc(k.label)}</span>`).join('') : '<span class="hint">Rien de détecté. Vérifie que le texte est complet.</span>';
  $('miss').innerHTML = one.miss.length ? one.miss.map((k, i) => `<span class="tag miss"><label><input type="checkbox" data-i="${i}">${esc(k.label)}</label></span>`).join('') : '<span class="hint">Aucun manque détecté.</span>';
  $('miss').querySelectorAll('input').forEach((c) => c.addEventListener('change', () => { c.checked ? one.extra.add(+c.dataset.i) : one.extra.delete(+c.dataset.i); showScore(); }));
  showScore();
});
function showScore() {
  const pct = scoreOf(one); one.pct = pct;
  $('pct').textContent = pct + '%'; $('barfill').style.width = pct + '%';
  $('scoretxt').textContent = `${one.have.length + one.extra.size} mots-clés couverts sur ${one.have.length + one.miss.length} repérés dans l'offre.`;
}
$('gen').addEventListener('click', async () => {
  if (!one) return;
  const meta = { co: $('co').value.trim(), job: $('job').value.trim(), url: $('url').value.trim(), a: one, k: kind, offer: $('offer').value, pct: one.pct };
  $('gen').disabled = true; $('status').textContent = 'Génération en cours...';
  try {
    const res = $('mode').value === 'ia' ? await genAI(meta) : genLocal(meta);
    $('oneout').innerHTML = outputHTML(res, meta); $('status').textContent = '';
  } catch (e) { $('status').textContent = e.message; } finally { $('gen').disabled = false; }
});

/* ---------- Plusieurs offres ---------- */
$('bgo').addEventListener('click', async () => {
  const blocks = $('batchin').value.split(/^\s*---\s*$/m).map((b) => b.trim()).filter((b) => b.length > 40);
  if (!blocks.length) { $('bstatus').textContent = 'Colle au moins une offre complète.'; return; }
  $('bgo').disabled = true; $('bout').innerHTML = '';
  const items = blocks.map((b) => {
    const first = b.split('\n')[0]; let co = '', job = '', url = '', offer = b;
    if (first.includes('|')) { [co = '', job = '', url = ''] = first.split('|').map((s) => s.trim()); offer = b.slice(first.length).trim(); }
    const a = analyseOffer(offer, prof());
    return { co, job: job || guessJob(offer), url, offer, a, pct: scoreOf(a), k: kind };
  }).sort((x, y) => y.pct - x.pct);
  let html = '';
  for (let i = 0; i < items.length; i++) {
    const it = items[i]; $('bstatus').textContent = `Préparation ${i + 1} sur ${items.length}...`;
    let body;
    try { body = outputHTML($('bmode').value === 'ia' ? await genAI(it) : genLocal(it), it); } catch (e) { body = `<p class="hint">${esc(e.message)}</p>`; }
    html += `<div class="card"><h3>${esc(it.co || 'Entreprise non précisée')}, ${esc(it.job || 'poste non précisé')} <span>${it.pct}%</span></h3>
      <p class="hint">Couvert : ${esc(it.a.have.map((k) => k.label).join(', ') || 'rien')}. Manquant : ${esc(it.a.miss.map((k) => k.label).join(', ') || 'rien')}.</p>
      <details><summary>Voir le CV et la lettre</summary>${body}</details></div>`;
    $('bout').innerHTML = html;
  }
  $('bstatus').textContent = `${items.length} candidature${items.length > 1 ? 's' : ''} prête${items.length > 1 ? 's' : ''}, triée${items.length > 1 ? 's' : ''} par score.`;
  $('bgo').disabled = false;
});

/* ---------- Mise en page, copie, téléchargement, suivi ---------- */
const strong = (l) => { const m = l.match(/^([^:]{2,30}) : (.*)$/); return m ? `<b>${esc(m[1])} :</b> ${esc(m[2])}` : esc(l); };
function pageHTML(text, what) {
  let out = '', inList = false;
  const close = () => { if (inList) { out += '</ul>'; inList = false; } };
  text.split('\n').forEach((raw, i) => {
    const l = raw.trim();
    if (!l) { close(); return; }
    if (what === 'CV' && i === 0) { out += `<h1>${esc(l)}</h1>`; return; }
    if (what === 'CV' && i <= 3) { out += `<p class="sub">${esc(l)}</p>`; return; }
    if (/^[A-ZÉÈÊÀÂÎÔÛÇ'’ ]{5,}$/.test(l)) { close(); out += `<h2>${esc(l)}</h2>`; return; }
    if (l.startsWith('- ')) { if (!inList) { out += '<ul>'; inList = true; } out += `<li>${strong(l.slice(2))}</li>`; return; }
    close(); out += `<p${what === 'CV' && /,.*\d{4}$/.test(l) ? ' class="job"' : ''}>${what === 'CV' ? strong(l) : esc(l)}</p>`;
  });
  close();
  return `<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>${what} ${esc(common.name)}</title><style>
    @page{size:A4;margin:14mm 16mm}body{font:10.5pt/1.45 Calibri,Carlito,Arial,sans-serif;color:#1a1a1a;max-width:800px;margin:24px auto;padding:0 16px}
    h1{font-size:22pt;color:#1f3864;text-align:center;margin:0 0 2px}.sub{text-align:center;color:#555;margin:0}
    h2{font-size:11.5pt;color:#1f3864;border-bottom:1.5px solid #1f3864;margin:14px 0 6px;padding-bottom:2px}
    p{margin:0 0 6px}.job{font-weight:700;margin-top:8px}ul{margin:2px 0 6px 18px;padding:0}li{margin:1px 0}
    @media print{body{margin:0;padding:0}}</style></head><body>${out}</body></html>`;
}
document.addEventListener('click', (e) => {
  const t = e.target.closest('button'); if (!t) return;
  if (t.dataset.copy) {
    const ta = $(t.dataset.copy);
    const done = (msg) => { t.textContent = msg; setTimeout(() => (t.textContent = 'Copier'), 2000); };
    if (navigator.clipboard) navigator.clipboard.writeText(ta.value).then(() => done('Copié'), () => { ta.select(); done('Fais Ctrl+C'); });
    else { ta.select(); done('Fais Ctrl+C'); }
  }
  if (t.dataset.print) {
    const w = window.open('', '_blank');
    if (!w) { t.textContent = 'Autorise les pop-up'; return; }
    w.document.write(pageHTML($(t.dataset.print).value, t.dataset.what)); w.document.close(); w.focus(); setTimeout(() => w.print(), 300);
  }
  if (t.dataset.dl) {
    const m = RESULTS[t.dataset.r] || {};
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([pageHTML($(t.dataset.dl).value, t.dataset.what)], { type: 'application/msword' }));
    a.download = `${t.dataset.what}_${common.name.replace(/\s+/g, '_')}_${(m.co || 'candidature').replace(/[^\w-]+/g, '_')}.doc`; a.click();
  }
  if (t.dataset.track) {
    const m = RESULTS[t.dataset.track]; const list = store.get('cand_track', []); const d = today();
    list.unshift({ id: Date.now(), date: d, kind: m.k, co: m.co, job: m.job, url: m.url, score: m.pct || 0, status: 'Envoyée', relance: addDays(d, 7) });
    store.set('cand_track', list); t.textContent = 'Ajoutée au suivi'; t.disabled = true;
  }
});

/* ---------- Suivi ---------- */
const STATUS = ['Envoyée', 'Relancée', 'Entretien', 'Refus', 'Offre', 'Sans réponse'];
function renderTrack() {
  const list = store.get('cand_track', []); const d = today();
  $('emptytrack').hidden = list.length > 0;
  $('rows').innerHTML = list.map((c) => {
    const due = c.status === 'Envoyée' && c.relance && c.relance <= d;
    const link = /^https?:\/\//.test(c.url || '') ? `<a href="${esc(c.url)}" target="_blank" rel="noopener">${esc(c.co || 'Offre')}</a>` : esc(c.co);
    return `<tr data-id="${c.id}" class="${due ? 'due' : ''}">
    <td>${esc(c.date)}</td><td>${c.kind === 'alternance' ? 'Alternance' : 'Stage'}</td><td>${link}</td>
    <td>${esc(c.job)}</td><td>${esc(c.score)}%</td>
    <td><select data-f="status">${STATUS.map((s) => `<option${s === c.status ? ' selected' : ''}>${s}</option>`).join('')}</select></td>
    <td><input type="date" data-f="relance" value="${esc(c.relance)}"></td>
    <td><button class="s" data-rel="1">Mail de relance</button> <button class="s" data-del="1">Supprimer</button></td></tr>`;
  }).join('');
}
$('rows').addEventListener('change', (e) => {
  const id = +e.target.closest('tr').dataset.id; const list = store.get('cand_track', []);
  const c = list.find((x) => x.id === id); if (c) { c[e.target.dataset.f] = e.target.value; store.set('cand_track', list); renderTrack(); }
});
$('rows').addEventListener('click', (e) => {
  const tr = e.target.closest('tr'); if (!tr) return; const id = +tr.dataset.id;
  if (e.target.dataset.del) { store.set('cand_track', store.get('cand_track', []).filter((x) => x.id !== id)); renderTrack(); }
  if (e.target.dataset.rel) {
    const c = store.get('cand_track', []).find((x) => x.id === id); if (!c) return;
    const [y, m, dd] = c.date.split('-');
    const what = c.kind === 'alternance' ? "l'alternance" : 'le stage';
    $('relancetxt').value = `Objet : suivi de ma candidature, ${c.job || (c.kind === 'alternance' ? 'alternance' : 'stage')}\n\nMadame, Monsieur,\n\nJe vous ai adressé le ${dd}/${m}/${y} ma candidature ${c.job ? 'au poste « ' + c.job + ' »' : 'pour ' + what}${c.co ? ' chez ' + c.co : ''}. Ce poste m'intéresse toujours et je voulais savoir où en était votre recrutement.\n\nJe reste disponible pour un échange, par téléphone ou en visio, à votre convenance.\n\nCordialement,\n${common.name}${common.tel ? '\n' + common.tel : ''}${common.mail ? '\n' + common.mail : ''}`;
    $('relancebox').hidden = false; $('relancetxt').focus();
  }
});
$('csv').addEventListener('click', () => {
  const rows = [['Date', 'Type', 'Entreprise', 'Poste', 'Lien', 'Score', 'Statut', 'Relance'], ...store.get('cand_track', []).map((c) => [c.date, c.kind, c.co, c.job, c.url, c.score, c.status, c.relance])];
  const csv = rows.map((r) => r.map((v) => '"' + String(v ?? '').replace(/"/g, '""') + '"').join(';')).join('\n');
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['﻿' + csv], { type: 'text/csv' })); a.download = 'suivi_candidatures.csv'; a.click();
});

fillProfile();
}
