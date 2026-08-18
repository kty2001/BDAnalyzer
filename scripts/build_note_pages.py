"""notes.json -> pages/note/*.html + pages/notes.html + sitemap.xml

정리 노트를 빌드 시점에 정적 HTML로 굽는다.

기존 화면은 notes.json을 받아 js/note.js가 클라이언트에서 렌더했다. 그래서 배포된 HTML에는
`불러오는 중...`만 있고 노트 3만여 자가 색인 코퍼스에 잡히지 않았다. 렌더를 여기로 옮기고
js/note.js에는 아코디언 조작만 남긴다 — 렌더러가 둘로 갈라지지 않게 하려는 선택이다.

블록 -> HTML 규칙은 js/note.js의 것을 그대로 옮겼다. 특히 inline()은 **이스케이프를 먼저 하고
그다음 `**`만 <strong>으로** 바꾼다. 노트 본문에 `왜도<0` 같은 문자가 있어 순서가 바뀌면 태그로
해석된다.

build_quiz.py/build_notes.py와 같은 정책: 검증 실패 시 파일을 하나도 쓰지 않고 종료 코드 1로 끝낸다.
절반만 생성되면 sitemap과 실제 페이지가 어긋난 채 배포된다.
"""

import html
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "notes.json"
NOTE_DIR = ROOT / "pages" / "note"
HUB = ROOT / "pages" / "notes.html"
SITEMAP = ROOT / "sitemap.xml"

SITE = "https://bdanalyzer.tyoujungzz.workers.dev"

# 호스트가 .html 요청을 확장자 없는 경로로 307 리다이렉트한다. 링크·canonical·sitemap은
# 전부 정규형(확장자 없음)을 써서 불필요한 리다이렉트를 만들지 않는다.
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")


class BuildError(Exception):
    pass


def inline(text):
    """이스케이프 먼저, 그다음 **굵게**만 태그로. 순서를 바꾸면 안 된다."""
    return BOLD_RE.sub(r"<strong>\1</strong>", html.escape(str(text), quote=False))


def esc(text):
    return html.escape(str(text), quote=True)


def list_html(items):
    """level 0/1 평면 배열을 중첩 <ul>로 (js/note.js listHtml과 같은 규칙)."""
    out = []
    item_open = False
    in_sub = False
    for item in items:
        if item.get("level", 0) == 0:
            if in_sub:
                out.append("</ul>")
                in_sub = False
            if item_open:
                out.append("</li>")
            out.append(f"<li>{inline(item['text'])}")
            item_open = True
        else:
            if not in_sub:
                out.append('<ul class="note-sublist">')
                in_sub = True
            out.append(f"<li>{inline(item['text'])}</li>")
    if in_sub:
        out.append("</ul>")
    if item_open:
        out.append("</li>")
    return f'<ul class="note-list">{"".join(out)}</ul>'


def table_html(block):
    head = "".join(f"<th>{inline(c)}</th>" for c in block["headers"])
    body = "".join(
        "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>" for row in block["rows"]
    )
    return (
        '<div class="note-table-wrap"><table class="note-table">'
        f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody>"
        "</table></div>"
    )


def block_html(block):
    kind = block["type"]
    if kind == "p":
        return f'<p class="note-p">{inline(block["text"])}</p>'
    if kind == "list":
        return list_html(block["items"])
    if kind == "table":
        return table_html(block)
    if kind == "tip":
        return (
            '<div class="note-tip">'
            f'<span class="tip-label">{esc(block["label"])}</span>'
            f'<span class="tip-text">{inline(block["text"])}</span>'
            "</div>"
        )
    raise BuildError(f"알 수 없는 블록 타입: {kind}")


def toc_html(note):
    items = "".join(
        f'<li><a href="#note-sec-{i + 1}">'
        f'<span class="toc-no">{i + 1:02d}</span>{esc(s["title"])}</a></li>'
        for i, s in enumerate(note["sections"])
    )
    return (
        '<details class="note-toc"><summary>목차 '
        f'<span class="toc-count">{len(note["sections"])}개 섹션</span></summary>'
        f'<ol class="toc-list">{items}</ol></details>'
    )


def section_html(section, i):
    body = "".join(block_html(b) for b in section["blocks"])
    return (
        f'<details class="note-section" id="note-sec-{i + 1}">'
        '<summary class="note-section-head">'
        f'<span class="sec-no">{i + 1:02d}</span>'
        f'<span class="sec-title">{esc(section["title"])}</span>'
        "</summary>"
        f'<div class="note-section-body">{body}</div>'
        "</details>"
    )


