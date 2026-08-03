import { escapeHtml } from "./data.js";
import { loadNotes, getNote, getAdjacentNotes } from "./notedata.js";
import { registerServiceWorker } from "./pwa.js";

registerServiceWorker();

const params = new URLSearchParams(location.search);
const setId = params.get("set");

const titleEl = document.getElementById("page-title");
const appEl = document.getElementById("note-app");

// 노트 본문에서 허용하는 인라인 서식은 **굵게** 하나뿐이다.
// 이스케이프를 먼저 하므로 원자료에 <, > 가 들어 있어도 태그로 해석되지 않는다.
function inline(text) {
  return escapeHtml(text).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
}

/** level 0/1 평면 배열을 중첩 <ul>로 만든다 (하위 항목은 직전 상위 항목 안에 들어간다). */
function listHtml(items) {
  let html = "";
  let itemOpen = false;
  let inSub = false;

  for (const item of items) {
    if (item.level === 0) {
      if (inSub) {
        html += "</ul>";
        inSub = false;
      }
      if (itemOpen) html += "</li>";
      html += `<li>${inline(item.text)}`;
      itemOpen = true;
    } else {
      if (!inSub) {
        html += '<ul class="note-sublist">';
        inSub = true;
      }
      html += `<li>${inline(item.text)}</li>`;
    }
  }

  if (inSub) html += "</ul>";
  if (itemOpen) html += "</li>";
  return `<ul class="note-list">${html}</ul>`;
}

function tableHtml(block) {
  const head = block.headers.map((cell) => `<th>${inline(cell)}</th>`).join("");
  const body = block.rows
    .map((row) => `<tr>${row.map((cell) => `<td>${inline(cell)}</td>`).join("")}</tr>`)
    .join("");
  // 표는 단어 수에 따라 가로로 넘칠 수 있어, 페이지 대신 표만 가로 스크롤되게 감싼다.
  return `
    <div class="note-table-wrap">
      <table class="note-table">
        <thead><tr>${head}</tr></thead>
        <tbody>${body}</tbody>
      </table>
    </div>`;
}

function blockHtml(block) {
  switch (block.type) {
    case "p":
      return `<p class="note-p">${inline(block.text)}</p>`;
    case "list":
      return listHtml(block.items);
    case "table":
      return tableHtml(block);
    case "tip":
      return `
        <div class="note-tip">
          <span class="tip-label">${escapeHtml(block.label)}</span>
          <span class="tip-text">${inline(block.text)}</span>
        </div>`;
    default:
      return "";
  }
}

function sectionAnchor(index) {
  return `note-sec-${index + 1}`;
}

function sectionNo(index) {
  return String(index + 1).padStart(2, "0");
}

/** 목차: 섹션이 14개인 단원(3-2)까지 스캔되도록 번호를 붙인 세로 목록. 기본은 접어 둔다. */
function tocHtml(note) {
  const items = note.sections
    .map(
      (section, i) => `
        <li>
          <a href="#${sectionAnchor(i)}">
            <span class="toc-no">${sectionNo(i)}</span>${escapeHtml(section.title)}
          </a>
        </li>`
    )
    .join("");
  return `
    <details class="note-toc">
      <summary>목차 <span class="toc-count">${note.sections.length}개 섹션</span></summary>
      <ol class="toc-list">${items}</ol>
    </details>`;
}

/**
 * 섹션은 <details>로 접는다. 한 화면에 제목만 늘어놓아 단원 구조를 먼저 보이게 하려는 것이며,
 * 자바스크립트 없이도 열고 닫히고 키보드로 다룰 수 있어 native 요소를 그대로 쓴다.
 * 처음 들어오면 전부 접힌 상태로 시작한다 (단원 목차를 먼저 보고 필요한 섹션만 연다).
 */
function sectionHtml(section, i) {
  return `
    <details class="note-section" id="${sectionAnchor(i)}">
      <summary class="note-section-head">
        <span class="sec-no">${sectionNo(i)}</span>
        <span class="sec-title">${escapeHtml(section.title)}</span>
      </summary>
      <div class="note-section-body">${section.blocks.map(blockHtml).join("")}</div>
    </details>`;
}

