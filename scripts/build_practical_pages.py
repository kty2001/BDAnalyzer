"""data/빅분기_실기_함수정리.md -> pages/practical.html + pages/practical/t1~t3.html

실기 함수 정리를 빌드 시점에 정적 HTML로 굽는다 (build_note_pages.py와 같은 방식).

- 원자료 md의 `## 작업형N` 섹션에서 `### 모듈` / `### 기출 범위` / `### 기출 밖` 표만 읽는다.
- `## 부록` 이후(문제 목록)와 기출 밖 표의 `쓰인 문제` 열은 출처 사이트의 문제 제목이라 쓰지 않는다.
- 인라인 서식은 `코드`와 **굵게** 두 가지. 이스케이프를 먼저 하고, 코드 구간을 떼어 둔 뒤 굵게를
  바꾼다 — 코드 안의 `** 0.5` 같은 거듭제곱이 굵게로 오인되지 않게 하기 위함이다.
- 함수 카드의 예시 코드는 data/practical_examples.md에서 읽는다. `### 키`가 원자료 표의 함수 칸
  문자열과 정확히 같아야 연결되며, 예시가 없는 카드·연결되지 않는 예시가 있으면 빌드를 막는다.
- 검증 실패 시 파일을 하나도 쓰지 않고 종료 코드 1로 끝낸다.
"""

import ast
import html
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "빅분기_실기_함수정리.md"
EXAMPLES = ROOT / "data" / "practical_examples.md"
HUB = ROOT / "pages" / "practical.html"
OUT_DIR = ROOT / "pages" / "practical"

SOURCE_NOTE = "출처: 코딩팡(code.sideonai.com) 공개 문제의 예시 답안을 2026-11-22 기준으로 집계"

# 유형별 한 줄 설명 (직접 작성)
TYPE_INTRO = {
    1: "CSV를 불러와 조건 필터·그룹 집계·정렬로 값 하나를 구하는 유형. pandas 기본기가 전부다.",
    2: "train으로 모델을 학습하고 test를 예측해 result.csv로 제출하는 유형. 전처리 → 인코딩 → 학습 → 평가 → 저장 흐름이 고정돼 있다.",
    3: "가설검정 통계량·p-값이나 회귀계수·예측값을 계산하는 유형. scipy.stats와 statsmodels 두 모듈이 중심이다.",
}
TYPE_SHORT = {1: "전처리", 2: "모델링", 3: "통계"}

# 원자료 표는 그대로 두고 빌드에서만 빼거나 합친다. 키는 표의 함수 칸 문자열 그대로.
# EXCLUDE: 시험장에서 칠 일 없거나 그 유형의 답 계산과 무관한 카드
EXCLUDE = {
    1: {"`pd.read_csv()`", "`.info()`", "`.dtypes`", "`.describe()`", "`.values`", "`.copy()`"},
    2: {
        "`pd.read_csv()`", "`.head()`", "`.info()`", "`.describe()`", "`.columns`", "`.tolist()`",
        "`pd.Series()`", "`.mean()`", "`.min()`", "`round()`", "`.value_counts()`", "`.nunique()`",
        "`.groupby()`, `.abs()`, `.max()`, `.dtypes`, `.str.replace()`, `int()`",
        "`.size()`", "`.unique()`",
    },
    3: {
        "`pd.read_csv()`", "`.head()`", "`.drop()`", "`.idxmax()`",
        "`.idxmin()`, `.sort_index()`, `.describe()`, `.nunique()`, `.notna()`, `.tolist()`, "
        "`.abs()`, `.columns`, `.max()`, `.min()`, `.str[]`, `int()`",
    },
}
# MERGE: (주 함수, [합칠 함수…]) — 주 함수 자리에 카드 하나로 합친다. 빈도·구간은 주 함수 기준이고,
# 예시 코드는 주 함수 키로 찾는다.
MERGE = {
    1: [
        ("`.isnull()`", ["`.isna()`"]),
        ("`.notna()`", ["`.notnull()`"]),
        ("`.abs()`", ["`abs()`"]),
        ("`round()`", ["`.round()`"]),
        ("`int()`", ["`float()`"]),
        ("`.max()`", ["`.min()`"]),
        ("`.str[]`", ["`.str.split()`"]),
        ("`.str.lower()`", ["`.str.upper()`"]),
        ("`.dt.dayofweek`", ["`.dt.year`", "`.dt.month`", "`.dt.hour`"]),
        ("`.shape`", ["`.size`"]),
    ],
    2: [
        ("`RandomForestClassifier()`", ["`RandomForestRegressor()`"]),
        ("`LGBMRegressor()`", ["`LGBMClassifier()`"]),
        ("`.to_csv()`", ["`pd.DataFrame()`"]),
        ("`.sum()`", ["`.isnull()`"]),
        ("`pd.to_datetime()`", ["`.dt.month` / `.dt.year`", "`.dt.day`", "`.dt.dayofweek`", "`.dt.hour`"]),
        ("`mean_squared_error()`", ["`root_mean_squared_error()`"]),
        ("`.predict_proba()`", ["`roc_auc_score()`"]),
    ],
    3: [
        ("`.fit()`", ["`smf.ols()`"]),
        ("`.params`", ["`.pvalues`", "`.rsquared`"]),
        ("`.pvalue`", ["`.statistic`"]),
        ("`pd.crosstab()`", ["`stats.chi2_contingency()`"]),
        ("`.value_counts()`", ["`stats.chisquare()`"]),
        ("`.std()`", ["`.var()`"]),
    ],
}

