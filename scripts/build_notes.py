"""notes_description.md -> notes.json

단원별 정리 노트 원자료를 블록 단위 JSON으로 변환한다.

플래시카드/예상문제 빌드와 같은 "원자료 md -> 빌드 스크립트 -> JSON" 파이프라인이지만,
노트는 서식이 풍부해(문단/불릿/표/강조박스) 마크다운을 그대로 넘기지 않고 블록 배열로 파싱한다.
런타임(js/note.js)이 마크다운 파서 없이 escapeHtml 후 DOM을 만들 수 있게 하기 위함이며,
인라인 서식은 **굵게** 하나만 허용해 문자열 그대로 담는다.

build_quiz.py와 같은 정책: 검증 실패 시 JSON을 쓰지 않고 종료 코드 1로 끝낸다.
서식이 어긋난 줄을 조용히 누락시키면 노트에서 내용이 통째로 사라지기 때문이다.
"""

import json
import re
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "data" / "notes_description.md"
OUT = Path(__file__).resolve().parent.parent / "data" / "notes.json"

SUBJECT_NAMES = {
    "1": "빅데이터 분석 기획",
    "2": "빅데이터 탐색",
    "3": "빅데이터 모델링",
    "4": "빅데이터 결과 해석",
}

UNIT_RE = re.compile(r"^## 과목(\d)-(\d)\.\s*(.+)$")
SECTION_RE = re.compile(r"^### (.+)$")
LIST_RE = re.compile(r"^(\s*)- (.+)$")
CALLOUT_RE = re.compile(r"^> \[(.+?)\]\s*(.+)$")
TABLE_SEP_RE = re.compile(r"^\|[\s:|-]+\|$")

MAX_LIST_LEVEL = 1
INDENT_PER_LEVEL = 2


class BuildError(Exception):
    """서식 오류. 줄 번호와 함께 모아 두었다가 마지막에 한꺼번에 보고한다."""


def split_table_row(line):
    """`| a | b |` -> ["a", "b"] (양끝 빈 칸 제거)."""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