function footerHtml(note, data) {
  const setParam = encodeURIComponent(note.id);
  const { prev, next } = getAdjacentNotes(data, note.id);
  const prevLink = prev
    ? `<a class="btn" href="/pages/note.html?set=${encodeURIComponent(prev.id)}">← ${escapeHtml(prev.title)}</a>`
    : "";
  const nextLink = next
    ? `<a class="btn" href="/pages/note.html?set=${encodeURIComponent(next.id)}">${escapeHtml(next.title)} →</a>`
    : "";
  const adjacent = prevLink || nextLink ? `<div class="note-adjacent">${prevLink}${nextLink}</div>` : "";

  // 노트를 읽었으면 같은 단원의 암기/문제 풀이로 바로 이어갈 수 있게 한다.
  return `
    <div class="note-footer">
      <div class="note-next-step">
        <span class="next-label">이어서 학습하기</span>
        <div class="next-actions">
          <a class="btn btn-primary" href="/pages/study.html?set=${setParam}">플래시카드 학습</a>
          <a class="btn" href="/pages/quiz.html?set=${setParam}">예상문제 풀기</a>
        </div>
      </div>
      ${adjacent}
    </div>`;
}

function render(note, data) {
  document.title = `${note.title} 정리 노트 - BDAnalyzer`;
  titleEl.textContent = `${note.title} · 정리 노트`;

  appEl.innerHTML = `
    <div class="note-meta">${escapeHtml(note.subject)}</div>
    ${tocHtml(note)}
    <div class="note-controls">
      <button type="button" class="btn btn-small" id="toggle-all">모두 펼치기</button>
    </div>
    <div class="note-sections">${note.sections.map(sectionHtml).join("")}</div>
    ${footerHtml(note, data)}
  `;

  bindSectionControls();
}

/** 접힌 섹션은 앵커 이동·본문 검색이 막히므로, 여는 경로를 직접 만들어 준다. */
function bindSectionControls() {
  const sections = Array.from(appEl.querySelectorAll("details.note-section"));
  if (!sections.length) return;

  function openAndScroll(target) {
    if (!target) return false;
    target.open = true;
    target.scrollIntoView({ block: "start" });
    return true;
  }

  // 목차 링크: 대상 섹션이 접혀 있으면 앵커만으로는 스크롤되지 않으므로 열고 이동한다.
  for (const link of appEl.querySelectorAll(".toc-list a")) {
    link.addEventListener("click", (e) => {
      const hash = link.getAttribute("href");
      if (openAndScroll(document.getElementById(hash.slice(1)))) {
        e.preventDefault();
        history.replaceState(null, "", hash);
      }
    });
  }

  // 통째로 읽거나 Ctrl+F로 찾을 때를 위한 전체 펼치기.
  const toggleBtn = document.getElementById("toggle-all");
  function syncLabel() {
    toggleBtn.textContent = sections.every((s) => s.open) ? "모두 접기" : "모두 펼치기";
  }
  toggleBtn.addEventListener("click", () => {
    const shouldOpen = sections.some((s) => !s.open);
    for (const s of sections) s.open = shouldOpen;
    syncLabel();
  });
  for (const s of sections) s.addEventListener("toggle", syncLabel);
  syncLabel();

  // 다른 화면에서 #note-sec-3 형태로 들어온 경우 해당 섹션을 열어 준다.
  if (location.hash) {
    openAndScroll(document.getElementById(decodeURIComponent(location.hash.slice(1))));
  }
}

function renderEmpty(message) {
  appEl.innerHTML = `
    <div class="empty-state">
      <p>${escapeHtml(message)}</p>
      <a class="btn btn-primary" href="/">홈으로</a>
    </div>`;
}

if (!setId) {
  renderEmpty("단원을 찾을 수 없어요. 홈에서 다시 시도해 주세요.");
} else {
  loadNotes()
    .then((data) => {
      const note = getNote(data, setId);
      if (!note) {
        // 노트는 단원마다 순차적으로 작성 중이라, 아직 없는 단원일 수 있다.
        renderEmpty("이 단원의 정리 노트는 아직 준비 중이에요.");
        return;
      }
      render(note, data);
    })
    .catch((err) => {
      renderEmpty(`노트를 불러오지 못했습니다: ${err.message}`);
    });
}
