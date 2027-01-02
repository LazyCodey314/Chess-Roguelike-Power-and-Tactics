// Chess Roguelike service worker. The page, its sounds and everything that belongs to one version: network first, the copy only when offline.
// Pictures that never change under their name, fonts and the chess engine: the copy at once, and a fresh one is fetched for next time.
const CACHE = 'chess2-v7-3-0', KEEP = 'chess2-pictures';
const STEADY = /\/play\/(scenes|portraits|pieces|icons|banners|events|menu|flora|fonts|sf)\/|\/boards\/(?!thumbs)|\/map\/(walk\/|ground|act)/;
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', 'play/', 'manifest.webmanifest', 'icon-192.png']).catch(() => {}))); });
self.addEventListener('activate', e => e.waitUntil(Promise.all([self.clients.claim(), caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('chess2-') && k !== CACHE && k !== KEEP).map(k => caches.delete(k))))])));   // older versions leave nothing behind
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;   // Google Forms, the chat server etc. go straight to the network
  const save = (name, res) => { if (res.status === 200) { const copy = res.clone(); caches.open(name).then(c => c.put(req, copy)).catch(() => {}); } return res; };
  if (STEADY.test(req.url)) {
    const fresh = fetch(req).then(res => save(KEEP, res));
    e.respondWith(caches.open(KEEP).then(c => c.match(req)).then(old => { if (old) fresh.catch(() => {}); return old || fresh; })); e.waitUntil(fresh.catch(() => {}));
    return;
  }
  const net = req.mode === 'navigate' || /version\.json/.test(req.url) ? fetch(req.url, { cache: 'no-cache', credentials: 'same-origin' }) : fetch(req);
  e.respondWith(net.then(res => save(CACHE, res)).catch(() => caches.match(req).then(r => r || caches.match('./'))));
});
