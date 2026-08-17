import { shuffle, escapeHtml } from "./data.js";
import {
  loadQuizData,
  getQuizSet,
  getAllQuestionsFlat,
  getQuestionsBySubject,
  quizSubjectGroups,
} from "./quizdata.js";
import {
  loadQuizProgress,
  setQuestionStatus,
  getWrongQuestions,
} from "./quizprogress.js";
import { registerServiceWorker } from "./pwa.js";

registerServiceWorker();

const params = new URLSearchParams(location.search);
const setId = params.get("set");
const subjectNo = params.get("subject");
const mode = params.get("mode"); // null | "wrong"

const CHOICE_LABELS = ["A", "B", "C", "D"];

const appEl = document.getElementById("quiz-app");
const titleEl = document.getElementById("page-title");
const filterEl = document.getElementById("quiz-filter");
const modeLinksEl = document.getElementById("mode-links");

let progress = loadQuizProgress();

const state = {
  deck: [],
  index: 0,
  selected: null, // 사용자가 고른 선택지 인덱스 (채점 전이면 null)
  finished: false,
  sessionResults: new Map(), // questionId -> true(정답) | false(오답)
};

/** 현재 필터(전체/과목/단원)에 해당하는 문항과 화면 제목을 만든다. */
function buildScope(data) {
  if (setId) {
    const set = getQuizSet(data, setId);
    if (!set) return null;
    return { questions: set.questions, title: set.title };
  }
  if (subjectNo) {
    const questions = getQuestionsBySubject(data, subjectNo);
    if (questions.length === 0) return null;
    return { questions, title: `${questions[0].subject} 전체` };
  }
  return { questions: getAllQuestionsFlat(data), title: "예상문제 전체" };
}

function currentFilterValue() {
  if (setId) return `set:${setId}`;
  if (subjectNo) return `subject:${subjectNo}`;
  return "all";
}

function linkForFilter(value, wrongOnly) {
  const search = new URLSearchParams();
  if (value.startsWith("set:")) search.set("set", value.slice(4));
  else if (value.startsWith("subject:")) search.set("subject", value.slice(8));
  if (wrongOnly) search.set("mode", "wrong");
  const qs = search.toString();
  return `/pages/quiz.html${qs ? `?${qs}` : ""}`;
}

function renderFilter(data) {
  const groups = quizSubjectGroups(data);
  const current = currentFilterValue();
  const options = groups
    .map((g) => {
      const unitOptions = g.sets
        .map(
          (s) =>
            `<option value="set:${escapeHtml(s.id)}" ${current === `set:${s.id}` ? "selected" : ""}>${escapeHtml(
              s.title
            )} (${s.questions.length})</option>`
        )
        .join("");
      return `
        <optgroup label="${escapeHtml(g.name)}">
          <option value="subject:${escapeHtml(g.no)}" ${current === `subject:${g.no}` ? "selected" : ""}>${escapeHtml(
        g.name
      )} 전체</option>
          ${unitOptions}
        </optgroup>`;
    })
    .join("");

  filterEl.innerHTML = `
    <label class="visually-hidden" for="scope-select">문제 범위 선택</label>
    <select id="scope-select">
      <option value="all" ${current === "all" ? "selected" : ""}>전체 문제 (${getAllQuestionsFlat(data).length})</option>
      ${options}
    </select>`;

  document.getElementById("scope-select").addEventListener("change", (e) => {
    // 범위를 바꾸면 풀던 세션은 버리고 새로 시작한다 (진행 상황은 이미 localStorage에 기록됨).
    location.href = linkForFilter(e.target.value, mode === "wrong");
  });
}

function renderModeLinks() {
  const value = currentFilterValue();
  modeLinksEl.innerHTML = `
    <a href="${linkForFilter(value, false)}" class="${mode !== "wrong" ? "active" : ""}">전체 풀기</a>
    <a href="${linkForFilter(value, true)}" class="${mode === "wrong" ? "active" : ""}">틀린 문제만</a>
  `;
}

function currentQuestion() {
  return state.deck[state.index];
}

function selectChoice(choiceIndex) {
  if (state.selected !== null) return; // 이미 채점된 문항은 다시 고를 수 없다
  const question = currentQuestion();
  const isCorrect = choiceIndex === question.answer;
  state.selected = choiceIndex;
  progress = setQuestionStatus(progress, question, isCorrect ? "correct" : "wrong");
  state.sessionResults.set(question.id, isCorrect);
  render();
}

function goNext() {
  if (state.index < state.deck.length - 1) {
    state.index++;
    state.selected = null;
  } else {
    state.finished = true;
  }
  render();
}

function reshuffle() {
  state.deck = shuffle(state.deck);
  state.index = 0;
  state.selected = null;
  state.finished = false;
  render();
}

function retryWrongOnly() {
  const wrongIds = [...state.sessionResults.entries()].filter(([, ok]) => !ok).map(([id]) => id);
  state.deck = state.deck.filter((q) => wrongIds.includes(q.id));
  state.index = 0;
  state.selected = null;
  state.finished = false;
  state.sessionResults = new Map();
  render();
}

function renderEmpty(message) {
  appEl.innerHTML = `
    <div class="empty-state">
      <p>${escapeHtml(message)}</p>
      <a class="btn btn-primary" href="/">홈으로</a>
    </div>`;
}

