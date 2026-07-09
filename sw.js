// data_description.md 수정 후 flashcards.json을 재생성했다면 이 버전 문자열을 올려서
// 캐시된 구버전 데이터가 계속 보이는 일이 없도록 한다.
const CACHE_NAME = "bda-cache-v1";

const APP_SHELL = [
  "index.html",
  "search.html",
  "study.html",
  "list.html",
  "manifest.webmanifest",
  "icon.svg",
  "css/style.css",
  "js/data.js",
  "js/progress.js",
  "js/pwa.js",
  "js/home.js",
  "js/search.js",
  "js/study.js",
  "js/list.js",
  "data/flashcards.json",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;

  event.respondWith(
    caches.match(req).then((cached) => {
      const network = fetch(req)
        .then((res) => {
          if (res.ok) {
            const clone = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, clone));
          }
          return res;
        })
        .catch(() => cached);
      return cached || network;
    })
  );
});