# 기출 범위 빈도 구간: (제목, 최소 빈도, 처음에 펼칠지)
TIERS = [("필수", 10, True), ("자주", 3, True), ("가끔", 1, False)]

# 예시 코드 한도: 줄 수(여러 함수를 묶은 행은 6줄까지)는 오류, 표시 폭은 넘으면 경고만.
# 표시 폭은 한글 등 전각 문자를 2칸으로 센다(고정폭 글꼴에서 실제로 두 칸을 차지). 390px 화면의
# 코드 영역이 약 44칸이고, 줄 끝 주석은 좁은 화면에서 다음 줄로 내려가므로 코드 부분만 센다.
MAX_LINES = 3
MAX_LINES_COMBINED = 6
WARN_WIDTH = 44


def display_width(text):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)

CODE_RE = re.compile(r"`([^`]+)`")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")


class BuildError(Exception):
    pass


def esc(text):
    return html.escape(str(text), quote=True)


def inline(text):
    """이스케이프 → 코드 구간 보관 → 굵게 → 코드 복원."""
    codes = []

    def keep(m):
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    out = CODE_RE.sub(keep, html.escape(str(text), quote=False))
    out = BOLD_RE.sub(r"<strong>\1</strong>", out)
    return re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{codes[int(m.group(1))]}</code>", out)


def split_args(cell):
    """주요 인자 칸을 칩 단위로 나눈다. 괄호·백틱 안의 쉼표는 나누지 않는다."""
    parts, buf, depth, in_code = [], "", 0, False
    for ch in cell:
        if ch == "`":
            in_code = not in_code
        elif not in_code and ch == "(":
            depth += 1
        elif not in_code and ch == ")":
            depth -= 1
        if ch == "," and depth == 0 and not in_code:
            parts.append(buf.strip())
            buf = ""
        else:
            buf += ch
    if buf.strip():
        parts.append(buf.strip())
    return parts


# ---------------------------------------------------------------- 파싱

