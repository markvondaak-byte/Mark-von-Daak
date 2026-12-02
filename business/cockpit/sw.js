/* Service Worker des FitLine-Cockpits — macht die App offline nutzbar.
   App-Hülle beim ersten Aufruf in den Cache legen und danach zuerst von dort
   ausliefern. Bei jedem Release VERSION erhöhen, sonst sehen bestehende
   Nutzer das Update nie. */

const VERSION = 'fitline-cockpit-v1';

const DATEIEN = [
  './',
  './index.html',
  './app.css',
  './cockpit.css',
  './fitline.css',
  './gemeinsam.js',
  './fitline-daten.js',
  './fitline-ansichten.js',
  './fitline.js',
  './katalog.json',
  './manifest.webmanifest',
  './icons/icon-180.png',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/logo.png',
  './fonts/inter-400.woff2',
  './fonts/inter-500.woff2',
  './fonts/inter-600.woff2',
  './fonts/inter-700.woff2',
  './fonts/interdisplay-700.woff2',
  './fonts/interdisplay-800.woff2'
];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(VERSION).then((cache) => cache.addAll(DATEIEN)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((namen) => Promise.all(namen.filter((n) => n.startsWith('fitline-cockpit-') && n !== VERSION).map((n) => caches.delete(n))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  // Katalog: zuerst aus dem Netz (aktuelle Preise), sonst aus dem Cache.
  if (e.request.url.endsWith('katalog.json')) {
    e.respondWith(fetch(e.request).then((r) => {
      const kopie = r.clone(); caches.open(VERSION).then((c) => c.put(e.request, kopie)); return r;
    }).catch(() => caches.match(e.request)));
    return;
  }
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then((treffer) => treffer || fetch(e.request)));
});
