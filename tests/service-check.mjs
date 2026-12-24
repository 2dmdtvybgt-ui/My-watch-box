// Daily check of the lookup service (.github/workflows/service-check.yml): is it alive, does it fail, is the prepaid Gemini credit being used up?
// Reads only the service's plain address (no lookup, costs nothing). When something is wrong the run fails and GitHub e-mails the owner,
// so what he reads is in Slovak.
// node tests/service-check.mjs [address]
const URL_ = process.argv[2] || 'https://watchbox-specs.dapacut.workers.dev/';
const MANY = 30, wrong = []; // lookups a day: 40 is the limit for everybody together
let s = null, why = '';
for (let i = 0; i < 3 && !s; i++) { // a short outage isn't worth an e-mail
  if (i) await new Promise(r => setTimeout(r, +(process.env.WAIT || 20000)));
  try { const r = await fetch(URL_, { signal: AbortSignal.timeout(15000) }), t = await r.text(); if (!r.ok) throw new Error('answer ' + r.status); s = JSON.parse(t); if (!s.ok) throw new Error('ok is missing'); } catch (e) { why = e.message; s = null; }
}
if (!s) wrong.push(`Vyhľadávanie údajov o hodinkách neodpovedá (${why}). Hodinky sa dajú vyplniť ručne.`);
else {
  if (!s.key) wrong.push('V Cloudflare chýba kľúč od Googlu (GEMINI_KEY), vyhľadávanie nefunguje.');
  if (!s.cache) wrong.push('V Cloudflare chýba pamäť vyhľadávania (CACHE): denné limity sú slabšie a rovnaké hodinky sa platia znova.');
  if (!s.today || !s.yesterday) wrong.push('Služba nehlási, koľko vyhľadaní prebehlo.');
  const morning = +(process.env.HOUR || new Date().getUTCHours()) < 12; // yesterday is told once, in the morning
  for (const [name, d] of Object.entries({ Dnes: s.today || {}, ...(morning ? { Včera: s.yesterday || {} } : {}) })) {
    if (d.lookups >= MANY) wrong.push(`${name} sa použilo ${d.lookups} zo ${s.limit} platených vyhľadaní. Ak si to nebol ty, niekto iný míňa tvoj kredit v Googli.`);
    if (d.failed >= 3 && d.failed > d.lookups / 2) wrong.push(`${name} sa nepodarilo ${d.failed} z ${d.lookups} vyhľadaní. Pozri, či ostal kredit: Google AI Studio → Billing → Available credits. Dôvody sú v Cloudflare: Workers → watchbox-specs → Logs.`);
  }
  console.log(`${s.app}: dnes ${s.today?.lookups} vyhľadaní (${s.today?.failed} nepodarených), včera ${s.yesterday?.lookups} (${s.yesterday?.failed} nepodarených), limit ${s.limit} denne`);
}
for (const w of wrong) console.log((process.env.GITHUB_ACTIONS ? '::error::' : 'CHYBA: ') + w);
if (!wrong.length) console.log('Všetko je v poriadku.');
process.exitCode = wrong.length ? 1 : 0;
