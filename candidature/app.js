'use strict';
const $ = (id) => document.getElementById(id);
const store = {
  get: (k, d) => { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
  set: (k, v) => localStorage.setItem(k, JSON.stringify(v)),
};

/* ---------- Profil par défaut (ce que tu as vraiment fait) ---------- */
const DEFAULT_PROFILE = {
  name: 'Aliou Tidiane Diop',
  mail: '', tel: '',
  city: 'Sucy-en-Brie (94), mobile en Île-de-France (75/91/92/93/94/95)',
  edu: "BTS Gestion de la PME (GPME), 2e année, 2025-2027, SKALE Collaborative Business School, Antony (92). Rythme : 2 jours école, 3 jours entreprise.",
  base: `EXPÉRIENCES
Assistant gestionnaire d'appels d'offres (alternance), NGE Bâtiment (groupe NGE), depuis oct. 2026
- Constitution des dossiers de candidature aux marchés publics (DC1, DC2) après décision go / no go de la direction du développement
- Création et structuration des dossiers de réponse, suivi des pièces à fournir et des délais
- Consolidation et mise en forme des références des co-traitants
- Tableaux de suivi Excel et supports PowerPoint pour les réponses aux appels d'offres
- Participation à la candidature d'un projet hospitalier public en Île-de-France

Assistant de gestion (stage), Hetep-Iaout Services (HIS), La Courneuve (93), avr. à mai 2026
- Facturation : traitement d'environ 17 factures clients et fournisseurs par semaine sur Pennylane, suivi des règlements et relances
- Gestion RH : mise à jour et suivi de 169 dossiers salariés sur une base Excel, collecte des éléments variables de paie
- Trésorerie : rapprochements bancaires et suivi des flux de paiement via Qonto
- ERP : saisie, classement et mise à jour des données sur Odoo

Assistant de direction (stage), MJM Post Prod, Boulogne-Billancourt (92), janv. à mars 2026
- Support direction : gestion des agendas de 7 collaborateurs, rédaction de courriers et comptes rendus, préparation des dossiers de réunion
- Standard et accueil : traitement d'environ 13 appels et courriers par semaine, filtrage et qualification des communications
- Administration : classement, archivage numérique et liaison entre les services

Conseiller client et commercial, Jumia Sénégal, Thiès (Sénégal), sept. 2024 à mars 2025
- Relation client : traitement des commandes et suivi commercial multicanal (téléphone, chat, e-mail)
- Fidélisation : gestion des litiges et amélioration de la satisfaction client

COMPÉTENCES
Outils de gestion : Odoo (ERP), Pennylane, Qonto
Bureautique : Pack Office (Word, Excel, PowerPoint), Google Workspace
Digital : HTML, CSS, JavaScript, WordPress
Langues : français (langue maternelle), anglais (notions, A1-A2)
Qualités : rigueur, polyvalence, organisation, sens du service, esprit d'équipe`,
  key: '',
};

/* ---------- Dictionnaire de mots-clés (variantes sans accents) ---------- */
const KW = [
  ['Facturation', ['facturation', 'facture', 'factures', 'facturer']],
  ['Devis', ['devis']],
  ['Suivi des règlements et relances', ['relance', 'relances', 'recouvrement', 'reglement', 'reglements', 'impayes']],
  ['Rapprochement bancaire', ['rapprochement bancaire', 'rapprochements bancaires', 'rapprochement']],
  ['Trésorerie', ['tresorerie']],
  ['Comptabilité', ['comptabilite', 'comptable', 'ecritures', 'saisie comptable']],
  ['Justificatifs et pièces comptables', ['justificatif', 'justificatifs', 'pieces comptables', 'notes de frais']],
  ['Odoo', ['odoo']],
  ['Pennylane', ['pennylane']],
  ['Paie', ['paie', 'elements variables', 'variables de paie']],
  ['Google Workspace', ['google workspace', 'google sheets', 'google docs']],
  ['Qonto', ['qonto']],
  ['ERP', ['erp', 'sage', 'ebp', 'cegid', 'dolibarr']],
  ['Excel', ['excel', 'tableur', 'tcd', 'tableaux croises']],
  ['Pack Office', ['pack office', 'office 365', 'word', 'powerpoint', 'outlook']],
  ['Tableaux de bord et reporting', ['tableau de bord', 'tableaux de bord', 'reporting', 'indicateurs', 'kpi']],
  ['CRM', ['crm', 'hubspot', 'salesforce']],
  ['Suivi clients et prospects', ['prospects', 'prospection', 'portefeuille clients', 'relation client', 'relations clients', 'suivi client', 'suivi clients']],
  ['Relation fournisseurs', ['fournisseur', 'fournisseurs', 'achats', 'commandes']],
  ['Accueil téléphonique', ['accueil', 'standard', 'telephone', 'telephonique', 'appels']],
  ['Gestion d\'agendas', ['agenda', 'agendas', 'planning', 'rendez-vous', 'planification']],
  ['Courrier et mails', ['courrier', 'courriers', 'mails', 'e-mails', 'emails', 'correspondance']],
  ['Rédaction', ['redaction', 'rediger', 'comptes rendus', 'compte rendu', 'notes internes']],
  ['Archivage', ['archivage', 'classement', 'archiver', 'gestion documentaire']],
  ['Gestion administrative', ['gestion administrative', 'administratif', 'administrative', 'secretariat', 'assistanat', 'assistant', 'assistante']],
  ['Ressources humaines', ['ressources humaines', 'rh', 'personnel', 'absences', 'conges', 'recrutement', 'paie', 'onboarding']],
  ['Communication interne', ['communication interne', 'communication']],
  ['Coordination d\'équipes', ['coordination', 'coordonner', 'equipes', 'transverse', 'interlocuteurs']],
  ['Procédures et conformité', ['procedure', 'procedures', 'conformite', 'rgpd', 'confidentialite', 'controle interne']],
  ['Rigueur', ['rigueur', 'rigoureux', 'rigoureuse', 'organisation', 'organise', 'organisee', 'methodique']],
  ['Autonomie', ['autonomie', 'autonome', 'initiative']],
  ['Polyvalence', ['polyvalence', 'polyvalent', 'polyvalente']],
  ['Esprit d\'équipe', ['esprit d\'equipe', 'travail en equipe', 'collaboratif']],
  ['Anglais', ['anglais', 'english']],
  ['Appels d\'offres et marchés publics', ['appel d\'offres', 'appels d\'offres', 'marches publics', 'marche public', 'dc1', 'dc2', 'dce', 'candidature']],
  ['PowerPoint', ['powerpoint']],
  ['Gestion de projet', ['gestion de projet', 'chef de projet', 'suivi de projet', 'pilotage']],
];

const norm = (s) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’‘]/g, "'");
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const countHits = (text, variants) => {
  let n = 0;
  for (const v of variants) n += (text.match(new RegExp('(^|[^a-z0-9])' + esc(v) + '($|[^a-z0-9])', 'g')) || []).length;
  return n;
};

