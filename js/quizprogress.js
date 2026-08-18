import { getAllQuestionsFlat } from "./quizdata.js";

// 플래시카드 진행률(bda-progress)과 성격이 달라(정답/오답 기록) 키를 분리한다.
const STORAGE_KEY = "bda-quiz";

/** { [setId]: { [questionId]: "correct" | "wrong" } } */
export function loadQuizProgress() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : {};
  } catch (e) {
    console.warn("풀이 기록을 불러오지 못해 초기 상태로 시작합니다.", e);
    return {};
  }
}

export function saveQuizProgress(progress) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(progress));
}

// 문항 객체에 setId가 들어있으므로 id 문자열을 파싱하지 않고 그대로 쓴다.
export function getQuestionStatus(progress, question) {
  return progress[question.setId]?.[question.id] ?? null;
}

export function setQuestionStatus(progress, question, status) {
  if (!progress[question.setId]) progress[question.setId] = {};
  progress[question.setId][question.id] = status;
  saveQuizProgress(progress);
  return progress;
}

function statsForQuestions(progress, questions) {
  let correct = 0;
  let wrong = 0;
  for (const q of questions) {
    const status = getQuestionStatus(progress, q);
    if (status === "correct") correct++;
    else if (status === "wrong") wrong++;
  }
  const total = questions.length;
  const solved = correct + wrong;
  return {
    correct,
    wrong,
    solved,
    total,
    percent: total === 0 ? 0 : Math.round((solved / total) * 100),
    accuracy: solved === 0 ? 0 : Math.round((correct / solved) * 100),
  };
}

export function getQuizSetStats(progress, set) {
  return statsForQuestions(progress, set.questions);
}

export function getQuizOverallStats(progress, data) {
  return statsForQuestions(progress, getAllQuestionsFlat(data));
}

/** 마지막 풀이에서 틀린 것으로 기록된 문항만 모은다. */
export function getWrongQuestions(progress, questions) {
  return questions.filter((q) => getQuestionStatus(progress, q) === "wrong");
}

/** 예상문제 풀이 기록을 전부 지운다 (플래시카드 기록 bda-progress는 건드리지 않는다). */
export function resetQuizProgress() {
  localStorage.removeItem(STORAGE_KEY);
}

/** 세트 하나의 풀이 기록만 지운다. */
export function resetQuizSetProgress(progress, setId) {
  delete progress[setId];
  saveQuizProgress(progress);
  return progress;
}