def parse_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse(md_text):
    types = {}
    cur = None
    sub = None
    header = None
    for lineno, line in enumerate(md_text.splitlines(), 1):
        if line.startswith("## 부록"):
            break
        m = re.match(r"## 작업형(\d): (.+?) \(노선도·세트 (\d+)문제, 모의 (\d+)문제\)", line)
        if m:
            n = int(m.group(1))
            cur = types[n] = {
                "n": n,
                "title": m.group(2),
                "count": int(m.group(3)),
                "mock": int(m.group(4)),
                "modules": [],
                "inside": [],
                "outside": [],
            }
            sub = header = None
            continue
        if line.startswith("## "):
            cur = sub = None
            continue
        if cur is None:
            continue
        if line.startswith("### "):
            title = line[4:]
            sub = (
                "modules" if title.startswith("모듈")
                else "inside" if title.startswith("기출 범위")
                else "outside" if title.startswith("기출 밖")
                else None
            )
            if sub is None:
                raise BuildError(f"{lineno}행: 알 수 없는 소제목 {title!r}")
            header = None
            continue
        if sub is None or not line.startswith("|"):
            continue
        cells = parse_row(line)
        if header is None:
            header = cells
            continue
        if set(line.replace("|", "").strip()) <= set("-: "):
            continue
        if len(cells) != len(header):
            raise BuildError(f"{lineno}행: 칸 수 {len(cells)} != 머리글 {len(header)}")
        if sub == "modules":
            cur["modules"].append({"name": cells[0], "imp": cells[1], "freq": cells[2]})
        elif sub == "inside":
            freq, mock, func, use, args = cells
            cur["inside"].append(row(lineno, freq, mock, func, use, args))
        else:
            freq, func, use, args, _problems = cells  # 쓰인 문제 열은 버린다
            cur["outside"].append(row(lineno, freq, "-", func, use, args))
    return types


def row(lineno, freq, mock, func, use, args):
    if not freq.isdigit():
        raise BuildError(f"{lineno}행: 빈도가 숫자가 아님 {freq!r}")
    if mock != "-" and not mock.isdigit():
        raise BuildError(f"{lineno}행: 모의 칸이 숫자/'-'가 아님 {mock!r}")
    return {
        "freq": int(freq),
        "mock": 0 if mock == "-" else int(mock),
        "func": func,
        "use": use,
        "args": split_args(args) if args else [],
    }


def apply_overrides(types):
    """EXCLUDE 카드를 빼고 MERGE 그룹을 주 함수 자리의 카드 하나로 합친다."""
    for n, t in types.items():
        for key in ("inside", "outside"):
            for item in t[key]:
                item["key"] = item["func"]
        found = {x["func"] for x in t["inside"] + t["outside"]}
        missing = (EXCLUDE.get(n, set()) | {f for p, rest in MERGE.get(n, []) for f in [p, *rest]}) - found
        if missing:
            raise BuildError(f"작업형{n}: 설정에 있으나 표에 없는 함수 {sorted(missing)}")
        for key in ("inside", "outside"):
            items = [x for x in t[key] if x["func"] not in EXCLUDE.get(n, set())]
            by_func = {x["func"]: x for x in items}
            drop = set()
            for primary, rest in MERGE.get(n, []):
                if primary not in by_func:
                    continue
                main = by_func[primary]
                others = [by_func[f] for f in rest if f in by_func]
                if len(others) != len(rest):
                    raise BuildError(f"작업형{n}: {primary} 병합 대상이 같은 표에 없음")
                if any(o["freq"] > main["freq"] for o in others):
                    raise BuildError(f"작업형{n}: {primary} 빈도가 병합 그룹 최대가 아님")
                main["func"] = " / ".join([primary, *rest])
                main["use"] += " · " + ", ".join(f"{o['func']} {o['freq']}문제" for o in others)
                main["args"] += [a for o in others for a in o["args"] if a not in main["args"]]
                main["mock"] = max([main["mock"], *(o["mock"] for o in others)])
                drop.update(rest)
            t[key] = [x for x in items if x["key"] not in drop]


