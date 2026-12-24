// Test of the Timegrapher engine and the moon as they are in index.html: a made-up watch with a known rate, beat error and amplitude.
// node tests/timegrapher.mjs
import { readFileSync } from 'node:fs';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { availableParallelism } from 'node:os';
const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const part = (a, b, name) => { const i = html.indexOf(a), j = html.indexOf(b); if (i < 0 || j < i) throw new Error('index.html: ' + a + ' not found'); return new Function(html.slice(i, j).replace(/^[^\n]*/, '') + '\nreturn ' + name)(); };

const random = seed => { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; };
function watch({ fs = 48000, bph = 28800, rate = 0, be = 0, amp = 280, lift = 52, sec = 30, noise = 0.01, hum = 0.05, ppm = 0, weak = 1 }) {
  const r = random(1), n = Math.round(fs * sec), x = new Float32Array(n), Pb = 3600 / bph / (1 + rate / 86400), tp = 2 * 3600 / bph / Math.PI * Math.asin(lift / (2 * amp)), real = fs * (1 + ppm * 1e-6); // ppm = error of the phone's own clock
  const burst = (t0, a, f, dec) => { const i0 = Math.floor(t0 * real); for (let i = Math.max(0, i0); i < Math.min(n, i0 + Math.round(fs * dec * 8)); i++) { const t = (i - t0 * real) / real; if (t < 0) continue; x[i] += a * Math.exp(-t / dec) * Math.sin(2 * Math.PI * f * t + r() * 0.3) * (0.6 + 0.8 * r()); } };
  for (let k = 0, t = 0.05; t < sec; k++, t = 0.05 + k * Pb) { const tk = t + (k & 1 ? be / 1000 : 0) + (r() - .5) * 1e-4, g = 0.7 + 0.6 * r(); burst(tk, 0.3 * g * weak, 4200, 0.0004); burst(tk + 0.0018, 0.5 * g * weak, 5200, 0.0005); burst(tk + tp, g * weak, 3800, 0.0006); }
  for (let i = 0; i < n; i++) x[i] += noise * (r() * 2 - 1) + hum * Math.sin(2 * Math.PI * 50 * i / fs);
  return x;
}
const CASES = [ // [name, watch, settings]
  ['28800, +5 s/d', { rate: 5, be: 0.6, amp: 280 }], ['21600, −12 s/d', { bph: 21600, rate: -12, be: 0.2, amp: 250 }], ['18000, +30 s/d', { bph: 18000, rate: 30, be: 1.5, amp: 220 }], ['36000, 0 s/d', { bph: 36000, be: 0.1, amp: 300 }],
  ['25200, +2 s/d, noisy room', { bph: 25200, rate: 2, be: 0.4, amp: 270, noise: 0.08 }], ['28800, −3 s/d, low amplitude', { rate: -3, be: 0.3, amp: 180, lift: 53 }], ['19800, +8 s/d', { bph: 19800, rate: 8, be: 0.8, amp: 240 }], ['28800, +1 s/d, weak sound', { rate: 1, be: 0.2, amp: 290, weak: 0.15, noise: 0.02 }],
  ['phone clock 20 ppm fast', { be: 0.3, amp: 280, ppm: 20 }], ['only noise', { sec: 15, weak: 0, noise: 0.05, hum: 0.1 }], ['quartz, once a second', { bph: 3600, amp: 280, sec: 70, ppm: -15 }, { bph: 7200, avg: 60 }]];

if (!isMainThread) { // measures one watch
  const [, o, set = {}] = CASES[workerData], fs = o.fs || 48000, e = part('/* TG-ENGINE-START */', '/* TG-ENGINE-END */', 'TGEngine')(fs); let first = null;
  e.set({ lift: o.lift || 52, avg: set.avg || 20, bphSet: set.bph || 0, cal: 0 });
  const x = watch(o); for (let i = 0; i < x.length; i += 2048) { e.push(x.subarray(i, i + 2048)); if (first == null && e.S.res) first = i / fs; }
  parentPort.postMessage({ res: e.S.res && { rate: e.S.res.rate, be: e.S.res.be, amp: e.S.res.amp }, bph: e.S.bph, first });
} else {
  let failed = 0, passed = 0; const ok = (name, good, info) => { good ? passed++ : failed++; if (!good) console.log('FAIL', name, info); };
  const todo = CASES.map((_, i) => i), run = async () => { while (todo.length) { const i = todo.shift(), [name, o] = CASES[i], r = await new Promise((res, rej) => new Worker(new URL(import.meta.url), { workerData: i }).once('message', res).once('error', rej)), info = JSON.stringify(r);
    if (name === 'only noise') { ok(name, !r.res, info); continue; }
    const want = (o.rate || 0) - (o.ppm || 0) * 0.0864; // a fast phone clock makes the watch look slow
    ok(name + ': rate', r.res && Math.abs(r.res.rate - want) < 0.35, info + ' expected ' + want.toFixed(2)); if (o.bph === 3600) continue;
    ok(name + ': beat rate', r.bph === (o.bph || 28800), info); ok(name + ': beat error', r.res && Math.abs(r.res.be - (o.be || 0)) < 0.15, info); ok(name + ': amplitude', r.res && Math.abs(r.res.amp - o.amp) < 14, info); ok(name + ': first result within 5 s', r.first != null && r.first < 5, info); } };
  await Promise.all(Array.from({ length: Math.min(4, availableParallelism()) }, run));
  // moments of the full and new moon known to the minute (eclipses of 2024–2026, UTC)
  const MOON = part('/* MOON-START */', '/* MOON-END */', 'MOON');
  for (const [t, full] of [['2024-04-08T18:21Z', 0], ['2025-03-14T06:55Z', 1], ['2025-09-07T18:09Z', 1], ['2026-08-12T17:37Z', 0]]) {
    const at = new Date(t), m = MOON.now(at); ok('moon ' + t, full ? m.illum > 0.999 : m.illum < 0.001, m.illum);
    if (full) ok('next full moon before ' + t, Math.abs(MOON.now(new Date(at - 5 * 864e5)).nextFull - at) < 2.5 * 60e3, MOON.now(new Date(at - 5 * 864e5)).nextFull);
  }
  console.log(`timegrapher and moon: ${passed} passed, ${failed} failed`); process.exit(failed ? 1 : 0);
}
