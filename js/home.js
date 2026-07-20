import { loadData, getSubjectNo, escapeHtml } from "./data.js";
import { loadProgress, getOverallStats, getSubjectStats, getSetStats, getWrongCards } from "./progress.js";
import { loadQuizData, getAllQuestionsFlat } from "./quizdata.js";
import { loadQuizProgress, getQuizOverallStats, getWrongQuestions } from "./quizprogress.js";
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

function renderProgressSummary(data, progress) {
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

  el.innerHTML = `
    <div class="overall">전체 ${overall.total}개 중 ${overall.known}개 학습 (${overall.percent}%)</div>
    <div class="progress-bar"><span style="width:${overall.percent}%"></span></div>
    ${subjectRows}
  `;
}

function renderReviewLink(data, progress) {
  const wrongCount = getWrongCards(progress, data).length;
  const link = document.getElementById("review-link");
  link.textContent = wrongCount > 0 ? `전체 오답노트 (${wrongCount})` : "전체 오답노트 (없음)";
}

function renderSets(data, progress) {
  const container = document.getElementById("sets-container");
  const groups = subjectGroups(data);

  container.innerHTML = groups
    .map((g) => {
      const setCards = g.sets
        .map((set) => {
          const stats = getSetStats(progress, set);
          return `
            <div class="set-card">
              <div class="set-title">${escapeHtml(set.title)}</div>
              <div class="set-meta">${stats.total}개 카드 · ${stats.known}개 학습 (${stats.percent}%)</div>
              <div class="set-actions">
                <a class="btn btn-primary" href="/pages/study.html?set=${encodeURIComponent(set.id)}">학습</a>
                <a class="btn" href="/pages/list.html?set=${encodeURIComponent(set.id)}">목록 보기</a>
              </div>
            </div>`;
        })
        .join("");
      return `
        <div class="subject-group">
          <h2>${escapeHtml(g.name)}</h2>
          ${setCards}
        </div>`;
    })
    .join("");
}

function renderQuizEntry(quizData) {
  const quizProgress = loadQuizProgress();
  const stats = getQuizOverallStats(quizProgress, quizData);
  const wrongCount = getWrongQuestions(quizProgress, getAllQuestionsFlat(quizData)).length;

  document.getElementById("quiz-entry-meta").textContent =
    stats.solved === 0
      ? `${stats.total}문항 · 아직 풀지 않았어요`
      : `${stats.total}문항 중 ${stats.solved}문항 풀이 (정답률 ${stats.accuracy}%)`;

  const wrongLink = document.getElementById("quiz-wrong-link");
  wrongLink.textContent = wrongCount > 0 ? `틀린 문제만 (${wrongCount})` : "틀린 문제만 (없음)";
}

loadData()
  .then((data) => {
    const progress = loadProgress();
    renderProgressSummary(data, progress);
    renderReviewLink(data, progress);
    renderSets(data, progress);
  })
  .catch((err) => {
    document.getElementById("sets-container").innerHTML =
      `<p class="empty-state">데이터를 불러오지 못했습니다.<br>${err.message}</p>`;
  });

// 예상문제는 플래시카드와 별도 데이터라, 실패해도 홈의 나머지 화면은 그대로 보이도록 분리해서 로드한다.
loadQuizData()
  .then(renderQuizEntry)
  .catch(() => {
    document.getElementById("quiz-entry-meta").textContent = "문제 데이터를 불러오지 못했습니다.";
  });
