import { loadData, getSubjectNo, escapeHtml } from "./data.js";
import {
  loadProgress,
  getOverallStats,
  getSubjectStats,
  getSetStats,
  getWrongCards,
  resetProgress,
  resetSetProgress,
} from "./progress.js";
import { loadQuizData, getQuizSet, getAllQuestionsFlat } from "./quizdata.js";
import { loadNotes, getNote } from "./notedata.js";
import {
  loadQuizProgress,
  getQuizSetStats,
  getQuizOverallStats,
  getWrongQuestions,
  resetQuizProgress,
  resetQuizSetProgress,
} from "./quizprogress.js";
import { registerServiceWorker } from "./pwa.js";

registerServiceWorker();

/**
 * 트랙 머리글 오른쪽의 "되돌리기" 버튼. 지울 기록이 없으면 눌러도 아무 일이 없어
 * 그리지 않는다 (예상문제 `틀린 문제` 버튼·노트 트랙과 같은 원칙).
 */
function resetButtonHtml(kind, setId, label) {
  return `<button type="button" class="btn-reset" data-reset="${kind}" data-set="${escapeHtml(
    setId
  )}" aria-label="${escapeHtml(label)}">↺</button>`;
}

function subjectGroups(data) {
  const order = [];
  const bySubject = new Map();
  for (const set of data.sets) {
    const no = getSubjectNo(set.id);
    if (!bySubject.has(no)) {
      bySubject.set(no, { no, name: set.subject, sets: [] });
      order.push(no);
    }
    bySubject.get(no).sets.push(set);
  }
  return order.map((no) => bySubject.get(no));
}

function renderProgressSummary(data, progress, quizData, quizProgress) {
  const el = document.getElementById("progress-summary");
  const overall = getOverallStats(progress, data);
  const groups = subjectGroups(data);

  const subjectRows = groups
    .map((g) => {
      const stats = getSubjectStats(progress, data, g.no);
      return `
        <div class="subject-row">
          <span class="subject-name">${escapeHtml(g.name)}</span>
          <span class="progress-bar"><span style="width:${stats.percent}%"></span></span>
          <span class="pct">${stats.percent}%</span>
        </div>`;
    })
    .join("");

  // 예상문제는 별도 데이터라 로드에 실패하면 이 줄만 빠지고 나머지 요약은 그대로 보인다.
  let quizLine = "";
  if (quizData) {
    const q = getQuizOverallStats(quizProgress, quizData);
    const text =
      q.solved === 0
        ? `예상문제 ${q.total}문항 · 아직 풀지 않았어요`
        : `예상문제 ${q.total}문항 중 ${q.solved}문항 풀이 (정답률 ${q.accuracy}%)`;
    quizLine = `<div class="summary-quiz">${text}</div>`;
  }

  el.innerHTML = `
    <div class="overall">플래시카드 ${overall.total}개 중 ${overall.known}개 학습 (${overall.percent}%)</div>
    <div class="progress-bar"><span style="width:${overall.percent}%"></span></div>
    ${subjectRows}
    ${quizLine}
  `;
}

function renderGlobalLinks(data, progress, quizData, quizProgress) {
  const wrongCount = getWrongCards(progress, data).length;
  const reviewLink = document.getElementById("review-link");
  reviewLink.textContent = wrongCount > 0 ? `전체 오답노트 (${wrongCount})` : "전체 오답노트 (없음)";

  const quizWrongLink = document.getElementById("quiz-wrong-link");
  if (!quizData) {
    quizWrongLink.textContent = "틀린 문제만";
    return;
  }
  const quizWrongCount = getWrongQuestions(quizProgress, getAllQuestionsFlat(quizData)).length;
  quizWrongLink.textContent =
    quizWrongCount > 0 ? `틀린 문제만 (${quizWrongCount})` : "틀린 문제만 (없음)";
}

/**
 * 세트 카드 안의 "정리 노트" 트랙. 노트는 읽기 전용이라 진행률 막대가 없고,
 * 단원마다 순차적으로 작성 중이라 노트가 있는 단원에만 그린다.
 */
function noteTrackHtml(set, notesData) {
  const note = getNote(notesData, set.id);
  if (!note) return "";

  const setParam = encodeURIComponent(set.id);
  return `
    <div class="set-track note-track">
      <div class="track-head">
        <span class="track-name">정리 노트</span>
        <span class="track-meta">${note.sections.length}개 섹션 · 핵심 개념 정리</span>
      </div>
      <div class="track-actions">
        <a class="btn btn-note" href="/pages/note.html?set=${setParam}">노트 보기</a>
      </div>
    </div>`;
}