function renderFinished() {
  const results = [...state.sessionResults.values()];
  const correct = results.filter(Boolean).length;
  const wrong = results.length - correct;
  const accuracy = results.length === 0 ? 0 : Math.round((correct / results.length) * 100);

  appEl.innerHTML = `
    <div class="summary-box">
      <div class="score">${correct} / ${results.length} 정답 (${accuracy}%)</div>
      <div class="summary-meta">정답 ${correct}문항 · 오답 ${wrong}문항</div>
      <div class="summary-actions">
        ${wrong > 0 ? `<button class="btn btn-dontknow" id="btn-retry-wrong">틀린 문제만 다시 풀기</button>` : ""}
        <a class="btn btn-primary" href="/">홈으로</a>
      </div>
    </div>`;

  const retryBtn = document.getElementById("btn-retry-wrong");
  if (retryBtn) retryBtn.addEventListener("click", retryWrongOnly);
}

function render() {
  if (state.deck.length === 0) {
    renderEmpty(
      mode === "wrong"
        ? "이 범위에는 틀린 것으로 기록된 문제가 없어요."
        : "표시할 문제가 없어요."
    );
    return;
  }

  if (state.finished) {
    renderFinished();
    return;
  }

  const question = currentQuestion();
  const answered = state.selected !== null;
  const sessionResults = [...state.sessionResults.values()];
  const correctCount = sessionResults.filter(Boolean).length;
  const wrongCount = sessionResults.length - correctCount;

  const choices = question.choices
    .map((choice, i) => {
      let cls = "quiz-choice";
      if (answered && i === question.answer) cls += " correct";
      else if (answered && i === state.selected) cls += " wrong";
      return `
        <button class="${cls}" data-choice="${i}" ${answered ? "disabled" : ""}>
          <span class="choice-label">${CHOICE_LABELS[i]}</span>
          <span class="choice-text">${escapeHtml(choice)}</span>
        </button>`;
    })
    .join("");

  const isCorrect = answered && state.selected === question.answer;

  appEl.innerHTML = `
    <div class="study-header">
      <span>${state.index + 1} / ${state.deck.length} · 정답 ${correctCount} / 오답 ${wrongCount}</span>
      <button class="btn" id="btn-shuffle">셔플</button>
    </div>
    <div class="quiz-card">
      <div class="quiz-section">${escapeHtml(question.unit)} · ${escapeHtml(question.section || "")}</div>
      <div class="quiz-question">${escapeHtml(question.question)}</div>
      <div class="quiz-choices">${choices}</div>
    </div>
    ${
      answered
        ? `<div class="quiz-explanation ${isCorrect ? "is-correct" : "is-wrong"}">
             <div class="verdict">${isCorrect ? "정답입니다" : `오답입니다 · 정답은 ${CHOICE_LABELS[question.answer]}`}</div>
             <div class="explanation-text">${escapeHtml(question.explanation)}</div>
           </div>`
        : ""
    }
    <div class="study-nav quiz-nav">
      ${
        answered
          ? `<button class="btn btn-primary" id="btn-next">${
              state.index === state.deck.length - 1 ? "결과 보기" : "다음 문제"
            }</button>`
          : `<button class="btn" id="btn-skip">건너뛰기</button>`
      }
    </div>
    <div class="report-link">
      <a href="/pages/contact.html?type=question&q=${encodeURIComponent(question.id)}&from=${encodeURIComponent(
    location.pathname + location.search
  )}">이 문제에 오류가 있나요?</a>
    </div>
  `;

  for (const btn of appEl.querySelectorAll(".quiz-choice")) {
    btn.addEventListener("click", () => selectChoice(Number(btn.dataset.choice)));
  }
  document.getElementById("btn-shuffle").addEventListener("click", reshuffle);
  const nextBtn = document.getElementById("btn-next");
  if (nextBtn) nextBtn.addEventListener("click", goNext);
  const skipBtn = document.getElementById("btn-skip");
  if (skipBtn) skipBtn.addEventListener("click", goNext);
}

document.addEventListener("keydown", (e) => {
  if (state.finished || state.deck.length === 0) return;
  if (state.selected === null && ["Digit1", "Digit2", "Digit3", "Digit4"].includes(e.code)) {
    e.preventDefault();
    selectChoice(Number(e.code.slice(-1)) - 1);
  } else if (state.selected !== null && (e.code === "Enter" || e.code === "Space" || e.code === "ArrowRight")) {
    e.preventDefault();
    goNext();
  }
});

loadQuizData()
  .then((data) => {
    const scope = buildScope(data);
    if (scope === null) {
      renderEmpty("잘못된 문제 링크예요. 홈에서 다시 시도해 주세요.");
      return;
    }

    renderFilter(data);
    renderModeLinks();
    titleEl.textContent = mode === "wrong" ? `${scope.title} · 틀린 문제만` : scope.title;

    state.deck = mode === "wrong" ? getWrongQuestions(progress, scope.questions) : scope.questions;
    render();
  })
  .catch((err) => {
    renderEmpty(`문제 데이터를 불러오지 못했습니다: ${err.message}`);
  });
