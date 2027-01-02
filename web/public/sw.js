/* AquaTrace AI — Offline Service Worker (caches last verified release only).
 * Never caches external OpenStreetMap tiles recklessly or fakes live freshness.
 * Freshness & archive-snapshot chips remain derived strictly from release/results.json.
 */
const CACHE_NAME = "aquatrace-static-v1";
const PRECACHE_URLS = [
  "/",
  "/map/",
  "/methods/",
  "/downloads/",
  "/status/",
  "/about/",
  "/settings/",
  "/manifest.webmanifest",
  "/icon.svg",
  "/release/results.json",
  "/release/sites.geojson",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then((cache) => cache.addAll(PRECACHE_URLS))
      .catch(() => undefined)
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))),
      )
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Never cache live API routes (e.g. /api/chat).
  if (url.pathname.startsWith("/api/")) return;

  // Network-first for release JSON so fresh published releases replace cached ones immediately.
  if (url.pathname.startsWith("/release/")) {
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        .catch(() => caches.match(req)),
    );
    return;
  }

  // Stale-while-revalidate for same-origin shell pages & static assets.
  event.respondWith(
    caches.match(req).then((cached) => {
      const networkFetch = fetch(req)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        .catch(() => cached);
      return cached || networkFetch;
    }),
  );
});
