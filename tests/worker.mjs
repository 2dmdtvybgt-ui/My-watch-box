// Test of the lookup service (worker/specs-worker.js) with made-up AI answers and pages: no internet, no key, nothing is paid.
// node tests/worker.mjs
const FILE = '../worker/specs-worker.js', ORIGIN = 'https://2dmdtvybgt-ui.github.io';
let failed = 0, passed = 0;
const ok = (name, good, info = '') => { good ? passed++ : failed++; if (!good) console.log('FAIL', name, info); };

/* ---------- a made-up Google and made-up web pages ---------- */
const WATCH = { rolex: ['Rolex', 'GMT-Master', '1675', '1575'], omega: ['Omega', 'Seamaster', '1675', '752'], seiko: ['Seiko', 'Alpinist', 'SPB121J1', '6R35'], other: ['Other', 'Watch', 'X', '999'] };
const spec = k => { const [brand, model, ref, caliber] = WATCH[k]; return { brand, model, ref, caliber, movement: 'Automatic', frequency: '21600', powerReserve: '70', jewels: '24', caseSize: '39.5', thickness: '13.2', lugWidth: '20',
  material: 'Stainless steel', crystal: 'Sapphire', waterResistance: '200', strap: 'Leather', origin: 'Japan', functions: ['Date'], baseMovement: caliber + ' base', accuracy: 'COSC', hacking: 'Yes', handWinding: 'Yes', certification: 'COSC',
  bezel: 'Steel bezel', caseBack: 'Solid', clasp: 'Folding clasp', produced: '1959-1980', styles: ['Field'], about: `The ${brand} ${model} is a classic watch with a long history.` }; };
