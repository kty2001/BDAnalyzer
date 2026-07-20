const QUIZ_URL = "/data/quiz.json";

let cachedQuiz = null;
let loadingPromise = null;

/** quiz.json을 fetch해서 모듈 스코프에 캐시한다 (flashcards.json과 별도 파일이라 로더도 분리). */
export function loadQuizData() {
  if (cachedQuiz) return Promise.resolve(cachedQuiz);
  if (loadingPromise) return loadingPromise;

  loadingPromise = fetch(QUIZ_URL)
    .then((res) => {
      if (!res.ok) throw new Error(`quiz.json 로드 실패: ${res.status}`);
      return res.json();
    })
    .then((data) => {
      cachedQuiz = data;
      return data;
    });

  return loadingPromise;
}

export function getQuizSet(data, setId) {
  return data.sets.find((s) => s.id === setId) || null;
}

/** 전체 세트의 문항을 하나의 배열로 펼친다. 문항에 setId가 이미 들어있어 별도 가공은 필요 없다. */
export function getAllQuestionsFlat(data) {
  return data.sets.flatMap((s) => s.questions);
}

export function getQuestionsBySubject(data, subjectNo) {
  return data.sets
    .filter((s) => s.id.split("-")[0] === subjectNo)
    .flatMap((s) => s.questions);
}

/** 과목 번호 -> { no, name, sets[] } (홈/필터에서 과목 단위로 묶을 때 사용). */
export function quizSubjectGroups(data) {
  const order = [];
  const bySubject = new Map();
  for (const set of data.sets) {
    const no = set.id.split("-")[0];
    if (!bySubject.has(no)) {
      bySubject.set(no, { no, name: set.subject, sets: [] });
      order.push(no);
    }
    bySubject.get(no).sets.push(set);
  }
  return order.map((no) => bySubject.get(no));
}
