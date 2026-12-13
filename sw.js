// Service Worker para Titi
self.addEventListener('install', (e) => {
  self.skipWaiting();
});
self.addEventListener('fetch', (e) => {
  // No hacemos nada especial, solo dejamos pasar las peticiones
});
