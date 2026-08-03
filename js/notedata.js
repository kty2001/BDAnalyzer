const NOTES_URL = "/data/notes.json";

let cachedNotes = null;
let loadingPromise = null;

/** notes.json을 fetch해서 모듈 스코프에 캐시한다 (같은 페이지 안에서는 한 번만 요청). */
export function loadNotes() {
  if (cachedNotes) return Promise.resolve(cachedNotes);
  if (loadingPromise) return loadingPromise;

  loadingPromise = fetch(NOTES_URL)
    .then((res) => {
      if (!res.ok) throw new Error(`notes.json 로드 실패: ${res.status}`);
      return res.json();
    })
    .then((data) => {
      cachedNotes = data;
      return data;
    });

  return loadingPromise;
}

/** 노트는 단원마다 순차적으로 작성하므로, 아직 없는 단원은 null이 정상이다. */
export function getNote(data, setId) {
  if (!data) return null;
  return data.notes.find((n) => n.id === setId) || null;
}

/** 노트 목록에서의 앞뒤 단원 (원자료에 쓰인 순서 = 과목/단원 순서). */
export function getAdjacentNotes(data, setId) {
  const index = data.notes.findIndex((n) => n.id === setId);
  if (index < 0) return { prev: null, next: null };
  return {
    prev: data.notes[index - 1] || null,
    next: data.notes[index + 1] || null,
  };
}
