/* Lets the app open without internet. The app itself is fetched fresh when online (skipping the phone's 10-minute page cache), so updates on GitHub show up on the next open. */
const V = 'watchbox-v2';
const SHELL = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png', './apple-touch-icon.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(V).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== V && !k.startsWith('watchbox-beta-')).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  if (u.origin === location.origin) {
    /* Dec 21 2026: on a weak signal wait at most 3 s for the network, then open the saved copy (the download still finishes and updates it for next time) */
    const net = fetch(r, { cache: 'no-cache' }).then(res => {
      if (res.ok) { const c = res.clone(); caches.open(V).then(x => x.put(r, c)); }
      return res;
    });
    const saved = () => caches.match(r).then(m => m || (r.mode === 'navigate' ? caches.match('./index.html') : undefined));
    const slow = new Promise(ok => setTimeout(ok, 3000)).then(() => saved()).then(m => m || net);
    e.waitUntil(net.catch(() => {}));
    e.respondWith(Promise.race([net, slow]).catch(() => saved().then(m => m || Response.error())));
  } else if (/^fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)) {
    e.respondWith(
      caches.match(r).then(m => m || fetch(r).then(res => {
        const c = res.clone(); caches.open(V).then(x => x.put(r, c)); return res;
      }))
    );
  }
});