def footer_html(note, prev_note, next_note):
    prev_link = (
        f'<a class="btn" href="/pages/note/{prev_note["id"]}">← {esc(prev_note["title"])}</a>'
        if prev_note
        else ""
    )
    next_link = (
        f'<a class="btn" href="/pages/note/{next_note["id"]}">{esc(next_note["title"])} →</a>'
        if next_note
        else ""
    )
    adjacent = (
        f'<div class="note-adjacent">{prev_link}{next_link}</div>' if prev_link or next_link else ""
    )
    return (
        '<div class="note-footer"><div class="note-next-step">'
        '<span class="next-label">이어서 학습하기</span><div class="next-actions">'
        f'<a class="btn btn-primary" href="/pages/study.html?set={note["id"]}">플래시카드 학습</a>'
        f'<a class="btn" href="/pages/quiz.html?set={note["id"]}">예상문제 풀기</a>'
        f"</div></div>{adjacent}</div>"
    )


def summarize(note):
    """meta description용 한 줄 요약. 섹션 제목을 이어 붙여 페이지마다 다르게 만든다."""
    titles = " · ".join(s["title"] for s in note["sections"][:4])
    text = f"{note['title']} 정리 노트. {titles} 등 {len(note['sections'])}개 섹션의 핵심 개념을 표와 흐름으로 정리했습니다."
    return text[:155]


def note_page(note, prev_note, next_note):
    url = f"{SITE}/pages/note/{note['id']}"
    title = f"{note['title']} 정리 노트 - 빅데이터분석기사"
    desc = summarize(note)
    sections = "".join(section_html(s, i) for i, s in enumerate(note["sections"]))

    ld_article = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": f"{note['title']} 정리 노트",
        "description": desc,
        "inLanguage": "ko",
        "url": url,
        "articleSection": note["subject"],
        "isAccessibleForFree": True,
    }
    ld_crumb = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "홈", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "정리 노트", "item": f"{SITE}/pages/notes"},
            {"@type": "ListItem", "position": 3, "name": note["title"], "item": url},
        ],
    }

    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}" />
<link rel="canonical" href="{url}" />
<meta name="theme-color" content="#3457d5" />
<meta property="og:type" content="article" />
<meta property="og:title" content="{esc(title)}" />
<meta property="og:description" content="{esc(desc)}" />
<meta property="og:url" content="{url}" />
<meta property="og:locale" content="ko_KR" />
<meta name="twitter:card" content="summary" />
<link rel="manifest" href="/manifest.webmanifest" />
<link rel="stylesheet" href="/css/style.css" />
<script type="application/ld+json">
{json.dumps(ld_article, ensure_ascii=False, indent=2)}
</script>
<script type="application/ld+json">
{json.dumps(ld_crumb, ensure_ascii=False, indent=2)}
</script>
</head>
<body>
<div class="container">
  <div class="topbar">
    <h1 id="page-title">{esc(note["title"])} · 정리 노트</h1>
    <a class="btn back-link" href="/">홈으로</a>
  </div>
  <div id="note-app">
    <nav class="note-crumb"><a href="/">홈</a> › <a href="/pages/notes">정리 노트</a></nav>
    <div class="note-meta">{esc(note["subject"])}</div>
    {toc_html(note)}
    <div class="note-controls">
      <button type="button" class="btn btn-small" id="toggle-all">모두 펼치기</button>
    </div>
    <div class="note-sections">{sections}</div>
    {footer_html(note, prev_note, next_note)}
  </div>
  <footer class="site-footer">
    <a href="/pages/about.html">사이트 소개</a>
    <a href="/pages/privacy.html">개인정보처리방침</a>
    <a href="/pages/contact.html">문의하기</a>
  </footer>
