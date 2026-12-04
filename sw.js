const CACHE_NAME = 'laticce-v15.9.3';
const ASSETS = ['./', './index.html', './manifest.json'];

self.addEventListener('install', (e) => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE_NAME).then((c) => c.addAll(ASSETS)).catch(() => {}));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  if (
    e.request.url.includes('data.json') ||
    e.request.url.includes('active_setups.json') ||
    e.request.url.includes('journal.json') ||
    e.request.url.includes('api.') ||
    e.request.url.includes('generativelanguage') ||
    e.request.url.includes('yahoo') ||
    e.request.url.includes('binance')
  ) {
    return;
  }
  e.respondWith(
    fetch(e.request).catch(() => caches.match(e.request))
  );
});
