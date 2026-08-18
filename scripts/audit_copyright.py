"""원본 PDF ↔ 배포 콘텐츠 저작권 대조 (개발용, 배포되지 않음).

README [저작권 ①]에 기록된 방식을 스크립트화한 것이다. 두 원본 PDF에서 텍스트를 뽑아
공백을 제거한 뒤, 카드·노트·문항 각각에서 **N자 이상 연속으로 일치하는 구간**을 전수 탐지한다.

원자료(`*_description.md`)를 고쳤으면 해당 빌드 스크립트를 돌린 뒤 이걸 다시 돌린다.

준비물 (둘 다 gitignore 대상이라 리포에 없다):
  - `data/빅데이터분석기사_필기_정리.pdf`
  - `data/빅데이터분석기사_요약노트_260205 (1).pdf`  (열람 암호 필요)
  - `.env` 에 `BDA_NOTE_PASSWORD=...`  ← 암호는 여기서만 읽는다
  - `pip install pypdf`

읽는 법:
  - **`p`(문단) 블록 겹침**이 있으면 서술을 그대로 옮겼다는 뜻이라 우선 조치 대상이다.
  - `list`/`table` 겹침은 대개 표준 항목·절차 나열이라 저작물이 아니다. 다만
    **괄호 안 구체 예시**는 사실이 아니라 저자가 고른 창작 표현이므로 따로 본다
    (2026-08-19에 이 유형 4쌍을 잡아냈다).
  - 15~17자짜리 짧은 겹침은 표준 용어를 정의하면 어차피 겹치는 부분이 많다.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDFS = [
    "빅데이터분석기사_필기_정리.pdf",
    "빅데이터분석기사_요약노트_260205 (1).pdf",
]
N = 15
HANGUL = re.compile(r"[가-힣]")
# 괄호 안에 화살표나 "예:"가 든 구간 = 설명용 예시. 항목 나열과 성격이 다르다.
EXAMPLE = re.compile(r"\([^)]*→[^)]*\)|\(예[^)]*\)")


def norm(text):
    return re.sub(r"\s+", "", text)


def read_password():
    env = ROOT / ".env"
    if not env.exists():
        return ""
    for line in env.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("BDA_NOTE_PASSWORD"):
            return line.split("=", 1)[1].strip().strip("\"'")
    return ""


def pdf_corpus():
    try:
        from pypdf import PdfReader
    except ImportError:
        print("FAILED: pypdf가 없습니다. `pip install pypdf` 후 다시 실행하세요.")
        return None

    password = read_password()
    chunks = []
    for name in PDFS:
        path = ROOT / "data" / name
        if not path.exists():
            print(f"FAILED: {path} 가 없습니다. 원본 PDF를 data/ 에 두고 다시 실행하세요.")
            return None
        reader = PdfReader(str(path))
        if reader.is_encrypted and not reader.decrypt(password):
            print(f"FAILED: {name} 열람 암호를 풀지 못했습니다 (.env 의 BDA_NOTE_PASSWORD 확인).")
            return None
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        print(f"  읽음: {name} ({len(norm(text)):,}자)")
        chunks.append(text)
    return "\n".join(chunks)


def longest_match(text, grams):
    """text 안에서 원문과 연속으로 가장 길게 일치하는 구간 (길이, 시작위치)."""
    best = pos = 0
    i = 0
    while i <= len(text) - N:
        if text[i:i + N] in grams:
            j = i + N
            while j < len(text) and text[j - N + 1:j + 1] in grams:
                j += 1
            if j - i > best:
                best, pos = j - i, i
            i = max(i + 1, j - N + 1)
        else:
            i += 1
    return best, pos


def cards():
    data = json.loads((ROOT / "data/flashcards.json").read_text(encoding="utf-8"))
    for card_set in data["sets"]:
        for section in card_set["sections"]:
            for card in section["cards"]:
                body = f"{card['front']} {card['back']} {card.get('hint') or ''}"
                yield card["id"], "card", card["front"], body


def notes():
    data = json.loads((ROOT / "data/notes.json").read_text(encoding="utf-8"))
    for note in data["notes"]:
        for section in note["sections"]:
            for i, block in enumerate(section["blocks"]):
                kind = block["type"]
                if kind in ("p", "tip"):
                    body = block["text"]
                elif kind == "list":
                    body = " ".join(item["text"] for item in block["items"])
                else:
                    body = " ".join(block["headers"]) + " " + " ".join(
                        " ".join(row) for row in block["rows"]
                    )
                yield f"{note['id']}#{i}", kind, section["title"], body


def questions():
    data = json.loads((ROOT / "data/quiz.json").read_text(encoding="utf-8"))
    for quiz_set in data["sets"]:
        for q in quiz_set["questions"]:
            body = f"{q['question']} {' '.join(q['choices'])} {q.get('explanation', '')}"
            yield q["id"], "quiz", q["question"][:30], body


def audit(name, units, grams, top=10):
    hits = []
    total = 0
    for uid, kind, label, body in units:
        total += 1
        text = norm(body)
        if len(text) < N:
            continue
        length, pos = longest_match(text, grams)
        if length >= N:
            fragment = text[pos:pos + length]
            ratio = len(HANGUL.findall(fragment)) / len(fragment)
            hits.append((length, ratio, uid, kind, label, fragment, body))

    hits.sort(reverse=True, key=lambda h: h[0])
    prose = [h for h in hits if h[1] >= 0.6]
    band = lambda rows, n: sum(1 for r in rows if r[0] >= n)

    print(f"\n{'=' * 70}\n[{name}] {total}개 단위")
    print(f"  15자+ 겹침 {len(hits)}  (20자+ {band(hits,20)} / 30자+ {band(hits,30)} / 40자+ {band(hits,40)})")
    print(f"  ├ 서술형(한글 위주) {len(prose)}  (20자+ {band(prose,20)} / 30자+ {band(prose,30)} / 40자+ {band(prose,40)})")
    print(f"  └ 영문·기호 위주    {len(hits) - len(prose)}")

    by_kind = {}
    for h in prose:
        by_kind[h[3]] = by_kind.get(h[3], 0) + 1
    if by_kind:
        print(f"  블록/유형별 서술형 겹침: {by_kind}")
        if by_kind.get("p"):
            print("  ⚠️ 문단(p) 블록 겹침이 있습니다 — 서술을 그대로 옮겼을 수 있어 우선 확인 대상입니다.")

    examples = [h for h in hits if EXAMPLE.search(h[5])]
    if examples:
        print(f"\n  ⚠️ 겹친 구간에 설명용 예시가 포함된 건 {len(examples)}개 (예시는 사실이 아니라 창작 표현)")
        for length, _, uid, _, label, fragment, _ in examples[:5]:
            print(f"    [{length:>3}자] {uid} {label[:24]} — {fragment[:70]}")

    print(f"\n  -- 서술형 상위 {top}건 --")
    for length, _, uid, kind, label, fragment, body in prose[:top]:
        print(f"  [{length:>3}자] {uid} ({kind}) {label[:26]}")
        print(f"      원문일치: {fragment[:96]}")
    return hits, prose


def main():
    print("PDF 로드")
    corpus = pdf_corpus()
    if corpus is None:
        return 1
    blob = norm(corpus)
    grams = {blob[i:i + N] for i in range(len(blob) - N + 1)}
    print(f"  원문 코퍼스 {len(blob):,}자, {len(grams):,} n-grams")

    audit("노트 (색인 대상)", notes(), grams)
    audit("플래시카드", cards(), grams)
    audit("예상문제", questions(), grams)
    print("\n판단 기준은 이 파일 상단 주석과 README '저작권 ①' 절을 함께 볼 것.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