/* ---------- Onglets ---------- */
document.querySelectorAll('#tabs button').forEach((b) => b.addEventListener('click', () => {
  document.querySelectorAll('#tabs button').forEach((x) => x.classList.toggle('on', x === b));
  document.querySelectorAll('section').forEach((s) => s.classList.toggle('on', s.id === b.dataset.t));
  if (b.dataset.t === 'track') renderTrack();
}));

/* ---------- Profil ---------- */
function loadProfile() {
  const p = Object.assign({}, DEFAULT_PROFILE, store.get('cand_profile', {}));
  $('p_name').value = p.name; $('p_mail').value = p.mail; $('p_tel').value = p.tel;
  $('p_city').value = p.city; $('p_edu').value = p.edu; $('p_base').value = p.base; $('p_key').value = p.key;
}
function getProfile() {
  return { name: $('p_name').value.trim(), mail: $('p_mail').value.trim(), tel: $('p_tel').value.trim(),
    city: $('p_city').value.trim(), edu: $('p_edu').value.trim(), base: $('p_base').value, key: $('p_key').value.trim() };
}
$('saveprofile').addEventListener('click', () => {
  store.set('cand_profile', getProfile());
  $('saved').textContent = 'Enregistré dans ce navigateur.';
  setTimeout(() => ($('saved').textContent = ''), 2500);
});

