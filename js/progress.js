import { getSetIdFromCardId, flattenSetCards, getAllCardsFlat, getSubjectNo } from "./data.js";

const STORAGE_KEY = "bda-progress";

/** { [setId]: { [cardId]: "known" | "unknown" } } */
export function loadProgress() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : {};
  } catch (e) {
    console.warn("진행률을 불러오지 못해 초기 상태로 시작합니다.", e);
    return {};
  }
}

export function saveProgress(progress) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(progress));
}

/** 플래시카드 학습 기록을 전부 지운다 (예상문제 기록 bda-quiz는 건드리지 않는다). */
export function resetProgress() {
  localStorage.removeItem(STORAGE_KEY);
}

/** 세트 하나의 학습 기록만 지운다. */
export function resetSetProgress(progress, setId) {
  delete progress[setId];
  saveProgress(progress);
  return progress;
}

export function getCardStatus(progress, cardId) {
  const setId = getSetIdFromCardId(cardId);
  return progress[setId]?.[cardId] ?? null;
}

/** 카드 하나의 상태를 기록하고 저장한다. 항상 원래 속한 세트(id는 cardId에서 역산)에 기록된다. */
export function setCardStatus(progress, cardId, status) {
  const setId = getSetIdFromCardId(cardId);
  if (!progress[setId]) progress[setId] = {};
  progress[setId][cardId] = status;
  saveProgress(progress);
  return progress;
}

function statsForCards(progress, cards) {
  let known = 0;
  let marked = 0;
  for (const card of cards) {
    const status = getCardStatus(progress, card.id);
    if (status === "known") known++;
    if (status !== null) marked++;
  }
  const total = cards.length;
  // marked(= known + unknown)는 진행률에는 쓰지 않고, "지울 기록이 있는가" 판정에만 쓴다.
  return { known, marked, total, percent: total === 0 ? 0 : Math.round((known / total) * 100) };
}

export function getSetStats(progress, set) {
  return statsForCards(progress, flattenSetCards(set));
}

export function getSubjectStats(progress, data, subjectNo) {
  const sets = data.sets.filter((s) => getSubjectNo(s.id) === subjectNo);
  const cards = sets.flatMap((s) => flattenSetCards(s));
  return statsForCards(progress, cards);
}

export function getOverallStats(progress, data) {
  return statsForCards(progress, getAllCardsFlat(data));
}

/** 전체 세트를 통틀어 "모르는 카드"로 표시된 카드만 모은다. */
export function getWrongCards(progress, data) {
  return getAllCardsFlat(data).filter((card) => getCardStatus(progress, card.id) === "unknown");
}
