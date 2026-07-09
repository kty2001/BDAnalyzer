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
    "SECI 모델(나눠주고 적어두고 엮어서 내 것으로)": ("SECI 모델", "나눠주고 적어두고 엮어서 내 것으로"),
    "데이터베이스 4대 특징(여럿이 함께 쓰고 하나로 모아 저장해도 바뀔 수 있다)": (
        "데이터베이스 4대 특징",
        "여럿이 함께 쓰고 하나로 모아 저장해도 바뀔 수 있다",
    ),
    "데이터베이스 설계 절차(생각을 그리고 논리로 짜고 실제로 만든다)": (
        "데이터베이스 설계 절차",
        "생각을 그리고 논리로 짜고 실제로 만든다",
    ),
    "데이터 단위 순서(킬로에서 요타까지 여덟 계단씩 커진다)": (
        "데이터 단위 순서",
        "킬로에서 요타까지 여덟 계단씩 커진다",
    ),
    "빅데이터 활용 3대 요소(사람이 자원을 도구로 다룬다)": ("빅데이터 활용 3대 요소", "사람이 자원을 도구로 다룬다"),
    "빅데이터가 만들어내는 변화(일부보다 전체를, 미리보다 나중을, 질보다 양을, 원인보다 관계를 본다)": (
        "빅데이터가 만들어내는 변화",
        "일부보다 전체를, 미리보다 나중을, 질보다 양을, 원인보다 관계를 본다",
    ),
    "데이터 3법(개인을 지키고 통신망을 다루고 신용을 보호하는 세 법)": (
        "데이터 3법",
        "개인을 지키고 통신망을 다루고 신용을 보호하는 세 법",
    ),
    "CRISP-DM 분석 방법론(업무와 데이터를 이해·준비해서 모델 만들고 평가한 뒤 펼친다)": (
        "CRISP-DM 분석 방법론",
        "업무와 데이터를 이해·준비해서 모델 만들고 평가한 뒤 펼친다",
    ),
    "분석 수준 결과 진단(덜 갖췄으면 준비, 일부만 쓰면 정착, 다 갖췄는데 안 쓰면 도입, 전부 갖추고 쓰면 확산)": (
        "분석 수준 결과 진단",
        "덜 갖췄으면 준비, 일부만 쓰면 정착, 다 갖췄는데 안 쓰면 도입, 전부 갖추고 쓰면 확산",
    ),
    "프로젝트 관리 지식체계 10가지 영역(범위와 일정, 비용과 품질을 통합 관리하고 사람과 소통하며 위험과 조달, 이해관계자까지 살핀다)": (
        "프로젝트 관리 지식체계 10가지 영역",
        "범위와 일정, 비용과 품질을 통합 관리하고 사람과 소통하며 위험과 조달, 이해관계자까지 살핀다",
    ),
    "분석 거버넌스 체계 구성요소(조직 갖추고 절차 세우고 시스템과 데이터 마련해서 교육으로 마음까지 챙긴다)": (
        "분석 거버넌스 체계 구성요소",
        "조직 갖추고 절차 세우고 시스템과 데이터 마련해서 교육으로 마음까지 챙긴다",
    ),
    "EDA의 4가지 주제(흔들려도 끄떡없고 벗어난 정도 살피고 다시 표현해서 한눈에 보이게)": (
        "EDA의 4가지 주제",
        "흔들려도 끄떡없고 벗어난 정도 살피고 다시 표현해서 한눈에 보이게",
    ),
    "포아송분포(베르누이→이항→기하→음이항→초기하→다항을 거쳐 포아송에 닿는다)": (
        "포아송분포",
        "베르누이→이항→기하→음이항→초기하→다항을 거쳐 포아송에 닿는다",
    ),
    "선형회귀분석의 가정(직선처럼 곧고 고르게 퍼지고 정규분포를 따르고 서로 안 얽힌다)": (
        "선형회귀분석의 가정",
        "직선처럼 곧고 고르게 퍼지고 정규분포를 따르고 서로 안 얽힌다",
    ),
    "향상도(지지받고 신뢰받는 만큼 향상된다)": ("향상도", "지지받고 신뢰받는 만큼 향상된다"),
    "분해시계열 4대 요인(오래가는 추세, 반복되는 계절, 알 수 없는 순환, 설명 안 되는 불규칙)": (
        "분해시계열 4대 요인",
        "오래가는 추세, 반복되는 계절, 알 수 없는 순환, 설명 안 되는 불규칙",
    ),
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