/* ---------- Recherche d'offres ---------- */
function renderLinks() {
  const q = encodeURIComponent($('q').value.trim());
  const l = encodeURIComponent($('loc').value.trim());
  const sites = [
    ['La bonne alternance', 'https://labonnealternance.apprentissage.beta.gouv.fr/'],
    ['France Travail', `https://candidat.francetravail.fr/offres/recherche?motsCles=${q}`],
    ['Indeed', `https://fr.indeed.com/jobs?q=${q}&l=${l}`],
    ['LinkedIn', `https://www.linkedin.com/jobs/search/?keywords=${q}&location=${l}`],
    ['Welcome to the Jungle', `https://www.welcometothejungle.com/fr/jobs?query=${q}`],
    ['1jeune1solution', 'https://www.1jeune1solution.gouv.fr/apprentissage'],
    ['JobTeaser', 'https://www.jobteaser.com/fr/job-offers'],
    ['Google Emploi', `https://www.google.com/search?q=${q}+${l}&ibp=htl;jobs`],
  ];
  $('sitelinks').innerHTML = sites.map(([n, u]) => `<a href="${u}" target="_blank" rel="noopener">${n}</a>`).join('');
}
['q', 'loc'].forEach((i) => $(i).addEventListener('input', renderLinks));

/* ---------- Analyse ---------- */
let analysis = null;
function analyse() {
  const offer = norm($('offer').value);
  if (offer.length < 40) { alert('Colle le texte complet de l\'offre.'); return; }
  const profile = norm(getProfile().base + ' ' + getProfile().edu);
  const have = [], miss = [];
  for (const [label, variants] of KW) {
    const hits = countHits(offer, variants);
    if (!hits) continue;
    const w = hits >= 2 ? 2 : 1;
    (countHits(profile, variants) ? have : miss).push({ label, variants, w });
  }
  analysis = { have, miss, extra: new Set() };
  $('result').style.display = 'block';
  $('have').innerHTML = have.length ? have.map((k) => `<span class="tag">${k.label}</span>`).join('') : '<span class="hint">Rien de détecté. Vérifie que le texte de l\'offre est complet.</span>';
  $('miss').innerHTML = miss.length ? miss.map((k, i) => `<span class="tag miss"><label><input type="checkbox" data-i="${i}">${k.label}</label></span>`).join('') : '<span class="hint">Aucun manque détecté.</span>';
  $('miss').querySelectorAll('input').forEach((c) => c.addEventListener('change', () => {
    c.checked ? analysis.extra.add(+c.dataset.i) : analysis.extra.delete(+c.dataset.i);
    updateScore();
  }));
  updateScore();
  $('out').style.display = 'none'; $('after').style.display = 'none';
  const j = $('job');
  if (!j.value) { const m = $('offer').value.match(/(assistant[^\n.,(]{0,50}|gestionnaire[^\n.,(]{0,50}|secr[eé]taire[^\n.,(]{0,50})/i); if (m) j.value = m[0].trim(); }
}
function updateScore() {
  const a = analysis;
  const tot = [...a.have, ...a.miss].reduce((s, k) => s + k.w, 0);
  const got = a.have.reduce((s, k) => s + k.w, 0) + [...a.extra].reduce((s, i) => s + a.miss[i].w, 0);
  const pct = tot ? Math.round((got / tot) * 100) : 0;
  a.pct = pct;
  $('pct').textContent = pct + '%';
  $('barfill').style.width = pct + '%';
  $('scoretxt').textContent = `${a.have.length + a.extra.size} mots-clés couverts sur ${a.have.length + a.miss.length} détectés dans l'offre.`;
}
$('analyse').addEventListener('click', analyse);

/* ---------- Génération sans IA ---------- */
function parseBase(base) {
  const exps = []; let cur = null; let section = '';
  const skills = [];
  for (const raw of base.split('\n')) {
    const line = raw.trim();
    if (!line) continue;
    if (/^EXP[ÉE]RIENCES?$/i.test(line)) { section = 'exp'; continue; }
    if (/^COMP[ÉE]TENCES?$/i.test(line)) { section = 'skills'; continue; }
    if (section === 'exp') {
      if (line.startsWith('- ')) cur && cur.bullets.push(line.slice(2));
      else { cur = { title: line, bullets: [] }; exps.push(cur); }
    } else skills.push(line);
  }
  return { exps, skills };
}
const relevance = (text, kws) => { const t = norm(text); return kws.reduce((s, k) => s + (countHits(t, k.variants) ? k.w : 0), 0); };

function generateLocal(co, job) {
  const p = getProfile(); const { exps, skills } = parseBase(p.base);
  const a = analysis;
  const covered = [...a.have, ...[...a.extra].map((i) => a.miss[i])];
  const top = covered.slice().sort((x, y) => y.w - x.w).map((k) => k.label);
  const contact = [p.city, p.tel, p.mail].filter(Boolean).join(' | ');
  const bulletsFor = (e) => e.bullets.map((b) => ({ b, r: relevance(b, covered) })).sort((x, y) => y.r - x.r).slice(0, 5);

  let cv = `${p.name.toUpperCase()}\n${contact}\n\nRecherche d'alternance : ${job || 'Assistant de gestion'}\n\n`;
  cv += `PROFIL\nEn BTS Gestion de la PME en alternance. ${top.length ? 'Expérience pratique en ' + top.slice(0, 3).join(', ').toLowerCase() + '. ' : ''}Je sais comment tourne l'administratif d'une petite structure et je veux y être utile dès la première semaine.\n\n`;
  cv += `COMPÉTENCES CLÉS\n${(top.length ? top : skills.slice(0, 6)).join(', ')}\n\n`;
  cv += 'EXPÉRIENCES\n';
  for (const e of exps) cv += `${e.title}\n${bulletsFor(e).map((x) => '- ' + x.b).join('\n')}\n\n`;
  cv += `FORMATION\n${p.edu}\n\n`;
  const tools = KW.filter(([l]) => ['Odoo', 'Pennylane', 'Qonto', 'Excel', 'Pack Office', 'Google Workspace', 'CRM'].includes(l) && countHits(norm(p.base), KW.find((k) => k[0] === l)[1])).map(([l]) => l);
  if (tools.length) cv += `OUTILS\n${tools.join(', ')}\n`;

  const best = exps.map((e) => ({ e, items: bulletsFor(e).filter((x) => x.r > 0).slice(0, 3) })).filter((x) => x.items.length).sort((x, y) => y.items.reduce((s, i) => s + i.r, 0) - x.items.reduce((s, i) => s + i.r, 0));
  const company = co || 'votre entreprise';
  let lm = `${p.name}\n${contact}\n\nObjet : candidature en alternance, ${job || 'assistant de gestion'}\n\nMadame, Monsieur,\n\n`;
  lm += `Je prépare un BTS Gestion de la PME en alternance et votre offre « ${job || 'assistant de gestion'} » chez ${company} correspond à ce que je cherche${top.length ? ' : ' + top.slice(0, 3).join(', ').toLowerCase() : ''}.\n\n`;
  if (best.length) {
    lm += 'Mes expériences m\'ont déjà mis dans le concret. ';
    lm += best.slice(0, 2).map((x) => `${x.e.title.split(',')[1] ? 'Chez' + x.e.title.split(',')[1].replace(/\s*\(.*\)/, '') : 'Pendant cette expérience'}, j'ai notamment travaillé sur : ${x.items.map((i) => i.b.charAt(0).toLowerCase() + i.b.slice(1)).join(' ; ')}.`).join(' ');
    lm += '\n\n';
  }
  lm += `Je travaille avec rigueur, je vérifie ce que je fais et je signale ce qui bloque. Le rythme de deux jours en école et trois jours en entreprise me permet d'apprendre en situation réelle et d'être utile à votre équipe dès le début.\n\n`;
  lm += `Je reste disponible pour vous présenter mon parcours lors d'un échange. Merci de l'attention portée à ma candidature.\n\nCordialement,\n${p.name}`;
  return { cv: cv.trim(), lm };
}

/* ---------- Génération avec Claude ---------- */
async function generateAI(co, job) {
  const p = getProfile();
  if (!p.key) throw new Error('Ajoute ta clé API dans « Mon profil », ou choisis le mode sans IA.');
  const a = analysis;
  const extras = [...a.extra].map((i) => a.miss[i].label);
  const system = `Tu rédiges des candidatures en français pour un candidat en alternance. Règles strictes :
1. Tu n'inventes RIEN. Tu t'appuies uniquement sur le profil fourni et sur les compétences supplémentaires que le candidat a confirmées.
2. Tu reprends le vocabulaire exact de l'offre quand le candidat a la compétence, pour passer les filtres ATS.
3. CV en texte simple, une seule colonne, titres en majuscules (PROFIL, COMPÉTENCES CLÉS, EXPÉRIENCES, FORMATION, OUTILS), puces avec « - », pas de tableau ni de symbole spécial. Ordonne les puces par pertinence pour l'offre. Tiens sur une page.
4. Lettre de 200 à 260 mots, trois paragraphes, ton direct et naturel, phrases courtes et variées, concrète, avec un exemple chiffré ou précis tiré du profil si possible. Aucun tiret long, aucun cliché du type « je me permets de », pas d'emojis.
5. Réponds exactement au format : une ligne =====CV=====, le CV, une ligne =====LETTRE=====, la lettre. Rien d'autre.`;
  const user = `PROFIL DU CANDIDAT
Nom : ${p.name}
Contact : ${[p.city, p.tel, p.mail].filter(Boolean).join(' | ')}
Formation : ${p.edu}
${p.base}

COMPÉTENCES SUPPLÉMENTAIRES CONFIRMÉES PAR LE CANDIDAT
${extras.length ? extras.join(', ') : 'aucune'}

OFFRE
Entreprise : ${co || 'non précisée'}
Poste : ${job || 'non précisé'}
${$('offer').value}`;
  const r = await fetch('https://api.anthropic.com/v1/messages', {
    method: 'POST',
    headers: { 'content-type': 'application/json', 'x-api-key': p.key, 'anthropic-version': '2023-06-01', 'anthropic-dangerous-direct-browser-access': 'true' },
    body: JSON.stringify({ model: 'claude-sonnet-5-5', max_tokens: 2500, system, messages: [{ role: 'user', content: user }] }),
  });
  if (!r.ok) throw new Error('Erreur API ' + r.status + ' : ' + (await r.text()).slice(0, 200));
  const data = await r.json();
  const text = (data.content || []).map((c) => c.text || '').join('');
  const m = text.match(/=====CV=====\s*([\s\S]*?)\s*=====LETTRE=====\s*([\s\S]*)/);
  if (!m) throw new Error('Réponse inattendue de l\'IA, réessaie.');
  return { cv: m[1].trim(), lm: m[2].trim() };
}

$('gen').addEventListener('click', async () => {
  if (!analysis) return;
  const co = $('co').value.trim(); const job = $('job').value.trim();
  const btn = $('gen'); btn.disabled = true; $('status').textContent = 'Génération en cours...';
  try {
    const res = $('mode').value === 'ia' ? await generateAI(co, job) : generateLocal(co, job);
    $('cv').value = res.cv; $('lm').value = res.lm;
    $('out').style.display = 'grid'; $('after').style.display = 'block'; $('status').textContent = '';
  } catch (e) {
    $('status').textContent = e.message;
  } finally { btn.disabled = false; }
});

/* ---------- Copier / télécharger / imprimer ---------- */
const fname = (kind) => `${kind === 'cv' ? 'CV' : 'Lettre'}_${($('co').value || 'candidature').replace(/[^\w-]+/g, '_')}`;
const html = (t) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;');
document.addEventListener('click', (e) => {
  const t = e.target;
  if (t.dataset.copy) { navigator.clipboard.writeText($(t.dataset.copy).value); t.textContent = 'Copié'; setTimeout(() => (t.textContent = 'Copier'), 1500); }
  if (t.dataset.dl) {
    const txt = $(t.dataset.dl).value; const isDoc = t.dataset.ext === 'doc';
    const body = isDoc ? `<html><meta charset="utf-8"><body style="font-family:Arial;font-size:11pt;white-space:pre-wrap">${html(txt)}</body></html>` : txt;
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([body], { type: isDoc ? 'application/msword' : 'text/plain;charset=utf-8' }));
    a.download = fname(t.dataset.dl) + '.' + t.dataset.ext; a.click();
  }
  if (t.dataset.print) {
    const w = window.open('', '_blank');
    w.document.write(`<html><head><meta charset="utf-8"><title>${fname(t.dataset.print)}</title><style>body{font:11pt/1.4 Arial,sans-serif;white-space:pre-wrap;margin:18mm}</style></head><body>${html($(t.dataset.print).value)}</body></html>`);
    w.document.close(); w.focus(); w.print();
  }
});

/* ---------- Suivi ---------- */
const STATUS = ['Envoyée', 'Relancée', 'Entretien', 'Refus', 'Offre'];
const addDays = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x.toISOString().slice(0, 10); };
$('addtrack').addEventListener('click', () => {
  const list = store.get('cand_track', []); const today = new Date().toISOString().slice(0, 10);
  list.unshift({ id: Date.now(), date: today, co: $('co').value, job: $('job').value, url: $('url').value, score: analysis ? analysis.pct : 0, status: 'Envoyée', relance: addDays(today, 7) });
  store.set('cand_track', list);
  $('addtrack').textContent = 'Ajoutée au suivi';
});
function renderTrack() {
  const list = store.get('cand_track', []);
  $('emptytrack').style.display = list.length ? 'none' : 'block';
  $('rows').innerHTML = list.map((c) => `<tr data-id="${c.id}">
    <td>${c.date}</td>
    <td>${c.url ? `<a href="${html(c.url)}" target="_blank" rel="noopener">${html(c.co || 'Offre')}</a>` : html(c.co)}</td>
    <td>${html(c.job)}</td><td>${c.score}%</td>
    <td><select data-f="status">${STATUS.map((s) => `<option${s === c.status ? ' selected' : ''}>${s}</option>`).join('')}</select></td>
    <td><input type="date" data-f="relance" value="${c.relance}"></td>
    <td><button class="s" data-del="1">Supprimer</button></td></tr>`).join('');
}
$('rows').addEventListener('change', (e) => {
  const id = +e.target.closest('tr').dataset.id; const list = store.get('cand_track', []);
  const c = list.find((x) => x.id === id); if (c) { c[e.target.dataset.f] = e.target.value; store.set('cand_track', list); }
});
$('rows').addEventListener('click', (e) => {
  if (!e.target.dataset.del) return;
  const id = +e.target.closest('tr').dataset.id;
  store.set('cand_track', store.get('cand_track', []).filter((x) => x.id !== id)); renderTrack();
});
$('csv').addEventListener('click', () => {
  const rows = [['Date', 'Entreprise', 'Poste', 'Lien', 'Score', 'Statut', 'Relance'], ...store.get('cand_track', []).map((c) => [c.date, c.co, c.job, c.url, c.score, c.status, c.relance])];
  const csv = rows.map((r) => r.map((v) => '"' + String(v ?? '').replace(/"/g, '""') + '"').join(';')).join('\n');
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['﻿' + csv], { type: 'text/csv' })); a.download = 'suivi_candidatures.csv'; a.click();
});

loadProfile(); renderLinks();
