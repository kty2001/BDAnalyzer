import { loadData, getSubjectNo, escapeHtml } from "./data.js";
import { loadProgress, getOverallStats, getSubjectStats, getSetStats, getWrongCards } from "./progress.js";
import { loadQuizData, getQuizSet, getAllQuestionsFlat } from "./quizdata.js";
import { loadNotes, getNote } from "./notedata.js";
import {
  loadQuizProgress,
  getQuizSetStats,
  getQuizOverallStats,
  getWrongQuestions,
} from "./quizprogress.js";
import { registerServiceWorker } from "./pwa.js";

registerServiceWorker();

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
  return `
    <div class="set-track">
      <div class="track-head">
        <span class="track-name">플래시카드</span>
        <span class="track-meta">${stats.total}개 중 ${stats.known}개 학습 (${stats.percent}%)</span>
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

  return `
    <div class="set-track">
      <div class="track-head">
        <span class="track-name">예상문제</span>
        <span class="track-meta">${meta}</span>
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
    const progress = loadProgress();
    const quizProgress = loadQuizProgress();
    renderProgressSummary(data, progress, quizData, quizProgress);
    renderGlobalLinks(data, progress, quizData, quizProgress);
    renderSets(data, progress, quizData, quizProgress, notesData);
  })
  .catch((err) => {
    document.getElementById("sets-container").innerHTML =
      `<p class="empty-state">데이터를 불러오지 못했습니다.<br>${err.message}</p>`;
  });
