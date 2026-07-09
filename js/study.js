import { loadData, getSet, flattenSetCards, getAllCardsFlat, shuffle, escapeHtml } from "./data.js";
import { loadProgress, getCardStatus, setCardStatus, getWrongCards } from "./progress.js";
import { registerServiceWorker } from "./pwa.js";

registerServiceWorker();

const params = new URLSearchParams(location.search);
const setId = params.get("set");
const mode = params.get("mode"); // null | "wrong" | "review" | "random"

const appEl = document.getElementById("study-app");
const titleEl = document.getElementById("page-title");
const modeLinksEl = document.getElementById("mode-links");

let progress = loadProgress();

const state = {
  deck: [],
  index: 0,
  flipped: false,
  hintShown: false,
  finished: false,
  sessionResults: new Map(), // cardId -> "known" | "unknown"
};

function buildDeck(data) {
  if (mode === "review") {
    titleEl.textContent = "전체 오답노트";
    return getWrongCards(progress, data);
  }
  if (mode === "random") {
    titleEl.textContent = "전체 무작위 학습";
    return shuffle(getAllCardsFlat(data));
  }
  if (setId) {
    const set = getSet(data, setId);
    if (!set) return null;
    const allCards = flattenSetCards(set);
    if (mode === "wrong") {
      titleEl.textContent = `${set.title} · 오답만`;
      renderModeLinks(setId, "wrong");
      return allCards.filter((c) => getCardStatus(progress, c.id) === "unknown");
    }
    titleEl.textContent = set.title;
    renderModeLinks(setId, "all");
    return allCards;
  }
  return null;
}

function renderModeLinks(id, current) {
  modeLinksEl.innerHTML = `
    <a href="/pages/study.html?set=${encodeURIComponent(id)}" class="${current === "all" ? "active" : ""}">전체 학습</a>
    <a href="/pages/study.html?set=${encodeURIComponent(id)}&mode=wrong" class="${current === "wrong" ? "active" : ""}">오답만</a>
  `;
}

function currentCard() {
  return state.deck[state.index];
}

function goNext() {
  if (state.index < state.deck.length - 1) {
    state.index++;
    state.flipped = false;
    state.hintShown = false;
  } else {
    state.finished = true;
  }
  render();
}

function goPrev() {
  if (state.index > 0) {
    state.index--;
    state.flipped = false;
    state.hintShown = false;
    render();
  }
}

function mark(status) {
  const card = currentCard();
  progress = setCardStatus(progress, card.id, status);
  state.sessionResults.set(card.id, status);
  goNext();
}

function reshuffle() {
  state.deck = shuffle(state.deck);
  state.index = 0;
  state.flipped = false;
  state.hintShown = false;
  state.finished = false;
  render();
}

function restartWithWrongOnly() {
  const wrongIds = [...state.sessionResults.entries()].filter(([, s]) => s === "unknown").map(([id]) => id);
  state.deck = state.deck.filter((c) => wrongIds.includes(c.id));
  state.index = 0;
  state.flipped = false;
  state.hintShown = false;
  state.finished = false;
  state.sessionResults = new Map();
  render();
}

function renderEmpty(message) {
  appEl.innerHTML = `
    <div class="empty-state">
      <p>${escapeHtml(message)}</p>
      <a class="btn btn-primary" href="/index.html">홈으로</a>
    </div>`;
}

function renderFinished() {
  const known = [...state.sessionResults.values()].filter((s) => s === "known").length;
  const unknown = [...state.sessionResults.values()].filter((s) => s === "unknown").length;
  appEl.innerHTML = `
    <div class="summary-box">
      <div class="score">이번 학습: 아는 카드 ${known}개 · 모르는 카드 ${unknown}개</div>
      <div class="summary-actions">
        ${unknown > 0 ? `<button class="btn btn-dontknow" id="btn-retry-wrong">오답만 다시 풀기</button>` : ""}
        <a class="btn btn-primary" href="/index.html">홈으로</a>
      </div>
    </div>`;
  const retryBtn = document.getElementById("btn-retry-wrong");
  if (retryBtn) retryBtn.addEventListener("click", restartWithWrongOnly);
}

function render() {
  if (state.deck.length === 0) {
    renderEmpty(
      mode === "review"
        ? "아직 오답으로 표시한 카드가 없어요."
        : mode === "wrong"
        ? "이 세트에는 오답으로 표시한 카드가 없어요."
        : "카드를 찾을 수 없어요."
    );
    return;
  }

  if (state.finished) {
    renderFinished();
    return;
  }

  const card = currentCard();
  const status = getCardStatus(progress, card.id);
  const statusLabel = status === "known" ? "아는 카드" : status === "unknown" ? "모르는 카드" : "";

  appEl.innerHTML = `
    <div class="study-header">
      <span>${state.index + 1} / ${state.deck.length}${statusLabel ? " · " + statusLabel : ""}</span>
      <button class="btn" id="btn-shuffle">셔플</button>
    </div>
    <div class="flashcard ${state.flipped ? "flipped" : ""}" id="flashcard" tabindex="0">
      <div class="flashcard-inner">
        <div class="card-side-label">${state.flipped ? "정의" : "용어"}</div>
        <div class="card-text">${escapeHtml(state.flipped ? card.back : card.front)}</div>
      </div>
    </div>
    ${
      state.flipped && card.hint
        ? `<button class="btn hint-toggle" id="btn-hint">${state.hintShown ? "힌트 숨기기" : "두문자 힌트 보기"}</button>`
        : ""
    }
    ${state.flipped && card.hint && state.hintShown ? `<div class="hint-box">${escapeHtml(card.hint)}</div>` : ""}
    <div class="study-controls">
      <button class="btn btn-dontknow" id="btn-dontknow">모르는 카드</button>
      <button class="btn btn-know" id="btn-know">아는 카드</button>
    </div>
    <div class="study-nav">
      <button class="btn" id="btn-prev" ${state.index === 0 ? "disabled" : ""}>이전</button>
      <button class="btn" id="btn-next">다음</button>
    </div>
  `;

  document.getElementById("flashcard").addEventListener("click", flip);
  document.getElementById("btn-shuffle").addEventListener("click", reshuffle);
  document.getElementById("btn-dontknow").addEventListener("click", () => mark("unknown"));
  document.getElementById("btn-know").addEventListener("click", () => mark("known"));
  document.getElementById("btn-prev").addEventListener("click", goPrev);
  document.getElementById("btn-next").addEventListener("click", goNext);
  const hintBtn = document.getElementById("btn-hint");
  if (hintBtn) hintBtn.addEventListener("click", () => {
    state.hintShown = !state.hintShown;
    render();
  });
}

function flip() {
  state.flipped = !state.flipped;
  state.hintShown = false;
  render();
}

document.addEventListener("keydown", (e) => {
  if (state.finished || state.deck.length === 0) return;
  if (e.code === "Space") {
    e.preventDefault();
    flip();
  } else if (e.code === "ArrowRight") {
    goNext();
  } else if (e.code === "ArrowLeft") {
    goPrev();
  }
});

loadData()
  .then((data) => {
    const deck = buildDeck(data);
    if (deck === null) {
      renderEmpty("잘못된 학습 링크예요. 홈에서 다시 시도해 주세요.");
      return;
    }
    state.deck = deck;
    render();
  })
  .catch((err) => {
    renderEmpty(`데이터를 불러오지 못했습니다: ${err.message}`);
  });