</div>
<script type="module" src="/js/note.js"></script>
<script type="module" src="/js/menu.js"></script>
</body>
</html>
"""


def hub_page(notes):
    url = f"{SITE}/pages/notes"
    title = "단원별 정리 노트 - 빅데이터분석기사"
    desc = (
        "빅데이터분석기사 필기 4과목 10단원의 핵심 개념을 흐름과 비교표로 정리한 노트 모음. "
        f"{sum(len(n['sections']) for n in notes)}개 섹션."
    )
    rows = "".join(
        f'<li class="hub-item">'
        f'<a class="hub-title" href="/pages/note/{n["id"]}">{esc(n["title"])}</a>'
        f'<span class="hub-meta">{esc(n["subject"])} · {len(n["sections"])}개 섹션</span>'
        f'<span class="hub-desc">{esc(" · ".join(s["title"] for s in n["sections"]))}</span>'
        f"</li>"
        for n in notes
    )
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}" />
<link rel="canonical" href="{url}" />
<meta name="theme-color" content="#3457d5" />
<meta property="og:type" content="website" />
<meta property="og:title" content="{esc(title)}" />
<meta property="og:description" content="{esc(desc)}" />
<meta property="og:url" content="{url}" />
<meta property="og:locale" content="ko_KR" />
<meta name="twitter:card" content="summary" />
<link rel="manifest" href="/manifest.webmanifest" />
<link rel="stylesheet" href="/css/style.css" />
</head>
<body>
<div class="container">
  <div class="topbar">
    <h1>단원별 정리 노트</h1>
    <a class="btn back-link" href="/">홈으로</a>
  </div>
  <p class="hub-intro">
    빅데이터분석기사 필기 4과목 10단원을 개념의 흐름대로 읽을 수 있게 정리한 노트입니다.
    용어를 하나씩 외우기 전에 단원 전체 구조를 먼저 잡는 용도로 만들었고,
    각 단원은 개요 문단·계층 목록·비교표·암기 요령으로 구성돼 있습니다.
  </p>
  <ol class="hub-list">{rows}</ol>
  <footer class="site-footer">
    <a href="/pages/about.html">사이트 소개</a>
    <a href="/pages/privacy.html">개인정보처리방침</a>
    <a href="/pages/contact.html">문의하기</a>
  </footer>
</div>
<script type="module" src="/js/menu.js"></script>
</body>
</html>
"""


def sitemap_xml(notes):
    """색인 대상 URL만 담는다. noindex 페이지(학습·목록·문제·검색·정책)는 넣지 않는다."""
    today = date.today().isoformat()
    entries = [(f"{SITE}/", "weekly", "1.0"), (f"{SITE}/pages/notes", "monthly", "0.9")]
    entries += [(f"{SITE}/pages/note/{n['id']}", "monthly", "0.8") for n in notes]
    body = "".join(
        f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{today}</lastmod>\n"
        f"    <changefreq>{freq}</changefreq>\n    <priority>{pri}</priority>\n  </url>\n"
        for loc, freq, pri in entries
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}</urlset>\n"
    )


def validate(payload, pages):
    """전부 만들어 놓고 한 번에 검사한다. 하나라도 어긋나면 아무것도 쓰지 않는다."""
    errors = []
    notes = payload["notes"]

    if len(pages) != payload["noteCount"]:
        errors.append(f"생성 페이지 {len(pages)}개 != noteCount {payload['noteCount']}")

    seen = set()
    for note in notes:
        if note["id"] in seen:
            errors.append(f"단원 id 중복: {note['id']}")
        seen.add(note["id"])
        if not note["sections"]:
            errors.append(f"{note['id']}: 섹션이 없습니다")

    for note_id, markup in pages.items():
        for tag in ("ul", "li", "table", "details", "div", "p"):
            opened = len(re.findall(rf"<{tag}[\s>]", markup))
            closed = len(re.findall(rf"</{tag}>", markup))
            if opened != closed:
                errors.append(f"{note_id}: <{tag}> 짝이 맞지 않습니다 ({opened} vs {closed})")
        body = markup.split('<div class="note-sections">', 1)[-1]
        if "**" in body:
            errors.append(f"{note_id}: 변환되지 않은 ** 가 남아 있습니다")
        if "None" in body or "undefined" in body:
            errors.append(f"{note_id}: None/undefined 가 출력됐습니다")

    return errors


def build():
    payload = json.loads(SRC.read_text(encoding="utf-8"))
    notes = payload["notes"]

    pages = {}
    try:
        for i, note in enumerate(notes):
            prev_note = notes[i - 1] if i > 0 else None
            next_note = notes[i + 1] if i + 1 < len(notes) else None
            pages[note["id"]] = note_page(note, prev_note, next_note)
    except BuildError as exc:
        print(f"FAILED: {exc} — 파일을 쓰지 않았습니다.")
        return 1

    errors = validate(payload, pages)
    if errors:
        print(f"FAILED: 검증 오류 {len(errors)}건 — 파일을 쓰지 않았습니다.")
        for message in errors:
            print(f"  {message}")
        return 1

    NOTE_DIR.mkdir(parents=True, exist_ok=True)
    for note_id, markup in pages.items():
        (NOTE_DIR / f"{note_id}.html").write_text(markup, encoding="utf-8")
    HUB.write_text(hub_page(notes), encoding="utf-8")
    SITEMAP.write_text(sitemap_xml(notes), encoding="utf-8")

    text_chars = sum(
        len(re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", m))) for m in pages.values()
    )
    print(f"pages={len(pages)} hub=1 sitemap={len(notes) + 2} urls")
    print(f"노트 페이지 렌더 텍스트 합계: {text_chars}자")
    for note_id in pages:
        print(f"  /pages/note/{note_id}")
    return 0


if __name__ == "__main__":
    sys.exit(build())