def parse_examples(md_text):
    """`## 작업형N` → `> 변수:` 안내 → `### 키` + 펜스 코드 블록.

    반환: ({(n, 키): 코드}, {n: 변수 안내}). 키 중복·코드 블록 누락은 BuildError.
    """
    examples, guides = {}, {}
    n = key = None
    code = None  # 펜스 안이면 줄 목록
    for lineno, line in enumerate(md_text.splitlines(), 1):
        if code is not None:
            if line.strip() == "```":
                if key is None:
                    raise BuildError(f"예시 {lineno}행: 소제목 없는 코드 블록")
                examples[(n, key)] = "\n".join(code)
                code = key = None
            else:
                code.append(line)
            continue
        m = re.match(r"## 작업형(\d)\s*$", line)
        if m:
            n, key = int(m.group(1)), None
            continue
        if n is None:
            continue
        if line.startswith("> 변수:"):
            guides[n] = line[len("> 변수:"):].strip()
        elif line.startswith("### "):
            if key is not None:
                raise BuildError(f"예시 {lineno}행: 앞 소제목 {key!r}에 코드 블록이 없음")
            key = line[4:].strip()
            if (n, key) in examples:
                raise BuildError(f"예시 {lineno}행: 작업형{n} 키 중복 {key!r}")
        elif line.startswith("```"):
            code = []
    if code is not None:
        raise BuildError("예시: 닫히지 않은 코드 블록")
    if key is not None:
        raise BuildError(f"예시: 마지막 소제목 {key!r}에 코드 블록이 없음")
    return examples, guides


def code_html(code):
    """이스케이프 먼저, 그다음 줄마다 첫 `#`부터를 주석 span으로 (예시 문자열에는 `#`을 쓰지 않는다).

    좁은 화면에서 긴 줄이 접힐 때 이어지는 부분을 들여쓰도록 줄마다 블록 span(.prac-ln)으로 감싼다.
    줄 끝 주석은 코드(.prac-src)와 나눠 두고, CSS가 좁은 화면에서만 다음 줄로 내린다(단어 중간 끊김 방지).
    주석만 있는 줄은 그대로 한 줄로 둔다.
    """
    out = []
    for line in html.escape(code, quote=False).split("\n"):
        i = line.find("#")
        if i < 0:
            body = line
        elif not line[:i].strip():
            body = f'<span class="prac-cm">{line}</span>'
        else:
            src = line[:i].rstrip()
            body = f'<span class="prac-src">{src}</span> <span class="prac-cm prac-cm-tail">{line[i:]}</span>'
        out.append(f'<span class="prac-ln">{body}</span>')
    return '<pre class="prac-code"><code>' + "".join(out) + "</code></pre>"


# ---------------------------------------------------------------- 렌더

def head(title, desc):
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<meta name="robots" content="noindex, follow" />
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}" />
<meta name="theme-color" content="#3457d5" />
<link rel="manifest" href="/manifest.webmanifest" />
<link rel="stylesheet" href="/css/style.css" />
</head>
<body class="prac-page">
<div class="container">
"""


FOOT = """  <p class="prac-source">{source}</p>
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


def func_card(item, total, outside=False):
    pct = round(item["freq"] / total * 100)
    args = (
        '<div class="prac-args">' + "".join(f'<span class="prac-arg">{inline(a)}</span>' for a in item["args"]) + "</div>"
        if item["args"]
        else ""
    )
    mock = f'<span class="prac-mock">모의 {item["mock"]} · 추정</span>' if item["mock"] else ""
    return (
        f'<li class="prac-card{" prac-card-out" if outside else ""}">'
        '<div class="prac-card-head">'
        f'<span class="prac-func">{inline(item["func"])}</span>'
        f'<span class="prac-freq">{item["freq"]}문제</span>'
        "</div>"
        f'<div class="prac-bar" title="{total}문제 중 {item["freq"]}문제 ({pct}%)"><span style="width:{max(pct, 2)}%"></span></div>'
        f'<p class="prac-use">{inline(item["use"])}</p>'
        f'{code_html(item["example"])}'
        f"{args}{mock}"
        "</li>"
    )


def type_tabs(current):
    on = ' class="prac-tab current" aria-current="page"'
    off = ' class="prac-tab"'
    tabs = "".join(
        f'<a{on if n == current else off} href="/pages/practical/t{n}.html">'
        f"작업형{n}<small>{TYPE_SHORT[n]}</small></a>"
        for n in (1, 2, 3)
    )
    return f'<nav class="prac-tabs" aria-label="작업형 선택">{tabs}</nav>'


