// data_description.md 수정 후 flashcards.json을 재생성했거나 이 파일 목록이 바뀌면
// 이 버전 문자열을 올려서 캐시된 구버전이 계속 보이는 일이 없도록 한다.
const CACHE_NAME = "bda-cache-v6";

const APP_SHELL = [
  "/",
  "/pages/search.html",
  "/pages/study.html",
  "/pages/list.html",
  "/pages/quiz.html",
  "/pages/contact.html",
  "/manifest.webmanifest",
  "/icons/icon.svg",
  "/css/style.css",
  "/js/data.js",
  "/js/progress.js",
  "/js/pwa.js",
  "/js/menu.js",
  "/js/home.js",
  "/js/search.js",
  "/js/study.js",
  "/js/list.js",
  "/js/quiz.js",
  "/js/quizdata.js",
  "/js/quizprogress.js",
  "/js/contact.js",
  "/data/flashcards.json",
  "/data/quiz.json",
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
          // 리다이렉트된 응답은 네비게이션에 그대로 반환하면 브라우저가 오류를 내므로
          // (예: /index.html → / 301) 본문만 옮겨 리다이렉트 플래그 없는 새 응답으로 만든다.
          if (res.redirected) {
            return res.blob().then(
              (body) => new Response(body, { status: res.status, statusText: res.statusText, headers: res.headers })
            );
          }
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
