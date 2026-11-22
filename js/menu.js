// 모든 화면 오른쪽 위에 고정되는 메뉴. 페이지마다 마크업을 복사하지 않도록
// 이 모듈을 import하면 스스로 버튼과 패널을 만들어 붙인다.

const MENU_ITEMS = [
  { href: "/", label: "홈" },
  { href: "/pages/quiz.html", label: "필기 예상문제" },
  { href: "/pages/practical.html", label: "실기 함수 정리" },
  { href: "/pages/study.html?mode=review", label: "전체 오답노트" },
  { href: "/pages/study.html?mode=random", label: "전체 무작위 학습" },
  { href: "/pages/search.html", label: "용어 검색" },
  { href: "/pages/contact.html", label: "문의" },
];

/** 지금 보고 있는 화면에 해당하는 메뉴 항목을 표시해 현재 위치를 알 수 있게 한다. */
function isCurrent(href) {
  const path = location.pathname === "/index.html" ? "/" : location.pathname;
  const [itemPath, itemQuery] = href.split("?");
  if (itemPath !== path) return false;
  if (!itemQuery) return !location.search || itemPath !== "/pages/study.html";
  return location.search.includes(itemQuery);
}

function buildMenu() {
  const wrap = document.createElement("div");
  wrap.className = "site-menu";

  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "site-menu-btn";
  btn.setAttribute("aria-label", "메뉴 열기");
  btn.setAttribute("aria-expanded", "false");
  btn.textContent = "☰";

  const panel = document.createElement("nav");
  panel.className = "site-menu-panel";
  panel.hidden = true;
  panel.setAttribute("aria-label", "사이트 메뉴");

  for (const item of MENU_ITEMS) {
    const link = document.createElement("a");
    link.href = item.href;
    link.textContent = item.label;
    if (isCurrent(item.href)) {
      link.classList.add("current");
      link.setAttribute("aria-current", "page");
    }
    panel.appendChild(link);
  }

  function setOpen(open) {
    panel.hidden = !open;
    btn.setAttribute("aria-expanded", String(open));
    btn.setAttribute("aria-label", open ? "메뉴 닫기" : "메뉴 열기");
  }

  btn.addEventListener("click", (e) => {
    e.stopPropagation();
    setOpen(panel.hidden);
  });

  document.addEventListener("click", (e) => {
    if (!panel.hidden && !panel.contains(e.target) && e.target !== btn) setOpen(false);
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !panel.hidden) {
      setOpen(false);
      btn.focus();
    }
  });

  wrap.append(btn, panel);
  document.body.appendChild(wrap);
}

buildMenu();