def type_page(t, types):
    n = t["n"]
    total = t["count"]
    title = f"작업형{n} · {t['title']}"
    desc = f"빅데이터분석기사 실기 작업형{n}({t['title']})에서 쓰는 함수·메소드·모듈을 기출 범위 여부와 출제 빈도 순으로 정리."

    modules = "".join(
        '<li class="prac-module">'
        f'<div class="prac-module-head"><span class="prac-module-name">{esc(m["name"])}</span>'
        f'<span class="prac-module-freq">{inline(m["freq"])}</span></div>'
        f'<div class="prac-import">{inline(m["imp"])}</div>'
        "</li>"
        for m in t["modules"]
    )

    tiers = []
    for i, (name, low, is_open) in enumerate(TIERS):
        high = TIERS[i - 1][1] - 1 if i > 0 else None
        items = [x for x in t["inside"] if x["freq"] >= low and (high is None or x["freq"] <= high)]
        if not items:
            continue
        rng = f"{low}문제 이상" if high is None else f"{low}~{high}문제"
        cards = "".join(func_card(x, total) for x in items)
        tiers.append(
            f'<details class="prac-tier"{" open" if is_open else ""}>'
            f'<summary><span class="prac-tier-name">{name}</span>'
            f'<span class="prac-tier-range">{rng} · {len(items)}개</span></summary>'
            f'<ul class="prac-list">{cards}</ul></details>'
        )

    outside = "".join(func_card(x, total, outside=True) for x in t["outside"])
    prev_n, next_n = (n - 1 if n > 1 else None), (n + 1 if n < 3 else None)
    adjacent = "".join(
        [
            f'<a class="btn" href="/pages/practical/t{prev_n}.html">← 작업형{prev_n} {TYPE_SHORT[prev_n]}</a>' if prev_n else "",
            f'<a class="btn" href="/pages/practical/t{next_n}.html">작업형{next_n} {TYPE_SHORT[next_n]} →</a>' if next_n else "",
        ]
    )

    return (
        head(f"{title} 실기 함수 정리 - BDAnalyzer", desc)
        + f"""  <div class="topbar">
    <h1>{esc(title)}</h1>
    <a class="btn back-link" href="/pages/practical.html">목록</a>
  </div>
  <nav class="note-crumb"><a href="/">홈</a> › <a href="/pages/practical.html">실기 함수 정리</a></nav>
  {type_tabs(n)}
  <p class="prac-intro">{esc(TYPE_INTRO[n])}</p>
  <div class="prac-stats">
    <span><strong>{total}</strong>문제 집계</span>
    <span>기출 범위 <strong>{len(t["inside"])}</strong>개</span>
    <span>기출 밖 <strong>{len(t["outside"])}</strong>개</span>
  </div>
  <p class="prac-vars"><span class="prac-vars-label">예시 변수</span>{inline(t["guide"])}</p>

  <section class="prac-section">
    <details class="prac-tier"><summary><span class="prac-tier-name">모듈</span><span class="prac-tier-range">import {len(t["modules"])}개</span></summary><ul class="prac-modules">{modules}</ul></details>
  </section>

  <section class="prac-section">
    <h2 class="prac-h2">기출 범위 <span class="prac-h2-sub">기출 풀이에 나온 함수 · 빈도순</span></h2>
    {"".join(tiers)}
  </section>

  <section class="prac-section">
    <h2 class="prac-h2">기출 밖 <span class="prac-h2-sub">고득점용 심화 · 빈도순</span></h2>
    <p class="prac-note">기출 풀이에는 나온 적 없는 함수. 합격선이 목표라면 기출 범위부터 익히고 나중에 봐도 된다.</p>
    <ul class="prac-list">{outside}</ul>
  </section>

  <div class="note-adjacent">{adjacent}</div>
"""
        + FOOT.format(source=esc(SOURCE_NOTE))
    )


