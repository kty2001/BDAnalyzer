// data_description.md 수정 후 flashcards.json을 재생성했거나 이 파일 목록이 바뀌면
// 이 버전 문자열을 올려서 캐시된 구버전이 계속 보이는 일이 없도록 한다.
const CACHE_NAME = "bda-cache-v18";

const APP_SHELL = [
  "/",
  "/pages/search.html",
  "/pages/study.html",
  "/pages/list.html",
  "/pages/quiz.html",
  "/pages/notes.html",
  "/pages/note/1-1.html",
  "/pages/note/1-2.html",
  "/pages/note/1-3.html",
  "/pages/note/2-1.html",
  "/pages/note/2-2.html",
  "/pages/note/2-3.html",
  "/pages/note/3-1.html",
  "/pages/note/3-2.html",
  "/pages/note/4-1.html",
  "/pages/note/4-2.html",
  "/pages/practical.html",
  "/pages/practical/t1.html",
  "/pages/practical/t2.html",
  "/pages/practical/t3.html",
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
  "/js/note.js",
  "/js/notedata.js",
  "/js/contact.js",
  "/data/flashcards.json",
  "/data/quiz.json",
  "/data/notes.json",
];

// 호스트(Cloudflare)는 `/pages/x.html`을 `/pages/x`로 307 리다이렉트한다(확장자 제거).
// 리다이렉트를 거친 응답(redirected=true)은 ① Cache API에 저장할 수 없고(cache.put이 거부)
// ② 네비게이션 요청에 그대로 반환하면 브라우저가 막아 ERR_FAILED가 난다.
// 그래서 본문·상태만 옮겨 리다이렉트 플래그 없는 새 Response로 복제한다.
async function cleanResponse(res) {
  if (!res.redirected) return res;
  const body = await res.blob();
  // blob()은 이미 디코딩된 본문이므로 content-encoding/length를 그대로 복사하면
  // 브라우저가 또 디코딩을 시도해 본문이 깨진다. 두 헤더는 제거한다.
  const headers = new Headers(res.headers);
  headers.delete("content-encoding");
  headers.delete("content-length");
  return new Response(body, {
    status: res.status,
    statusText: res.statusText,
    headers,
  });
}

// URL 문자열로 새로 요청해 리다이렉트를 직접 따라간다.
// (event.request는 네비게이션일 때 redirect가 "manual"이라 fetch(req)가 리다이렉트를
//  못 따라가고 opaqueredirect(status 0)를 돌려줘, 그대로 반환하면 ERR_FAILED가 난다.)
function fetchFollow(url) {
  return fetch(url, { redirect: "follow" }).then(cleanResponse);
}

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) =>
      // 한 URL이 실패해도 전체 설치가 깨지지 않도록 개별적으로 캐싱한다.
      Promise.all(
        APP_SHELL.map((url) =>
          fetchFollow(url)
            .then((res) => (res.ok ? cache.put(url, res) : null))
            .catch(() => null)
        )
      )
    ).then(() => self.skipWaiting())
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
      if (cached) return cached;
      return fetchFollow(req.url)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        // 오프라인 등으로 네트워크가 실패하면, 네비게이션은 홈 셸로 폴백한다.
        .catch(() => (req.mode === "navigate" ? caches.match("/") : Response.error()));
    })
  );
});
