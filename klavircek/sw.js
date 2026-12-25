/* Klavirček without internet: network first (4 s), otherwise the copy saved on the last visit.
   Everything lives under one cache; the page is stored under one key whatever ?v= it was opened with. */
const C = 'klavircek', PAGE = './', FILES = [PAGE, 'fonts/fredoka-latin.woff2', 'fonts/fredoka-latin-ext.woff2'];
self.addEventListener('install', e => e.waitUntil(caches.open(C).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  /* the version check (?chk=) must always see the server */
  if (r.method !== 'GET' || u.origin !== location.origin || u.searchParams.has('chk')) return;
  const nav = r.mode === 'navigate', key = nav ? PAGE : r;
  const net = fetch(r).then(x => { if (x.ok) { const y = x.clone(); e.waitUntil(caches.open(C).then(c => c.put(key, y))); } return x; });
  const saved = () => caches.match(key, { ignoreSearch: true });
  if (!nav) { e.respondWith(saved().then(x => x || net)); net.catch(() => {}); return; }
  const slow = new Promise(res => setTimeout(res, 4000)).then(saved);
  e.respondWith(Promise.race([net, slow.then(x => x || net)]).catch(() => saved().then(x => x || Response.error())));
});
