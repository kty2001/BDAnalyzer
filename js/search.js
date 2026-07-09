import { loadData, getAllCardsFlat, escapeHtml } from "./data.js";
import { registerServiceWorker } from "./pwa.js";

registerServiceWorker();

const inputEl = document.getElementById("search-input");
const formEl = document.getElementById("search-form");
const resultsEl = document.getElementById("search-results");

let allCards = [];

function renderResults(query) {
  const q = query.trim().toLowerCase();
  if (!q) {
    resultsEl.innerHTML = `<p class="empty-state">검색어를 입력하세요.</p>`;
    return;
  }

  const matches = allCards.filter(
    (card) => card.front.toLowerCase().includes(q) || card.back.toLowerCase().includes(q)
  );

  if (matches.length === 0) {
    resultsEl.innerHTML = `<p class="empty-state">"${escapeHtml(query)}"에 대한 검색 결과가 없어요.</p>`;
    return;
  }

  resultsEl.innerHTML =
    `<p class="empty-state" style="padding:0 0 12px;text-align:left;color:var(--text-muted)">${matches.length}개 결과</p>` +
    matches
      .map(
        (card) => `
        <a class="search-result" href="/pages/list.html?set=${encodeURIComponent(card.setId)}#${encodeURIComponent(card.id)}">
          <div class="front">${escapeHtml(card.front)}</div>
          <div class="back">${escapeHtml(card.back)}</div>
          <div class="path">${escapeHtml(card.subject)} &gt; ${escapeHtml(card.setTitle)} &gt; ${escapeHtml(card.section)}</div>
        </a>`
      )
      .join("");
}

formEl.addEventListener("submit", (e) => {
  e.preventDefault();
  const q = inputEl.value;
  history.replaceState(null, "", `/pages/search.html?q=${encodeURIComponent(q)}`);
  renderResults(q);
});

inputEl.addEventListener("input", () => renderResults(inputEl.value));

loadData().then((data) => {
  allCards = getAllCardsFlat(data);
  const initialQ = new URLSearchParams(location.search).get("q") || "";
  if (initialQ) {
    inputEl.value = initialQ;
    renderResults(initialQ);
  }
});