def hub_page(types):
    total = sum(t["count"] for t in types.values())
    cards = []
    for n, t in types.items():
        top = sorted(t["inside"], key=lambda x: -x["freq"])[:6]
        chips = "".join(f'<span class="prac-chip">{inline(x["func"])}</span>' for x in top)
        cards.append(
            '<li class="hub-item prac-hub-card">'
            f'<a class="prac-hub-title" href="/pages/practical/t{n}.html">작업형{n} · {esc(t["title"])}</a>'
            f'<span class="hub-meta">{t["count"]}문제 집계 · 기출 범위 {len(t["inside"])}개 · 기출 밖 {len(t["outside"])}개</span>'
            f'<span class="hub-desc">{esc(TYPE_INTRO[n])}</span>'
            f'<div class="prac-chips">{chips}</div>'
            f'<a class="btn btn-primary" href="/pages/practical/t{n}.html">작업형{n} 보기</a>'
            "</li>"
        )
    legend = [
        ("빈도", f"예시 답안 {total}개 가운데 그 함수를 쓴 문제 수. 한 문제 안에서 여러 번 써도 1번으로 센다. 막대는 그 유형 전체 문제 대비 비율."),
        ("기출 범위", "실제 기출 풀이에 나왔던 함수. 먼저 익힐 대상이다."),
        ("기출 밖", "기출 풀이에는 없던 함수. 고득점을 노릴 때 보는 심화 범위."),
        ("모의 · 추정", "실전 모의고사 12문제는 답안이 공개되지 않아, 문제 내용으로 추정한 사용 횟수."),
        ("표기", "<code>pd</code>=pandas, <code>np</code>=numpy, <code>stats</code>=scipy.stats, <code>smf</code>=statsmodels.formula.api. 앞에 <code>.</code>이 붙으면 객체의 메소드·속성."),
    ]
    legend_html = "".join(
        f"<dt>{esc(k)}</dt><dd>{v if k == '표기' else esc(v)}</dd>" for k, v in legend
    )
    return (
        head(
            "실기 함수 정리 - BDAnalyzer",
            "빅데이터분석기사 실기 작업형1·2·3에서 쓰는 함수·메소드·모듈을 기출 범위 여부와 출제 빈도 순으로 정리.",
        )
        + f"""  <div class="topbar">
    <h1>실기 함수 정리</h1>
    <a class="btn back-link" href="/">홈으로</a>
  </div>
  <p class="hub-intro">
    빅데이터분석기사 <strong>실기</strong>에서 실제로 손이 가는 함수만 모았습니다.
    연습문제 {total}개의 예시 답안을 집계해 작업형별로 나누고,
    기출 풀이에 나온 함수인지와 몇 문제에서 쓰였는지 순서로 정렬했습니다.
  </p>
  <ol class="hub-list">{"".join(cards)}</ol>
  <details class="prac-legend">
    <summary>읽는 법</summary>
    <dl>{legend_html}</dl>
  </details>
"""
        + FOOT.format(source=esc(SOURCE_NOTE))
    )


# ---------------------------------------------------------------- 검증·빌드

def validate(types, pages):
    errors = []
    if sorted(types) != [1, 2, 3]:
        errors.append(f"작업형 섹션이 1·2·3이 아님: {sorted(types)}")
    for n, t in types.items():
        for key, label in (("modules", "모듈"), ("inside", "기출 범위"), ("outside", "기출 밖")):
            if not t[key]:
                errors.append(f"작업형{n}: {label} 표가 비어 있음")
        for key in ("inside", "outside"):
            freqs = [x["freq"] for x in t[key]]
            if freqs != sorted(freqs, reverse=True):
                errors.append(f"작업형{n} {key}: 빈도가 내림차순이 아님")
            if any(f > t["count"] for f in freqs):
                errors.append(f"작업형{n} {key}: 빈도가 문제 수({t['count']})보다 큼")
    for name, markup in pages.items():
        for tag in ("ul", "ol", "li", "div", "p", "details", "section", "code", "nav", "dl"):
            opened = len(re.findall(rf"<{tag}[\s>]", markup))
            closed = len(re.findall(rf"</{tag}>", markup))
            if opened != closed:
                errors.append(f"{name}: <{tag}> 짝이 맞지 않음 ({opened} vs {closed})")
        body = re.sub(r"<code>.*?</code>", "", markup.split("<body>", 1)[-1], flags=re.S)
        if "`" in body:
            errors.append(f"{name}: 변환되지 않은 백틱이 남음")
        if "**" in body:
            errors.append(f"{name}: 변환되지 않은 ** 가 남음")
        if "None" in body or "undefined" in body:
            errors.append(f"{name}: None/undefined 출력")
    return errors


