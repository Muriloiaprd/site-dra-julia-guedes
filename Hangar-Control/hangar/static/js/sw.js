// Service worker do Hangar: rede primeiro; sem rede (PC desligado), mostra a tela offline.
const CACHE = "hangar-v1";
const OFFLINE = "/central/static/offline.html";
const SHELL = [OFFLINE, "/central/static/css/hangar.css", "/central/static/icons/icone-192.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  if (e.request.mode === "navigate") {
    e.respondWith(fetch(e.request).catch(() => caches.match(OFFLINE)));
    return;
  }
  e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
});