/** 세트 카드 안의 "플래시카드" 트랙 (학습 진행률 + 학습/목록 진입점). */
function cardTrackHtml(set, progress) {
  const stats = getSetStats(progress, set);
  const setParam = encodeURIComponent(set.id);
  const resetBtn =
    stats.marked > 0 ? resetButtonHtml("card", set.id, `${set.title} 플래시카드 진행률 초기화`) : "";
  return `
    <div class="set-track">
      <div class="track-head">
        <span class="track-name">플래시카드</span>
        <span class="track-meta">${stats.total}개 중 ${stats.known}개 학습 (${stats.percent}%)</span>
        ${resetBtn}
      </div>
      <div class="progress-bar"><span style="width:${stats.percent}%"></span></div>
      <div class="track-actions">
        <a class="btn btn-primary" href="/pages/study.html?set=${setParam}">학습</a>
        <a class="btn" href="/pages/list.html?set=${setParam}">목록 보기</a>
      </div>
    </div>`;
}

/** 세트 카드 안의 "예상문제" 트랙. 같은 세트 id를 쓰므로 카드와 그대로 짝지어진다. */
function quizTrackHtml(set, quizData, quizProgress) {
  if (!quizData) return "";
  const quizSet = getQuizSet(quizData, set.id);
  if (!quizSet) return "";

  const stats = getQuizSetStats(quizProgress, quizSet);
  const wrongCount = getWrongQuestions(quizProgress, quizSet.questions).length;
  const setParam = encodeURIComponent(set.id);
  const meta =
    stats.solved === 0
      ? `${stats.total}문항 · 아직 풀지 않았어요`
      : `${stats.total}문항 중 ${stats.solved}문항 풀이 (정답률 ${stats.accuracy}%)`;
  // 틀린 문제가 없을 때 버튼을 그리면 눌러도 빈 화면이라, 있을 때만 노출한다.
  const wrongBtn =
    wrongCount > 0
      ? `<a class="btn" href="/pages/quiz.html?set=${setParam}&mode=wrong">틀린 문제 (${wrongCount})</a>`
      : "";
  const resetBtn =
    stats.solved > 0 ? resetButtonHtml("quiz", set.id, `${set.title} 예상문제 풀이 기록 초기화`) : "";

  return `
    <div class="set-track">
      <div class="track-head">
        <span class="track-name">예상문제</span>
        <span class="track-meta">${meta}</span>
        ${resetBtn}
      </div>
      <div class="progress-bar quiz-bar"><span style="width:${stats.percent}%"></span></div>
      <div class="track-actions">
        <a class="btn btn-primary" href="/pages/quiz.html?set=${setParam}">문제 풀기</a>
        ${wrongBtn}
      </div>
    </div>`;
}

function renderSets(data, progress, quizData, quizProgress, notesData) {
  const container = document.getElementById("sets-container");
  const groups = subjectGroups(data);

  container.innerHTML = groups
    .map((g) => {
      // 학습 순서(노트로 이해 → 카드로 암기 → 문제로 점검)대로 트랙을 쌓는다.
      const setCards = g.sets
        .map(
          (set) => `
            <div class="set-card">
              <div class="set-title">${escapeHtml(set.title)}</div>
              ${noteTrackHtml(set, notesData)}
              ${cardTrackHtml(set, progress)}
              ${quizTrackHtml(set, quizData, quizProgress)}
            </div>`
        )
        .join("");
      return `
        <div class="subject-group">
          <h2>${escapeHtml(g.name)}</h2>
          ${setCards}
        </div>`;
    })
    .join("");
}

/**
 * 홈 맨 아래의 전체 초기화. 단원별 버튼과 달리 되돌릴 수 없는 범위라
 * 확인 단계에서 지워질 기록 건수를 그대로 보여준다.
 */
