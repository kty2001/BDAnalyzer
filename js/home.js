import { loadData, getSubjectNo, escapeHtml } from "./data.js";
import { loadProgress, getOverallStats, getSubjectStats, getSetStats, getWrongCards } from "./progress.js";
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
