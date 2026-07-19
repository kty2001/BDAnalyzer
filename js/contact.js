import { escapeHtml } from "./data.js";
import { loadQuizData, getAllQuestionsFlat } from "./quizdata.js";
import { registerServiceWorker } from "./pwa.js";

registerServiceWorker();

const CONTACT_EMAIL = "hograywm@gmail.com";

const TYPE_LABELS = {
  question: "문제 오류 제보",
  typo: "오타·표현 오류",
  card: "플래시카드 내용 오류",
  bug: "버그 신고",
  suggest: "기능 제안·기타",
};

// 문항 번호를 함께 보내면 어떤 문제인지 바로 찾을 수 있어서, 문제 관련 유형에서만 입력란을 보여준다.
const TYPES_WITH_QUESTION = new Set(["question", "typo"]);

const params = new URLSearchParams(location.search);

const form = document.getElementById("contact-form");
const questionField = document.getElementById("question-field");
const questionIdInput = document.getElementById("question-id");
const questionPreview = document.getElementById("question-preview");
const messageInput = document.getElementById("message");
const noteEl = document.getElementById("contact-note");
const emailLink = document.getElementById("email-link");
const previewSubject = document.getElementById("preview-subject");
const previewBody = document.getElementById("preview-body");

let questionsById = new Map();

function selectedType() {
  return form.querySelector('input[name="type"]:checked').value;
}

/** 입력된 문항 번호에 해당하는 문항(있으면)을 찾는다. */
function findQuestion() {
  const id = questionIdInput.value.trim();
  if (!id) return null;
  return questionsById.get(id) || questionsById.get(`q${id}`) || null;
}

function buildSubject() {
  const type = selectedType();
  // 문항과 무관한 유형(버그·제안 등)에서는 입력란이 숨겨지므로 제목에도 번호를 붙이지 않는다.
  const question = TYPES_WITH_QUESTION.has(type) ? findQuestion() : null;
  const idPart = question ? ` [${question.id}]` : "";
  return `[BDAnalyzer] ${TYPE_LABELS[type]}${idPart}`;
}

function buildBody() {
  const type = selectedType();
  const question = findQuestion();
  const lines = [];

  lines.push(`문의 유형: ${TYPE_LABELS[type]}`);

  if (TYPES_WITH_QUESTION.has(type)) {
    const typed = questionIdInput.value.trim();
    if (question) {
      // 제보 내용을 바로 확인할 수 있도록 문항 정보를 함께 담는다.
      lines.push(`문항 번호: ${question.id}`);
      lines.push(`단원: ${question.unit}`);
      lines.push(`문제: ${question.question}`);
      lines.push(`현재 정답: ${"ABCD"[question.answer]}. ${question.choices[question.answer]}`);
    } else if (typed) {
      lines.push(`문항 번호: ${typed}`);
    }
  }

  lines.push("");
  lines.push("내용:");
  lines.push(messageInput.value.trim() || "(여기에 내용을 적어주세요)");
  lines.push("");
  lines.push("---");
  lines.push(`보낸 화면: ${location.origin}${params.get("from") || "/"}`);

  return lines.join("\n");
}

function mailtoUrl() {
  return `mailto:${CONTACT_EMAIL}?subject=${encodeURIComponent(buildSubject())}&body=${encodeURIComponent(buildBody())}`;
}

function renderQuestionPreview() {
  const type = selectedType();
  questionField.hidden = !TYPES_WITH_QUESTION.has(type);

  const question = findQuestion();
  const typed = questionIdInput.value.trim();

  if (!typed) {
    questionPreview.innerHTML = "";
    return;
  }
  if (!question) {
    questionPreview.innerHTML = `<span class="not-found">해당 번호의 문항을 찾지 못했어요. 번호가 정확하지 않아도 보내실 수 있습니다.</span>`;
    return;
  }
  questionPreview.innerHTML = `
    <div class="found">
      <div class="q-unit">${escapeHtml(question.unit)}</div>
      <div class="q-text">${escapeHtml(question.question)}</div>
      <div class="q-answer">현재 정답: ${"ABCD"[question.answer]}. ${escapeHtml(
    question.choices[question.answer]
  )}</div>
    </div>`;
}

function refresh() {
  renderQuestionPreview();
  const url = mailtoUrl();
  emailLink.href = url;
  previewSubject.textContent = buildSubject();
  previewBody.textContent = buildBody();
}

form.addEventListener("change", refresh);
questionIdInput.addEventListener("input", refresh);
messageInput.addEventListener("input", refresh);

form.addEventListener("submit", (e) => {
  e.preventDefault();
  if (!messageInput.value.trim()) {
    noteEl.textContent = "내용을 적어주세요.";
    messageInput.focus();
    return;
  }
  noteEl.textContent = "메일 앱을 여는 중입니다. 열리지 않으면 아래 주소로 직접 보내주세요.";
  location.href = mailtoUrl();
});

document.getElementById("btn-copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(CONTACT_EMAIL);
    noteEl.textContent = `메일 주소를 복사했습니다: ${CONTACT_EMAIL}`;
  } catch {
    noteEl.textContent = `복사에 실패했어요. 주소를 직접 입력해 주세요: ${CONTACT_EMAIL}`;
  }
});

// 쿼리스트링으로 넘어온 유형/문항 번호를 미리 채워, 퀴즈 화면에서 바로 넘어와도 다시 입력할 필요가 없게 한다.
const typeParam = params.get("type");
if (typeParam && TYPE_LABELS[typeParam]) {
  const radio = form.querySelector(`input[name="type"][value="${typeParam}"]`);
  if (radio) radio.checked = true;
}
const qParam = params.get("q");
if (qParam) questionIdInput.value = qParam;

refresh();

// 문항 정보는 제보를 돕는 부가 기능이라, 로드에 실패해도 문의 자체는 그대로 보낼 수 있게 둔다.
loadQuizData()
  .then((data) => {
    questionsById = new Map(getAllQuestionsFlat(data).map((q) => [q.id, q]));
    refresh();
  })
  .catch(() => {
    questionPreview.innerHTML = "";
  });
