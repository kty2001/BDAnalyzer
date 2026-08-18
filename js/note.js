// 노트 본문은 scripts/build_note_pages.py가 빌드 시점에 HTML로 구워 둔다.
// (클라이언트 렌더로는 3만여 자가 초기 HTML에 남지 않아 검색 색인에 잡히지 않았다.)
// 이 파일에는 서버 렌더된 DOM에 붙는 아코디언 조작만 남긴다.

import { registerServiceWorker } from "./pwa.js";

registerServiceWorker();

/** 접힌 섹션은 앵커 이동·본문 검색이 막히므로, 여는 경로를 직접 만들어 준다. */
function bindSectionControls() {
  const sections = Array.from(document.querySelectorAll("details.note-section"));
  if (!sections.length) return;

  function openAndScroll(target) {
    if (!target) return false;
    target.open = true;
    target.scrollIntoView({ block: "start" });
    return true;
  }

  // 목차 링크: 대상 섹션이 접혀 있으면 앵커만으로는 스크롤되지 않으므로 열고 이동한다.
  for (const link of document.querySelectorAll(".toc-list a")) {
    link.addEventListener("click", (e) => {
      const hash = link.getAttribute("href");
      if (openAndScroll(document.getElementById(hash.slice(1)))) {
        e.preventDefault();
        history.replaceState(null, "", hash);
      }
    });
  }

  // 통째로 읽거나 Ctrl+F로 찾을 때를 위한 전체 펼치기.
  const toggleBtn = document.getElementById("toggle-all");
  if (toggleBtn) {
    const syncLabel = () => {
      toggleBtn.textContent = sections.every((s) => s.open) ? "모두 접기" : "모두 펼치기";
    };
    toggleBtn.addEventListener("click", () => {
      const shouldOpen = sections.some((s) => !s.open);
      for (const s of sections) s.open = shouldOpen;
      syncLabel();
    });
    for (const s of sections) s.addEventListener("toggle", syncLabel);
    syncLabel();
  }

  // 다른 화면에서 #note-sec-3 형태로 들어온 경우 해당 섹션을 열어 준다.
  if (location.hash) {
    openAndScroll(document.getElementById(decodeURIComponent(location.hash.slice(1))));
  }
}

bindSectionControls();