class Parser:
    def __init__(self, lines):
        self.lines = lines
        self.errors = []
        self.notes = []
        self.note = None
        self.section = None
        # 여러 줄에 걸친 블록(문단/불릿/표)을 모으는 버퍼. 빈 줄이나 다른 종류의 줄을 만나면 확정한다.
        self.pending = None

    def error(self, lineno, message):
        self.errors.append(f"  {SRC.name}:{lineno}: {message}")

    def check_bold(self, lineno, text):
        # `**`가 홀수면 굵게 표시가 닫히지 않은 것 -> 화면에 별표가 그대로 노출된다.
        if text.count("**") % 2 != 0:
            self.error(lineno, f"굵게(**) 표시가 닫히지 않았습니다: {text[:40]}")

    def flush(self):
        """모으던 블록을 확정해 현재 섹션에 넣는다."""
        if self.pending is None:
            return
        kind = self.pending["type"]

        if kind == "p":
            block = {"type": "p", "text": " ".join(self.pending["lines"])}
        elif kind == "list":
            block = {"type": "list", "items": self.pending["items"]}
        elif kind == "table":
            rows = self.pending["rows"]
            block = {"type": "table", "headers": rows[0], "rows": rows[1:]}
        else:
            raise AssertionError(kind)

        self.section["blocks"].append(block)
        self.pending = None

    def start_unit(self, lineno, match):
        self.flush()
        subject_no, unit_no, unit_title = match.groups()
        note_id = f"{subject_no}-{unit_no}"
        if any(n["id"] == note_id for n in self.notes):
            self.error(lineno, f"단원 id가 중복됩니다: {note_id}")
        self.note = {
            "id": note_id,
            "subject": SUBJECT_NAMES[subject_no],
            "unit": unit_title.strip(),
            "title": f"과목{subject_no}-{unit_no}. {unit_title.strip()}",
            "sections": [],
        }
        self.notes.append(self.note)
        self.section = None

    def start_section(self, lineno, match):
        self.flush()
        title = match.group(1).strip()
        self.check_bold(lineno, title)
        if any(s["title"] == title for s in self.note["sections"]):
            self.error(lineno, f"같은 단원 안에 섹션 제목이 중복됩니다: {title}")
        self.section = {"title": title, "blocks": []}
        self.note["sections"].append(self.section)

    def add_list_item(self, lineno, match):
        indent, text = match.groups()
        self.check_bold(lineno, text)
        if len(indent) % INDENT_PER_LEVEL != 0:
            self.error(lineno, f"불릿 들여쓰기는 {INDENT_PER_LEVEL}칸 단위여야 합니다 ({len(indent)}칸)")
            return
        level = len(indent) // INDENT_PER_LEVEL
        if level > MAX_LIST_LEVEL:
            self.error(lineno, f"불릿은 {MAX_LIST_LEVEL + 1}단계까지만 지원합니다 ({level + 1}단계)")
            return

        if self.pending is None or self.pending["type"] != "list":
            self.flush()
            self.pending = {"type": "list", "items": []}
        if level > 0 and not self.pending["items"]:
            self.error(lineno, "하위 불릿이 상위 불릿 없이 시작했습니다")
            return
        self.pending["items"].append({"level": level, "text": text.strip()})

    def add_table_row(self, lineno, line):
        cells = split_table_row(line)
        for cell in cells:
            self.check_bold(lineno, cell)

        if self.pending is None or self.pending["type"] != "table":
            self.flush()
            self.pending = {"type": "table", "rows": [], "headerLine": lineno}
            self.pending["rows"].append(cells)
            return

        rows = self.pending["rows"]
        # 머리글 바로 다음 줄은 반드시 `| --- | --- |` 구분줄이어야 한다(마크다운으로도 표로 읽히도록).
        if len(rows) == 1 and not self.pending.get("sepSeen"):
            self.error(lineno, "표 머리글 다음 줄은 `| --- | --- |` 구분줄이어야 합니다")
            return
        if len(cells) != len(rows[0]):
            self.error(lineno, f"표 칸 수가 머리글과 다릅니다 (머리글 {len(rows[0])}칸, 이 줄 {len(cells)}칸)")
            return
        rows.append(cells)

    def add_table_separator(self, lineno, line):
        if self.pending is None or self.pending["type"] != "table" or len(self.pending["rows"]) != 1:
            self.error(lineno, "표 구분줄(`| --- |`)이 머리글 바로 다음에 있지 않습니다")
            return
        if len(split_table_row(line)) != len(self.pending["rows"][0]):
            self.error(lineno, "표 구분줄의 칸 수가 머리글과 다릅니다")
            return
        self.pending["sepSeen"] = True

    def add_callout(self, lineno, match):
        label, text = match.groups()
        self.check_bold(lineno, text)
        self.flush()
        self.section["blocks"].append({"type": "tip", "label": label.strip(), "text": text.strip()})

    def add_paragraph_line(self, lineno, line):
        self.check_bold(lineno, line)
        if self.pending is None or self.pending["type"] != "p":
            self.flush()
            self.pending = {"type": "p", "lines": []}
        self.pending["lines"].append(line.strip())

    def parse(self):
        for lineno, raw in enumerate(self.lines, start=1):
            line = raw.rstrip()

            unit_match = UNIT_RE.match(line)
            if unit_match:
                self.start_unit(lineno, unit_match)
                continue

            # 첫 단원 제목 전의 안내 문구(목적/서식 규칙/체크리스트)는 원자료용이라 그대로 흘려보낸다.
            if self.note is None:
                continue

            if not line.strip():
                self.flush()
                continue

            # 단원 구분선. 노트 본문에는 넣지 않는다.
            if line.strip() == "---":
                self.flush()
                continue

            section_match = SECTION_RE.match(line)
            if section_match:
                self.start_section(lineno, section_match)
                continue

            if line.startswith("#"):
                self.error(lineno, f"인식할 수 없는 제목 서식입니다 (`## 과목N-M.` 또는 `### 제목`): {line[:40]}")
                continue

            if self.section is None:
                self.error(lineno, f"섹션(`### 제목`) 없이 본문이 시작됐습니다: {line.strip()[:40]}")
                continue

            if TABLE_SEP_RE.match(line.strip()):
                self.add_table_separator(lineno, line.strip())
                continue

            if line.strip().startswith("|"):
                if not line.strip().endswith("|"):
                    self.error(lineno, "표 줄은 `|`로 시작하고 `|`로 끝나야 합니다")
                    continue
                self.add_table_row(lineno, line.strip())
                continue

            if line.strip().startswith(">"):
                callout_match = CALLOUT_RE.match(line.strip())
                if not callout_match:
                    self.error(lineno, "강조 박스는 `> [라벨] 본문` 형식이어야 합니다")
                    continue
                self.add_callout(lineno, callout_match)
                continue

            list_match = LIST_RE.match(line)
            if list_match:
                self.add_list_item(lineno, list_match)
                continue

            self.add_paragraph_line(lineno, line)

        self.flush()
        return self.notes


def validate(notes, parser):
    for note in notes:
        if not note["sections"]:
            parser.errors.append(f"  {note['title']}: 섹션이 하나도 없습니다")
        for section in note["sections"]:
            if not section["blocks"]:
                parser.errors.append(f"  {note['title']} / {section['title']}: 내용이 비어 있습니다")
            for block in section["blocks"]:
                if block["type"] == "table" and not block["rows"]:
                    parser.errors.append(
                        f"  {note['title']} / {section['title']}: 표에 머리글만 있고 내용 줄이 없습니다"
                    )


def count_blocks(notes):
    counts = {}
    for note in notes:
        for section in note["sections"]:
            for block in section["blocks"]:
                counts[block["type"]] = counts.get(block["type"], 0) + 1
    return counts


def build():
    parser = Parser(SRC.read_text(encoding="utf-8").splitlines())
    notes = parser.parse()
    validate(notes, parser)

    if parser.errors:
        print(f"FAILED: 서식 오류 {len(parser.errors)}건 — notes.json을 쓰지 않았습니다.")
        for message in parser.errors:
            print(message)
        return 1

    if not notes:
        print("FAILED: 단원(`## 과목N-M. 제목`)을 하나도 찾지 못했습니다.")
        return 1

    total_sections = sum(len(n["sections"]) for n in notes)
    counts = count_blocks(notes)

    payload = {
        "generatedFrom": "data/notes_description.md",
        "noteCount": len(notes),
        "sectionCount": total_sections,
        "blockCounts": counts,
        "notes": notes,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"notes={len(notes)} sections={total_sections} blocks={counts}")
    for note in notes:
        blocks = sum(len(s["blocks"]) for s in note["sections"])
        print(f"  {note['id']} {note['unit']}: {len(note['sections'])} sections, {blocks} blocks")
    return 0


if __name__ == "__main__":
    sys.exit(build())
