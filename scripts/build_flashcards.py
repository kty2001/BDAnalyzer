import json
import re
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "data" / "data_description.md"
OUT = Path(__file__).resolve().parent.parent / "data" / "flashcards.json"

SUBJECT_NAMES = {
    "1": "빅데이터 분석 기획",
    "2": "빅데이터 탐색",
    "3": "빅데이터 모델링",
    "4": "빅데이터 결과 해석",
}

UNIT_RE = re.compile(r"^## 과목(\d)-(\d)\.\s*(.+)$")
SECTION_RE = re.compile(r"^### (.+)$")
CARD_RE = re.compile(r"^- \*\*(.+?)\*\*:\s?(.+)$")

# term(앞면)에 두문자 암기법이 그대로 붙어 있으면 정답을 유추하는 힌트가 되어버리므로,
# front(암기 전 원래 용어)와 hint(암기법)를 분리한다.
# key: 원본 term 전체 문자열 -> (분리된 front, hint)
MNEMONIC_HINTS = {
    "SECI 모델(공표연내)": ("SECI 모델", "공표연내"),
    "데이터베이스 4대 특징(공통저변)": ("데이터베이스 4대 특징", "공통저변"),
    "데이터베이스 설계 절차(개논물)": ("데이터베이스 설계 절차", "개논물"),
    "데이터 단위 순서(패지요)": ("데이터 단위 순서", "패지요"),
    "빅데이터 활용 3대 요소(인자기)": ("빅데이터 활용 3대 요소", "인자기"),
    "빅데이터가 만들어내는 변화(전후양상)": ("빅데이터가 만들어내는 변화", "전후양상"),
    "데이터 3법(개정신)": ("데이터 3법", "개정신"),
    "CRISP-DM 분석 방법론(업데데이트 모델평가전)": ("CRISP-DM 분석 방법론", "업데데이트 모델평가전"),
    "분석 수준 결과 진단(도준정확)": ("분석 수준 결과 진단", "도준정확"),
    "프로젝트 관리 지식체계 10가지 영역(이범통이 의자에서 시원한 조리품을 먹었다)": (
        "프로젝트 관리 지식체계 10가지 영역",
        "이범통이 의자에서 시원한 조리품을 먹었다",
    ),
    "분석 거버넌스 체계 구성요소(시조프로마인드데)": ("분석 거버넌스 체계 구성요소", "시조프로마인드데"),
    "EDA의 4가지 주제(저잔재현)": ("EDA의 4가지 주제", "저잔재현"),
    "포아송분포(누포항하)": ("포아송분포", "누포항하"),
    "선형회귀분석의 가정(선분정독)": ("선형회귀분석의 가정", "선분정독"),
    "향상도(지신향)": ("향상도", "지신향"),
    "분해시계열 4대 요인(추운 계절의 순환이 불규칙하다)": ("분해시계열 4대 요인", "추운 계절의 순환이 불규칙하다"),
}

# term에 정리 과정에서 남은 출처 메모(예: (writ), (note))가 붙은 경우, 학습에 무의미하므로 제거만 한다.
SOURCE_TAG_STRIP = {
    "데이터 전처리 vs 후처리(writ)": "데이터 전처리 vs 후처리",
    "데이터 품질 기준(note)": "데이터 품질 기준",
    "데이터 품질 요소(writ, 확장)": "데이터 품질 요소",
}


def build():
    text = SRC.read_text(encoding="utf-8")
    lines = text.splitlines()

    sets = []
    current_set = None
    current_section = None
    card_counter = 0

    for line in lines:
        unit_match = UNIT_RE.match(line)
        if unit_match:
            subject_no, unit_no, unit_title = unit_match.groups()
            current_set = {
                "id": f"{subject_no}-{unit_no}",
                "subject": SUBJECT_NAMES[subject_no],
                "unit": unit_title,
                "title": f"과목{subject_no}-{unit_no}. {unit_title}",
                "sections": [],
            }
            sets.append(current_set)
            current_section = None
            card_counter = 0
            continue

        if current_set is None:
            continue

        section_match = SECTION_RE.match(line)
        if section_match:
            current_section = {"title": section_match.group(1), "cards": []}
            current_set["sections"].append(current_section)
            continue

        card_match = CARD_RE.match(line)
        if card_match and current_section is not None:
            card_counter += 1
            term, definition = card_match.groups()
            term = term.strip()

            hint = None
            if term in MNEMONIC_HINTS:
                term, hint = MNEMONIC_HINTS[term]
            elif term in SOURCE_TAG_STRIP:
                term = SOURCE_TAG_STRIP[term]

            current_section["cards"].append(
                {
                    "id": f"{current_set['id']}-{card_counter}",
                    "front": term,
                    "back": definition.strip(),
                    "hint": hint,
                }
            )

    all_cards = [c for s in sets for section in s["sections"] for c in section["cards"]]
    total_cards = len(all_cards)
    total_sections = sum(len(s["sections"]) for s in sets)
    total_hints = sum(1 for c in all_cards if c["hint"])

    payload = {
        "generatedFrom": "data/data_description.md",
        "setCount": len(sets),
        "sectionCount": total_sections,
        "cardCount": total_cards,
        "hintCount": total_hints,
        "sets": sets,
    }

    OUT.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(
        f"sets={len(sets)} sections={total_sections} cards={total_cards} hints={total_hints}"
    )
    for s in sets:
        n = sum(len(sec["cards"]) for sec in s["sections"])
        print(f"  {s['id']} {s['unit']}: {n} cards")

    expected_hints = len(MNEMONIC_HINTS)
    if total_hints != expected_hints:
        print(
            f"WARNING: expected {expected_hints} mnemonic hints but found {total_hints}. "
            "Check MNEMONIC_HINTS keys against data_description.md."
        )


if __name__ == "__main__":
    build()