def attach_examples(types, examples, guides):
    """카드마다 예시를 붙인다. 반환: (오류 목록, 경고 목록)."""
    errors, warnings, used = [], [], set()
    for n, t in types.items():
        if not guides.get(n):
            errors.append(f"예시: 작업형{n}의 '> 변수:' 안내가 없음")
        t["guide"] = guides.get(n, "")
        for item in t["inside"] + t["outside"]:
            key = (n, item["key"])
            code = examples.get(key)
            if code is None:
                errors.append(f"예시 없음: 작업형{n} {item['func']}")
                item["example"] = ""
                continue
            used.add(key)
            item["example"] = code
            lines = code.split("\n")
            limit = MAX_LINES_COMBINED if item["func"].count("`") > 4 else MAX_LINES
            if not code.strip():
                errors.append(f"예시가 비어 있음: 작업형{n} {item['func']}")
            if len(lines) > limit:
                errors.append(f"예시 {len(lines)}줄 > {limit}줄: 작업형{n} {item['func']}")
            try:
                ast.parse(code)
            except SyntaxError as exc:
                errors.append(f"예시 문법 오류: 작업형{n} {item['func']} ({exc.msg})")
            for line in lines:
                width = display_width(line.split("#")[0].rstrip())
                if width > WARN_WIDTH:
                    warnings.append(f"작업형{n} {item['func']}: {width}칸 {line.strip()}")
    for key in sorted(set(examples) - used):
        errors.append(f"연결되지 않은 예시: 작업형{key[0]} {key[1]}")
    return errors, warnings


def build():
    try:
        types = parse(SRC.read_text(encoding="utf-8"))
        apply_overrides(types)
        examples, guides = parse_examples(EXAMPLES.read_text(encoding="utf-8"))
        ex_errors, ex_warnings = attach_examples(types, examples, guides)
        if ex_errors:
            print(f"FAILED: 예시 오류 {len(ex_errors)}건 — 파일을 쓰지 않았습니다.")
            for message in ex_errors:
                print(f"  {message}")
            return 1
        pages = {f"t{n}": type_page(t, types) for n, t in types.items()}
        pages["hub"] = hub_page(types)
    except (BuildError, KeyError, ValueError) as exc:
        print(f"FAILED: {exc} — 파일을 쓰지 않았습니다.")
        return 1

    errors = validate(types, pages)
    if errors:
        print(f"FAILED: 검증 오류 {len(errors)}건 — 파일을 쓰지 않았습니다.")
        for message in errors:
            print(f"  {message}")
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    HUB.write_text(pages.pop("hub"), encoding="utf-8")
    for name, markup in pages.items():
        (OUT_DIR / f"{name}.html").write_text(markup, encoding="utf-8")

    for n, t in types.items():
        print(
            f"작업형{n}: {t['count']}문제 · 모듈 {len(t['modules'])} · "
            f"기출 범위 {len(t['inside'])} · 기출 밖 {len(t['outside'])} · "
            f"예시 {sum(1 for x in t['inside'] + t['outside'] if x['example'])}"
        )
    for message in ex_warnings:
        print(f"  경고(코드 표시 폭 {WARN_WIDTH}칸 초과): {message}")
    print("  /pages/practical.html")
    for name in pages:
        print(f"  /pages/practical/{name}.html")
    return 0


if __name__ == "__main__":
    sys.exit(build())
