import { loadData, getSet, escapeHtml } from "./data.js";
import { registerServiceWorker } from "./pwa.js";

registerServiceWorker();

const params = new URLSearchParams(location.search);
const setId = params.get("set");

const titleEl = document.getElementById("page-title");
const appEl = document.getElementById("list-app");

function cardHtml(card) {
  const hintPart = card.hint
    ? `<details class="hint-toggle"><summary>두문자 힌트 보기</summary>${escapeHtml(card.hint)}</details>`
    : "";
  return `
    <div class="list-card" id="${escapeHtml(card.id)}">
      <div class="front">${escapeHtml(card.front)}</div>
      <div class="back">${escapeHtml(card.back)}</div>
      ${hintPart}
    </div>`;
}

function render(set) {
  titleEl.textContent = `${set.title} · 목록`;
  appEl.innerHTML = set.sections
    .map(
      (section) => `
        <div class="list-section">
          <h2>${escapeHtml(section.title)}</h2>
          ${section.cards.map(cardHtml).join("")}
        </div>`
    )
    .join("");

  if (location.hash) {
    // 카드 id가 "1-1-29"처럼 숫자로 시작해 CSS 선택자(querySelector)로는 못 씀 (SyntaxError) — id 값으로 직접 조회.
    const target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (target) {
      target.classList.add("highlight");
      target.scrollIntoView({ block: "center" });
    }
  }
}

function renderEmpty(message) {
  appEl.innerHTML = `
    <div class="empty-state">
      <p>${escapeHtml(message)}</p>
      <a class="btn btn-primary" href="/index.html">홈으로</a>
    </div>`;
}

if (!setId) {
  renderEmpty("세트를 찾을 수 없어요. 홈에서 다시 시도해 주세요.");
} else {
  loadData()
    .then((data) => {
      const set = getSet(data, setId);
      if (!set) {
        renderEmpty("세트를 찾을 수 없어요. 홈에서 다시 시도해 주세요.");
        return;
      }
      render(set);
    })
    .catch((err) => {
      renderEmpty(`데이터를 불러오지 못했습니다: ${err.message}`);
    });
}
