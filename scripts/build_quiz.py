"""data/quiz_description.md를 파싱해 data/quiz.json을 생성한다.

build_flashcards.py와 같은 구조지만, 4지선다 문항은 형식이 어긋나면 학습이 아니라
오답 처리 자체가 망가지므로(선택지 3개, 정답 문자 오타 등) 검증을 통과하지 못하면
JSON을 쓰지 않고 에러와 함께 종료한다.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "data" / "quiz_description.md"
OUT = Path(__file__).resolve().parent.parent / "data" / "quiz.json"

SUBJECT_NAMES = {
    "1": "빅데이터 분석 기획",
    "2": "빅데이터 탐색",
    "3": "빅데이터 모델링",
    "4": "빅데이터 결과 해석",
}

CHOICE_LETTERS = ["a", "b", "c", "d"]

UNIT_RE = re.compile(r"^## 과목(\d)-(\d)\.\s*(.+)$")
SECTION_RE = re.compile(r"^### (.+)$")
QUESTION_RE = re.compile(r"^\d+\.\s+(.+)$")
CHOICE_RE = re.compile(r"^\s+- ([a-d])\.\s+(.+)$")
ANSWER_RE = re.compile(r"^\s+- 정답:\s*([a-d])\s*$")
EXPLANATION_RE = re.compile(r"^\s+- 해설:\s*(.+)$")
# 선택지/정답/해설의 이어쓰기 줄 (들여쓰기 되어 있고 "- "로 시작하지 않음)
CONTINUATION_RE = re.compile(r"^\s+(?!- )(\S.*)$")


class Question:
    """파싱 중인 문항 하나. 완결되면 to_dict()로 JSON 형태가 된다."""

    def __init__(self, unit_id, section, prompt, line_no):
        self.unit_id = unit_id
        self.section = section
        self.prompt = prompt
        self.line_no = line_no
        self.choices = []  # [(letter, text)]
        self.answer_letter = None
        self.explanation = None
        self.index = None  # 단원 내 순번 (완결 시 부여)
        self.last_field = "prompt"  # 이어쓰기 줄을 어디에 붙일지 추적

    @property
    def id(self):
        return f"q{self.unit_id}-{self.index}"

    def append_continuation(self, text):
        if self.last_field == "prompt":
            self.prompt += " " + text
        elif self.last_field == "choice":
            letter, existing = self.choices[-1]
            self.choices[-1] = (letter, existing + " " + text)
        elif self.last_field == "explanation":
            self.explanation += " " + text

    def validate(self):
        """문항이 완결·정합한지 검사해 에러 메시지 목록을 돌려준다."""
        errors = []
        where = f"{self.id} (line {self.line_no})"

        letters = [letter for letter, _ in self.choices]
        if letters != CHOICE_LETTERS:
            errors.append(
                f"{where}: 선택지는 a~d 4개여야 하는데 {letters or '없음'} 입니다."
            )

        if self.answer_letter is None:
            errors.append(f"{where}: '- 정답: x' 줄이 없습니다.")
        elif self.answer_letter not in letters:
            errors.append(
                f"{where}: 정답이 '{self.answer_letter}'인데 해당 선택지가 없습니다."
            )

        if not self.explanation:
            errors.append(f"{where}: '- 해설:' 줄이 없습니다.")

        texts = [text.strip() for _, text in self.choices]
        duplicates = [t for t, n in Counter(texts).items() if n > 1]
        if duplicates:
            errors.append(f"{where}: 선택지 내용이 중복됩니다 → {duplicates}")

        return errors

    def to_dict(self, subject_no, unit_title):
        return {
            "id": self.id,
            "setId": self.unit_id,
            "subject": SUBJECT_NAMES[subject_no],
            "unit": unit_title,
            "section": self.section,
            "question": self.prompt.strip(),
            "choices": [text.strip() for _, text in self.choices],
            "answer": CHOICE_LETTERS.index(self.answer_letter),
            "explanation": self.explanation.strip(),
        }


def build():
    # 문항 텍스트에 화살표(->) 같은 비-cp949 문자가 흔해서, 검증 에러를 그대로 출력하면
    # 윈도우 기본 콘솔(cp949)에서 UnicodeEncodeError로 죽는다.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if not SRC.exists():
        print(f"ERROR: {SRC} 가 없습니다.")
        return 1

    lines = SRC.read_text(encoding="utf-8").splitlines()

    sets = []
    current_set = None
    current_section = None
    current_question = None
    question_counter = 0
    errors = []
    in_code_block = False
    in_comment = False

    def finish_question():
        """작성 중이던 문항을 검증 후 현재 단원에 담는다."""
        nonlocal current_question
        if current_question is None:
            return
        question_errors = current_question.validate()
        errors.extend(question_errors)
        if not question_errors:
            current_set["questions"].append(
                current_question.to_dict(
                    current_set["id"].split("-")[0], current_set["unit"]
                )
            )
        current_question = None

    for line_no, line in enumerate(lines, start=1):
        # 형식 설명용 코드블록/주석 안의 예시는 실제 문항으로 세지 않는다.
        if line.strip().startswith("```"):
            in_code_block = not in_code_block
            continue
        if "<!--" in line:
            in_comment = True
        if "-->" in line:
            in_comment = False
            continue
        if in_code_block or in_comment:
            continue

        unit_match = UNIT_RE.match(line)
        if unit_match:
            finish_question()
            subject_no, unit_no, unit_title = unit_match.groups()
            current_set = {
                "id": f"{subject_no}-{unit_no}",
                "subject": SUBJECT_NAMES[subject_no],
                "unit": unit_title,
                "title": f"과목{subject_no}-{unit_no}. {unit_title}",
                "questions": [],
            }
            sets.append(current_set)
            current_section = None
            question_counter = 0
            continue

        if current_set is None:
            continue

        section_match = SECTION_RE.match(line)
        if section_match:
            finish_question()
            current_section = section_match.group(1).strip()
            continue

        question_match = QUESTION_RE.match(line)
        if question_match:
            finish_question()
            question_counter += 1
            current_question = Question(
                current_set["id"], current_section, question_match.group(1), line_no
            )
            current_question.index = question_counter
            continue

        if current_question is None:
            continue

        choice_match = CHOICE_RE.match(line)
        if choice_match:
            letter, text = choice_match.groups()
            current_question.choices.append((letter, text))
            current_question.last_field = "choice"
            continue

        answer_match = ANSWER_RE.match(line)
        if answer_match:
            current_question.answer_letter = answer_match.group(1)
            current_question.last_field = "answer"
            continue

        explanation_match = EXPLANATION_RE.match(line)
        if explanation_match:
            current_question.explanation = explanation_match.group(1)
            current_question.last_field = "explanation"
            continue

        continuation_match = CONTINUATION_RE.match(line)
        if continuation_match:
            current_question.append_continuation(continuation_match.group(1).strip())
            continue

        # 빈 줄은 문항 안에서 허용(선택지와 해설 사이 등), 그 외 정체불명 줄은 문항 종료로 본다.
        if line.strip():
            finish_question()

    finish_question()

    all_questions = [q for s in sets for q in s["questions"]]

    ids = [q["id"] for q in all_questions]
    duplicate_ids = [i for i, n in Counter(ids).items() if n > 1]
    if duplicate_ids:
        errors.append(f"문항 id가 중복됩니다 → {duplicate_ids}")

    if errors:
        print(f"검증 실패 ({len(errors)}건) - {OUT.name}을 생성하지 않았습니다.\n")
        for e in errors:
            print(f"  - {e}")
        return 1

    payload = {
        "generatedFrom": "data/quiz_description.md",
        "setCount": len(sets),
        "questionCount": len(all_questions),
        "sets": sets,
    }

    OUT.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"sets={len(sets)} questions={len(all_questions)}")
    for s in sets:
        print(f"  {s['id']} {s['unit']}: {len(s['questions'])} questions")

    # 정답이 특정 위치에 몰리면 찍어서 맞힐 수 있으므로 분포를 확인시켜 준다.
    if all_questions:
        distribution = Counter(q["answer"] for q in all_questions)
        summary = " ".join(
            f"{CHOICE_LETTERS[i]}={distribution.get(i, 0)}" for i in range(4)
        )
        print(f"answer distribution: {summary}")
        expected = len(all_questions) / 4
        if any(distribution.get(i, 0) > expected * 1.75 for i in range(4)):
            print(
                "WARNING: 정답 위치가 한쪽으로 치우쳤습니다. 선택지 순서를 섞는 것을 권장합니다."
            )

    return 0


if __name__ == "__main__":
    sys.exit(build())