function renderResetZone(data, progress, quizData, quizProgress) {
  const buttons = [];

  const cardCount = getOverallStats(progress, data).marked;
  buttons.push(
    `<button type="button" class="btn btn-reset-all" data-reset="card-all" data-count="${cardCount}"${
      cardCount === 0 ? " disabled" : ""
    }>플래시카드 진행률 (${cardCount})</button>`
  );

  // 예상문제 데이터를 못 불러왔으면 건수를 셀 수 없으므로 버튼도 그리지 않는다.
  if (quizData) {
    const quizCount = getQuizOverallStats(quizProgress, quizData).solved;
    buttons.push(
      `<button type="button" class="btn btn-reset-all" data-reset="quiz-all" data-count="${quizCount}"${
        quizCount === 0 ? " disabled" : ""
      }>예상문제 풀이 기록 (${quizCount})</button>`
    );
  }

  document.getElementById("reset-buttons").innerHTML = buttons.join("");
  document.getElementById("reset-zone").hidden = false;
}

// ── 초기화 확인 (2단계) ─────────────────────────────────────
// 이 사이트는 confirm() 같은 브라우저 모달을 쓰지 않으므로, 같은 버튼을 두 번 눌러
// 확정하게 한다. 확인 대기 중인 버튼은 화면에 하나뿐이다.
let pendingBtn = null;

function clearConfirm() {
  if (!pendingBtn) return;
  // 재렌더로 DOM에서 떨어져 나간 버튼은 되돌릴 것이 없다.
  if (pendingBtn.isConnected) {
    pendingBtn.textContent = pendingBtn.dataset.label;
    pendingBtn.setAttribute("aria-label", pendingBtn.dataset.aria);
    pendingBtn.classList.remove("confirming");
  }
  pendingBtn = null;
}

function startConfirm(btn) {
  clearConfirm();
  btn.dataset.label = btn.textContent;
  btn.dataset.aria = btn.getAttribute("aria-label") ?? btn.textContent;
  btn.textContent = btn.dataset.count ? `${btn.dataset.count}개 기록 삭제` : "초기화?";
  btn.setAttribute("aria-label", `${btn.dataset.aria} - 다시 누르면 삭제됩니다`);
  btn.classList.add("confirming");
  pendingBtn = btn;
}

function applyReset(kind, setId) {
  if (kind === "card") resetSetProgress(loadProgress(), setId);
  else if (kind === "quiz") resetQuizSetProgress(loadQuizProgress(), setId);
  else if (kind === "card-all") resetProgress();
  else if (kind === "quiz-all") resetQuizProgress();
}

/** 세트 카드·초기화 영역은 innerHTML로 다시 그려지므로 리스너는 부모에 한 번만 위임한다. */
function handleResetClick(e) {
  const btn = e.target.closest("[data-reset]");
  if (!btn || btn.disabled) return;
  // 바깥 클릭으로 확인을 취소하는 document 리스너까지 흘러가지 않게 막는다.
  e.stopPropagation();

  if (btn !== pendingBtn) {
    startConfirm(btn);
    return;
  }
  clearConfirm();
  applyReset(btn.dataset.reset, btn.dataset.set);
  renderHome();
}

document.getElementById("sets-container").addEventListener("click", handleResetClick);
document.getElementById("reset-buttons").addEventListener("click", handleResetClick);
document.addEventListener("click", clearConfirm);
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") clearConfirm();
});

// ── 렌더 ────────────────────────────────────────────────────
let loaded = null;

/** 진행률은 호출할 때마다 다시 읽으므로, 초기화 후 이 함수만 부르면 화면 전체가 갱신된다. */
function renderHome() {
  const { data, quizData, notesData } = loaded;
  const progress = loadProgress();
  const quizProgress = loadQuizProgress();
  renderProgressSummary(data, progress, quizData, quizProgress);
  renderGlobalLinks(data, progress, quizData, quizProgress);
  renderSets(data, progress, quizData, quizProgress, notesData);
  renderResetZone(data, progress, quizData, quizProgress);
}

// 예상문제·정리 노트는 플래시카드와 별도 데이터라, 실패해도 홈의 나머지 화면은 그대로 보이도록 null로 흘린다.
Promise.all([
  loadData(),
  loadQuizData().catch((err) => {
    console.warn("예상문제 데이터를 불러오지 못했습니다.", err);
    return null;
  }),
  loadNotes().catch((err) => {
    console.warn("정리 노트 데이터를 불러오지 못했습니다.", err);
    return null;
  }),
])
  .then(([data, quizData, notesData]) => {
    loaded = { data, quizData, notesData };
    renderHome();
  })
  .catch((err) => {
    document.getElementById("sets-container").innerHTML =
      `<p class="empty-state">데이터를 불러오지 못했습니다.<br>${err.message}</p>`;
  });
