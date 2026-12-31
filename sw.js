/* Lets the app open without internet. The app itself is fetched fresh when online (skipping the phone's 10-minute page cache), so updates on GitHub show up on the next open. */
const V = 'watchbox-v2';
const HOME = new URL('./', location).pathname;
const SHELL = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png', './apple-touch-icon.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(V).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== V).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  if (u.origin === location.origin) {
    const own = u.pathname === HOME || u.pathname === HOME + 'index.html'; /* the app itself */
    const saved = () => caches.match(r).then(m => m || (r.mode === 'navigate' ? caches.match('./index.html') : undefined));
    /* Dec 21 2026: on a weak signal wait at most 3 s for the network, then open the saved copy (the download still finishes and updates it for next time) */
    let keep;
    const net = fetch(r, { cache: 'no-cache' }).then(res => {
      /* Dec 24 2026: GitHub answers with an error page (an outage): open the saved copy instead; an address that isn't the app keeps its own error page */
      if (!res.ok) return own || r.mode !== 'navigate' ? saved().then(m => m || res) : res;
      /* the saved copy of the app is only replaced by a whole one, never by a page cut off halfway */
      const c = res.clone(), whole = own ? res.clone().text().then(t => /<\/html>\s*$/i.test(t)) : Promise.resolve(true);
      keep = whole.then(ok => ok && caches.open(V).then(x => x.put(r, c)));
      return res;
    });
    const slow = new Promise(ok => setTimeout(ok, 3000)).then(() => saved()).then(m => m || net);
    e.waitUntil(net.then(() => keep).catch(() => {}));
    e.respondWith(Promise.race([net, slow]).catch(() => saved().then(m => m || Response.error())));
  } else if (/^fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)) {
    e.respondWith(
      caches.match(r).then(m => m || fetch(r).then(res => {
        const c = res.clone(); caches.open(V).then(x => x.put(r, c)); return res;
      }))
    );
  }
});

/* Notifications (Dec 27 2026): the service only wakes the phone, the texts wait in the app's own storage (kv „notes“, written by notePlan in index.html) */
const kv = (mode, fn) => new Promise((ok, no) => {
  const q = indexedDB.open('watchbox');
  q.onupgradeneeded = () => q.transaction.abort(); /* the storage is made by the app, never here */
  q.onerror = () => no(q.error);
  q.onsuccess = () => {
    const d = q.result, t = d.transaction('kv', mode); fn(t.objectStore('kv'));
    t.oncomplete = () => { d.close(); ok(); }; t.onerror = t.onabort = () => { d.close(); no(t.error); };
  };
});
async function due() {
  const now = Date.now(); let out = [];
  await kv('readwrite', s => {
    s.put(now, 'pushAt');
    s.get('notes').onsuccess = e => {
      const all = e.target.result || [], soon = now + 6e5; /* clocks may differ a little */
      out = [...new Map(all.filter(n => n.at <= soon && n.at > now - 432e5).map(n => [n.tag, n])).values()]; /* one of a kind; nothing older than 12 hours */
      if (all.some(n => n.at <= soon)) s.put(all.filter(n => n.at > soon), 'notes');
    };
  });
  return out;
}
self.addEventListener('push', e => e.waitUntil((async () => {
  let list = []; try { list = await Promise.race([due(), new Promise(f => setTimeout(f, 4000, []))]); } catch (_) {}
  if (!list.length) {
    if (e.notification) return; /* iOS 18.4 and newer shows the text from the message by itself */
    let m = {}; try { m = e.data.json().notification || {}; } catch (_) {}
    list = [{ title: m.title || 'Watch Quarter', body: m.body || '', tag: 'watchbox' }];
  }
  await Promise.all(list.map(n => self.registration.showNotification(n.title, { body: n.body, tag: n.tag, icon: './icon-192.png', data: n.open || '' })));
})()));
self.addEventListener('notificationclick', e => {
  e.notification.close();
  e.waitUntil((async () => {
    const what = e.notification.data; if (what) try { await kv('readwrite', s => s.put({ what, at: Date.now() }, 'open')); } catch (_) {}
    const w = (await self.clients.matchAll({ type: 'window', includeUncontrolled: true })).find(c => new URL(c.url).pathname.startsWith(HOME));
    if (w) { w.postMessage('open'); return w.focus(); }
    return self.clients.openWindow(HOME);
  })());
});
