const DATA_URL = "/data/flashcards.json";

let cachedData = null;
let loadingPromise = null;

/** flashcards.json을 fetch해서 모듈 스코프에 캐시한다 (같은 페이지 안에서는 한 번만 요청). */
export function loadData() {
  if (cachedData) return Promise.resolve(cachedData);
  if (loadingPromise) return loadingPromise;

  loadingPromise = fetch(DATA_URL)
    .then((res) => {
      if (!res.ok) throw new Error(`flashcards.json 로드 실패: ${res.status}`);
      return res.json();
    })
    .then((data) => {
      cachedData = data;
      return data;
    });

  return loadingPromise;
}

export function getSet(data, setId) {
  return data.sets.find((s) => s.id === setId) || null;
}

export function getSubjectNo(setId) {
  return setId.split("-")[0];
}

export function getSetIdFromCardId(cardId) {
  const parts = cardId.split("-");
  return `${parts[0]}-${parts[1]}`;
}

/** 세트 하나의 모든 섹션을 펼쳐 카드 배열로 만든다. */
export function flattenSetCards(set) {
  const cards = [];
  for (const section of set.sections) {
    for (const card of section.cards) {
      cards.push({
        ...card,
        section: section.title,
        setId: set.id,
        setTitle: set.title,
        subject: set.subject,
      });
    }
  }
  return cards;
}

/** 전체 세트의 모든 카드를 하나의 배열로 펼친다. */
export function getAllCardsFlat(data) {
  const cards = [];
  for (const set of data.sets) {
    cards.push(...flattenSetCards(set));
  }
  return cards;
}

const ESCAPE_MAP = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

/** 카드 텍스트에 <, > 같은 문자가 그대로 들어있어(예: "왜도<0") innerHTML에 꽂기 전 반드시 이스케이프한다. */
export function escapeHtml(str) {
  return String(str).replace(/[&<>"']/g, (ch) => ESCAPE_MAP[ch]);
}

export function shuffle(array) {
  const result = array.slice();
  for (let i = result.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [result[i], result[j]] = [result[j], result[i]];
  }
  return result;
}
