// Service worker do Hangar: rede primeiro; sem rede (PC desligado), mostra a tela offline.
const CACHE = "hangar-v3";
const OFFLINE = "/central/static/offline.html";
const SHELL = [
  OFFLINE, "/central/static/css/hangar.css", "/central/static/icons/icone-192.png",
  "/central/static/fonts/unbounded-latin.woff2", "/central/static/fonts/space-grotesk-latin.woff2",
  "/central/static/fonts/jetbrains-mono-latin.woff2",
];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// aviso do Hangar (alerta, teste ou resumo semanal)
self.addEventListener("push", (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (err) { d = { corpo: e.data ? e.data.text() : "" }; }
  e.waitUntil(self.registration.showNotification(d.titulo || "Hangar Control", {
    body: d.corpo || "",
    tag: d.tag || "hangar",
    icon: "/central/static/icons/icone-192.png",
    badge: "/central/static/icons/icone-192.png",
    data: { url: d.url || "/central/" },
  }));
});

self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || "/central/";
  e.waitUntil((async () => {
    const abertas = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    for (const c of abertas) {
      if (c.url.includes("/central/") && "focus" in c) { await c.navigate(url); return c.focus(); }
    }
    return self.clients.openWindow(url);
  })());
});

self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  if (e.request.mode === "navigate") {
    e.respondWith(fetch(e.request).catch(() => caches.match(OFFLINE)));
    return;
  }
  e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
});