const which = t => /rolex/i.test(t) ? 'rolex' : /omega/i.test(t) ? 'omega' : /seiko|spb121/i.test(t) ? 'seiko' : /1675/.test(t) ? 'rolex' : 'other';
const UNIT = { caseSize: 'mm diameter', thickness: 'mm thickness', lugWidth: 'mm lug width', waterResistance: 'm water resistance', powerReserve: 'hours power reserve', frequency: 'vph', jewels: 'jewels' };
const reply = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { 'content-type': 'application/json' } });
const pushes = []; let pushStatus = 201; // the made-up Apple
let aiCalls = 0, google = null; // google = an error answer instead of the made-up one
globalThis.fetch = async (u, o) => {
  u = String(u?.url || u);
  if (/v1beta\/models(\?|$)/.test(u)) return reply({ models: ['gemini-3.8-flash', 'gemini-3.5-flash', 'gemini-3.5-flash-lite', 'gemini-3.1-flash-lite'].map(n => ({ name: 'models/' + n, supportedGenerationMethods: ['generateContent'] })) });
  if (/generateContent/.test(u)) {
    aiCalls++; await new Promise(r => setTimeout(r, 3));
    if (google) return reply(google[1], google[0]);
    const parts = JSON.parse(o.body).contents[0].parts, text = parts.map(p => p.text || '').join(' '), photo = parts.some(p => p.inline_data);
    const about = (text.match(/Brand: [^\n]*\nModel: [^\n]*\nReference number: [^\n]*/) || text.match(/specifications of the (.+?) wristwatch/) || text.match(/reference number "[^"]+"/) || [''])[0];
    const k = photo ? 'seiko' : which(about), s = spec(k), id = { brand: s.brand, model: s.model, ref: s.ref, confidence: 'high' };
    const answer = photo ? { dialText: 'Seiko Alpinist', ...id, alternatives: [] } : { ...s, identity: id, urls: [`https://www.${k}.com/w`] };
    return reply({ candidates: [{ content: { parts: [{ text: JSON.stringify(answer) }] }, groundingMetadata: { groundingChunks: [{ web: { uri: `https://www.${k}.com/w`, title: k + '.com' } }] } }] });
  }
  if (/^https:\/\/(web\.push\.apple|fcm\.googleapis)\.com\//.test(u)) { pushes.push({ u, ...o }); return pushStatus ? new Response(pushStatus < 300 ? null : '{"reason":"Test"}', { status: pushStatus }) : Promise.reject(new Error('down')); }
  if (/ecb\.europa\.eu/.test(u)) return new Response(`<Cube time='2026-12-23'>` + 'USD JPY GBP CHF PLN SEK NOK DKK HUF RON TRY CZK'.split(' ').map(c => `<Cube currency='${c}' rate='2'/>`).join('') + '</Cube>');
  return new Response('<html><body>' + Object.entries(spec(which(u))).map(([a, v]) => `<p>${a}: ${v} ${UNIT[a] || ''}</p>`).join('') + '</body></html>', { headers: { 'content-type': 'text/html' } });
};
const logged = []; console.error = (...a) => logged.push(a.join(' '));

/* ---------- a fresh service with its own memory (kv: ok, get / put = broken, none) ---------- */
let worker, n = 0;
async function start(kv = 'ok') {
  worker = (await import(FILE + '?n=' + ++n)).default; const store = new Map(), meta = new Map();
  const CACHE = { get: async (k, t) => { if (kv === 'get') throw new Error('kv'); const v = store.get(k); return v == null ? null : t === 'json' ? JSON.parse(v) : v; }, put: async (k, v, o) => { if (kv === 'put') throw new Error('kv'); store.set(k, String(v)); meta.set(k, o?.metadata); }, delete: async k => { store.delete(k); meta.delete(k); },
    getWithMetadata: async (k, t) => ({ value: await CACHE.get(k, t), metadata: meta.get(k) ?? null }), list: async ({ prefix }) => ({ keys: [...store.keys()].filter(k => k.startsWith(prefix)).map(name => ({ name, metadata: meta.get(name) })) }) };
  return { GEMINI_KEY: 'k', store, ...(kv === 'none' ? {} : { CACHE }) };
}
const send = async (env, body, ip = '1.1.1.1', raw) => {
  const later = [], r = await worker.fetch(new Request('https://x/specs', { method: 'POST', headers: { Origin: ORIGIN, ...(ip ? { 'CF-Connecting-IP': ip } : {}) }, body: raw ?? JSON.stringify(body) }), env, { waitUntil: p => later.push(p) });
  await Promise.all(later); return { status: r.status, cors: r.headers.get('Access-Control-Allow-Origin'), ...await r.json() };
};
const open = (env, q = '') => worker.fetch(new Request('https://x/' + q, { headers: { 'CF-Connecting-IP': '9.9.9.9' } }), env, { waitUntil() {} });
const ALPINIST = { brand: 'Seiko', model: 'Alpinist', ref: 'SPB121J1' }, day = new Date().toISOString().slice(0, 10);
const nth = i => ({ brand: 'Seiko', model: 'M' + i, ref: 'R' + (1000 + i) });
const many = async (env, ip, count, from = 0) => { let good = 0; for (let i = 0; i < count; i++) if ((await send(env, nth(from + i), typeof ip === 'function' ? ip(i) : ip)).ok) good++; return good; };
const counters = env => [...env.store].filter(([k]) => k.startsWith('rl:'));

{ // plain addresses: only the status, never an AI call
  const env = await start(); aiCalls = 0;
  for (const q of ['', '?check', '?gtest&q=hello', '?try&brand=Seiko&model=Alpinist', '?find=garmin', '?link=https://a.b']) {
    const j = await (await open(env, q)).json(); ok('address ' + q, j.ok && Object.keys(j).join() === 'ok,app,key,cache,limit,today,yesterday' && j.limit === 40, JSON.stringify(j));
  }
  ok('no AI call from a plain address', aiCalls === 0);
  ok('time', Math.abs((await (await open(env, '?time')).json()).t - Date.now()) < 5000);
  const r = await (await open(env, '?rates')).json(); ok('exchange rates', r.ok && r.rates.CZK === 2 && r.date === '2026-12-23');
}
{ // calendar
  const env = await start(), ics = async (d, t = 'Service') => { const r = await open(env, `?ics&d=${d}&t=${encodeURIComponent(t)}`); return [r.status, await r.text()]; };
  const [s, a] = await ics('20261231', 'Service - Omega; Speedmaster, 1969');
  ok('calendar event', s === 200 && a.includes('DTSTART;VALUE=DATE:20261231') && a.includes('DTEND;VALUE=DATE:20270101'), a);
  ok('semicolon and comma in the title', a.includes('SUMMARY:Service - Omega\\; Speedmaster\\, 1969'), a.match(/SUMMARY.*/)?.[0]);
  const alarm = async b => (await (await open(env, `?ics&d=20270301&t=x${b}`)).text()).match(/TRIGGER:(.*)\r/)[1];
  ok('reminder at 9:00 the day before, for a warranty a month before', await alarm('') === '-PT15H' && await alarm('&b=1') === '-PT15H' && await alarm('&b=30') === '-P29DT15H', await alarm('&b=30'));
  ok('odd reminders', await alarm('&b=abc') === '-PT15H' && await alarm('&b=-5') === '-PT15H' && await alarm('&b=9999') === '-P59DT15H');
  for (const d of ['20261301', '20260230', '20260000', '2026', 'x']) ok('impossible day ' + d, (await ics(d))[0] === 400);
}
{ // broken requests get an answer the app can read
  const env = await start(); aiCalls = 0;
  for (const raw of ['null', '[]', '1', '"x"', '{', '']) { const j = await send(env, 0, '1.1.1.1', raw); ok('request ' + raw, j.status === 400 && !j.ok && j.cors === ORIGIN, JSON.stringify(j)); }
  ok('empty', (await send(env, {})).error === 'empty'); ok('bad link', (await send(env, { url: 'nonsense' })).error === 'bad_url'); ok('nothing asked, nothing paid', aiCalls === 0 && !counters(env).length);
  const r = await worker.fetch(new Request('https://x/specs', { method: 'POST', headers: { Origin: 'https://evil.example' }, body: '{}' }), env); ok('another page can’t use the service', r.status === 403);
}
{ // a lookup, the memory, switches from outside
  const env = await start(), a = await send(env, ALPINIST); ok('first lookup complete', a.ok && a.verified.length >= 8 && !a.cached, JSON.stringify(a).slice(0, 200));
  aiCalls = 0; const b = await send(env, { ...ALPINIST, noCache: true, debug: true, idWait: 9000 }); ok('second time from the memory, whatever else is asked', b.cached && aiCalls === 0 && !('debug' in b));
  let c = 0; for (let i = 0; i < 26; i++) if ((await send(env, ALPINIST)).cached) c++; ok('the memory is free and not counted', c === 26 && counters(env).every(([, v]) => v === '1'));
}
{ // two people at the same time don't get each other's watch
  let mixed = 0; for (let i = 0; i < 6; i++) { const env = await start(); const [a, b] = await Promise.all([send(env, { brand: 'Rolex', model: 'GMT-Master', ref: '1675' }, '2.2.2.' + i), send(env, ALPINIST, '3.3.3.' + i)]); if (a.data?.caliber !== '1575' || b.data?.caliber !== '6R35') mixed++; }
  ok('two lookups at the same time', mixed === 0, mixed);
}
{ // limits
  ok('one address: 20 a day', await many(await start(), '5.5.5.5', 60) === 20);
  ok('one IPv6 home: 20 a day', await many(await start(), i => `2a02:8308:1234:5678:${(i + 1).toString(16)}::1`, 60) === 20);
  ok('everybody together: 40 a day', await many(await start(), i => `2a02:8308:1234:${(i + 1).toString(16)}::1`, 60) === 40);
  ok('no address: still limited', await many(await start(), '', 25) === 20);
  let env = await start(); for (const ip of ['2a02:8308:0001:0002::1', '2a02:8308:1:2:0:0:0:99', '2A02:8308:1:2:ffff::']) await send(env, nth(1), ip); ok('one network written three ways = one counter', counters(env).length === 2);
  env = await start(); env.store.set(`rl:${day}:all`, '40'); aiCalls = 0; const r = [];
  for (const b of [nth(1), { url: 'https://www.seiko.com/w' }, { mode: 'photo', image: 'AAAA' }, { mode: 'ref', ref: 'SPB121J1' }]) r.push((await send(env, b)).error); ok('the day used up: nothing is paid any more', r.every(x => x === 'limit') && aiCalls === 0, r.join());
  for (const kv of ['get', 'put', 'none']) ok('broken memory (' + kv + '): 5 at most', await many(await start(kv), i => `4.4.${i}.4`, 30) <= 5);
  env = await start(); const x = await many(env, '4.4.4.4', 25), D = Date; globalThis.Date = class extends D { constructor(...a) { a.length ? super(...a) : super(D.now() + 864e5); } static now() { return D.now() + 864e5; } };
  const y = await many(env, '4.4.4.4', 25, 100); globalThis.Date = D; ok('next day the limit starts again', x === 20 && y === 20, [x, y].join());
}
{ // the memory knows brand + model + reference
  const env = await start(), rolex = await send(env, { brand: 'Rolex', model: 'GMT-Master', ref: '1675' }), omega = await send(env, { brand: 'Omega', model: 'Seamaster', ref: '1675' });
  ok('Rolex 1675 and Omega 1675', rolex.data.caliber === '1575' && omega.data.caliber === '752' && !omega.cached);
  const again = await send(env, { brand: 'rolex', model: 'gmt master', ref: '16.75' }); ok('written differently, the same watch', again.cached && again.data.caliber === '1575');
  await send(env, { brand: 'Rolex', model: 'GMT-Master', ref: 'SPB121J1' }, '6.6.6.6'); const v = await send(env, ALPINIST), w = await send(env, { mode: 'ref', ref: 'SPB121J1' });
  ok('somebody else’s wrong entry harms nobody', v.data.brand === 'Seiko' && w.data.brand === 'Seiko' && !v.cached && !w.cached);
  aiCalls = 0; ok('by reference from the memory', (await send(env, { mode: 'ref', ref: 'SPB121J1' })).cached && aiCalls === 0);
  const p = await send(env, { mode: 'photo', image: 'AAAA' }); ok('by photo from the memory', p.cached && p.identity?.brand === 'Seiko');
}
{ // what goes wrong: counted for the daily check, written to the log without the watch, the link or the address
  const env = await start(); logged.length = 0;
  google = [402, { error: { status: 'FAILED_PRECONDITION', message: 'Your credits for "Alpinist" are used up, see https://ai.studio' } }]; const a = await send(env, ALPINIST, '77.88.99.11'); google = null;
  ok('Google refuses: the app is told', !a.ok && a.error === 'ai_error', JSON.stringify(a));
  google = [429, { error: { status: 'RESOURCE_EXHAUSTED', message: 'x' } }]; const b = await send(env, { url: 'https://www.seiko.com/secret' }, '77.88.99.11'); google = null; ok('Google’s limit', b.error === 'limit' && b.status === 502, JSON.stringify(b));
  const before = new Date(Date.now() - 864e5).toISOString().slice(0, 10); env.store.set(`rl:${before}:all`, '31'); env.store.set('er:' + before, '3');
  const t = await (await open(env)).json(); ok('the numbers of today and yesterday', t.today.lookups === 2 && t.today.failed === 2 && t.yesterday.lookups === 31 && t.yesterday.failed === 3, JSON.stringify(t));
  const log = logged.join('\n'); ok('the log says what happened', /"what":"gemini".*"status":402/.test(log) && /"what":"ai_error","kind":"typed"/.test(log) && /"kind":"link"/.test(log), log.slice(0, 400));
  ok('the log names no watch, link or address', !/seiko|alpinist|spb121|secret|https?:|77\.88/i.test(log), log.slice(0, 600));
  env.CACHE.get = () => { throw new TypeError('boom'); }; logged.length = 0; Object.defineProperty(env, 'GEMINI_KEY', { get() { throw new TypeError('Cannot read "Alpinist"'); } });
  const c = await send(env, ALPINIST); ok('a mistake in the code: still an answer, and in the log', c.status === 500 && c.error === 'failed' && c.cors === ORIGIN && /"what":"exception"/.test(logged[0]) && !/Alpinist/.test(logged[0]), logged[0]);
}
{ // notifications: the phone's address and times, the cron, the message only that phone can read
  const { createECDH, hkdfSync, createDecipheriv, createPublicKey, verify } = await import('node:crypto'), un = x => Buffer.from(x, 'base64url');
  // opens a message the way a phone does (RFC 8291), written apart from the service; checked first with the example in the RFC itself
  const openIt = (body, priv, auth) => { body = Buffer.from(body); const salt = body.subarray(0, 16), len = body[20], from = body.subarray(21, 21 + len), e = createECDH('prime256v1'); e.setPrivateKey(priv);
    const ikm = hkdfSync('sha256', e.computeSecret(from), auth, Buffer.concat([Buffer.from('WebPush: info\0'), e.getPublicKey(), from]), 32), d = createDecipheriv('aes-128-gcm', Buffer.from(hkdfSync('sha256', ikm, salt, 'Content-Encoding: aes128gcm\0', 16)), Buffer.from(hkdfSync('sha256', ikm, salt, 'Content-Encoding: nonce\0', 12)));
    d.setAuthTag(body.subarray(-16)); const x = Buffer.concat([d.update(body.subarray(21 + len, -16)), d.final()]); return [x.subarray(0, x.lastIndexOf(2)).toString(), body.readUInt32BE(16)]; };
  const rfc = openIt(un('DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN'), un('q1dXpw3UpT5VOmu_cf_v6ih07Aems3njxI-JWgLcM94'), un('BTBZMqHH6r4Tts7J_aSIgg'));
  ok('the example in RFC 8291 opens', rfc[0] === 'When I grow up, I want to be a watermelon', rfc[0]);

  const env = await start(), ask = async (body, o = ORIGIN, ip = '9.9.9.9') => { const r = await worker.fetch(new Request('https://x.dev/?push', body ? { method: 'POST', headers: { Origin: o, 'Content-Type': 'application/json', 'CF-Connecting-IP': ip }, body: typeof body === 'string' ? body : JSON.stringify(body) } : { headers: { 'CF-Connecting-IP': ip } }), env, { waitUntil() {} }); return [r.status, await r.json()]; };
  const now = Math.round(Date.now() / 6e4), cron = t => worker.scheduled({ scheduledTime: t * 6e4 }, env), phone = createECDH('prime256v1'); phone.generateKeys(); const auth = Buffer.alloc(16, 7);
  ok('before the first round there are no keys', (await ask())[1].error === 'not_ready' && !env.store.has('push:vapid')); await cron(now); const key = (await ask())[1].key; await cron(now); ok('the cron makes one pair of keys and keeps it', un(key || '').length === 65 && (await ask())[1].key === key, key);
  const sub = (end = 'abc', more = {}) => ({ endpoint: 'https://web.push.apple.com/' + end, p256dh: phone.getPublicKey('base64url'), auth: auth.toString('base64url'), key, times: [now + 30, now + 15, now + 15], ...more }), phones = () => [...env.store.keys()].filter(k => k.startsWith('push:s:')).length;
  ok('a phone signs up', (await ask(sub()))[1].ok && phones() === 1); ok('  nothing is sent yet', pushes.length === 0); ok('only from the app', (await ask(sub('x'), 'https://evil.example'))[0] === 403 && phones() === 1);
  for (const [what, x] of Object.entries({ 'a strange address': { endpoint: 'https://evil.example/x' }, 'the inside of the network': { endpoint: 'http://web.push.apple.com/x' }, 'a look-alike': { endpoint: 'https://web.push.apple.com.evil.example/x' }, 'a port': { endpoint: 'https://web.push.apple.com:8443/x' }, 'no key': { p256dh: 'x' }, 'no secret': { auth: 5 }, 'times as text': { times: ['1'] }, 'times long ago': { times: [5] }, 'too many times': { times: Array(201).fill(now) }, 'no times': { times: null } }))
    ok('refused: ' + what, (await ask(sub('y', x)))[0] === 400 && phones() === 1);
  ok('refused: not JSON, too long', (await ask('{'))[0] === 400 && (await ask(JSON.stringify(sub('y', { junk: 'x'.repeat(9000) }))))[0] === 400); ok('signed up with other keys: told to sign up again', (await ask(sub('y', { key: 'old' })))[1].error === 'key');

  await cron(now + 14); ok('a minute early: nothing', pushes.length === 0); await cron(now + 15); ok('on time: one message', pushes.length === 1); await cron(now + 15); ok('  only once', pushes.length === 1);
  const p = pushes[0], [text, size] = openIt(p.body, phone.getPrivateKey(), auth), m = JSON.parse(text), [, t, k] = p.headers.Authorization.match(/^vapid t=(\S+), k=(\S+)$/) || [], [h, c, sig] = (t || '..').split('.');
  ok('the phone can read it', size === 4096 && m.web_push === 8030 && m.mutable === true && !!m.notification.title && m.notification.navigate === ORIGIN + '/My-watch-box/', text);
  ok('headers', p.u === 'https://web.push.apple.com/abc' && p.headers['Content-Encoding'] === 'aes128gcm' && +p.headers.TTL > 0 && /^[\w-]{1,32}$/.test(p.headers.Topic), p.headers);
  const x = un(key), claims = JSON.parse(un(c)); ok('signed by this service', k === key && JSON.parse(un(h)).alg === 'ES256' && verify('sha256', Buffer.from(h + '.' + c), { key: createPublicKey({ key: { kty: 'EC', crv: 'P-256', x: x.subarray(1, 33).toString('base64url'), y: x.subarray(33).toString('base64url') }, format: 'jwk' }), dsaEncoding: 'ieee-p1363' }, un(sig)));
  ok('for Apple, at most a day, with a contact', claims.aud === 'https://web.push.apple.com' && claims.exp > Date.now() / 1000 + 3600 && claims.exp <= Date.now() / 1000 + 86400 && /^https:/.test(claims.sub), claims);
  await cron(now + 30); ok('the second time', pushes.length === 2 && pushes[1].headers.Authorization === p.headers.Authorization); ok('  no times left: the phone is forgotten', phones() === 0);

  await ask(sub()); pushStatus = 500; await cron(now + 15); ok('Apple is down', pushes.length === 3 && phones() === 1); pushStatus = 0; await cron(now + 16); pushStatus = 201; await cron(now + 17); ok('  sent a while later, once', pushes.length === 5); await cron(now + 18); ok('  and not again', pushes.length === 5);
  await cron(now + 30 + 181); ok('hours late: dropped', pushes.length === 5 && phones() === 0); await ask(sub()); pushStatus = 410; await cron(now + 15); ok('the phone turned them off: forgotten', phones() === 0); pushStatus = 201;
  await ask(sub()); ok('changed: no times left', (await ask(sub('abc', { times: [] })))[1].ok && phones() === 0); const T = await ask(sub('abc', { test: 1 })); ok('a trial message at once', T[1].ok && T[1].status === 201 && pushes.length === 7, T[1]); pushStatus = 403; ok('  refused: said', (await ask(sub('abc', { test: 1 })))[1].status === 403); pushStatus = 201;
  await ask(sub('new', { old: 'https://web.push.apple.com/abc' })); ok('a new address takes the place of the old one', phones() === 1); let full = 0; for (let i = 0; i < 40; i++) if ((await ask(sub('n' + i), ORIGIN, '8.8.' + i + '.1'))[1].error === 'full') full++; ok('25 phones at most', phones() === 25 && full === 16, [phones(), full]);
  let last; for (let i = 0; i < 65; i++) last = await ask(sub('new', { times: [now + 100 + i] }), ORIGIN, '7.7.' + i + '.1'); ok('one phone can’t use up the memory', last[1].error === 'busy' && last[0] === 429, last);
  ok('no address, key or time in the log', !logged.some(l => /apple\.com|abc|p256dh/.test(l)), logged.filter(l => /push/.test(l)).slice(-2)); const none = await start('none'); await worker.scheduled({ scheduledTime: Date.now() }, none); ok('without the memory: an answer, no crash', (await (await worker.fetch(new Request('https://x.dev/?push'), none, {})).json()).error === 'not_set_up');
}
console.log(`service: ${passed} passed, ${failed} failed`); process.exit(failed ? 1 : 0);
