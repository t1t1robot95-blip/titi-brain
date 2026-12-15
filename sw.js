self.addEventListener('install', event => {
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => Promise.all(keys.map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  // Siempre intenta traer la versión nueva de internet; si falla, usa caché
  event.respondWith(
    fetch(event.request).catch(() => caches.match(event.request))
  );
});
