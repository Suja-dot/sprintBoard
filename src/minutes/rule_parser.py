"""회의록 규칙 파서: 체크박스·TODO 줄·액션 아이템 절의 글머리표를 할 일 후보로 뽑는다."""

import re

from src.board_rules import MAX_TITLE
from src.models import PRIORITY_HIGH, PRIORITY_LOW, PRIORITY_NORMAL, Candidate

CHECKBOX = re.compile(r"^[-*+•]\s*\[\s?\]\s*(?P<body>.+)$")
CHECKED = re.compile(r"^[-*+•]\s*\[[xX]\]")
PREFIXED = re.compile(
    r"^(?:[-*+•]\s*)?(?:TODO|할\s?일|AI|액션\s?아이템|Action\s?Items?)\s*[:：]\s*(?P<body>.*)$",
    re.IGNORECASE,
)
BULLET = re.compile(r"^(?:[-*+•]|\d+[.)])\s+(?P<body>.+)$")
HEADING = re.compile(r"^#{1,6}\s*(?P<body>.+?)\s*:?\s*$")
ACTION_HEADINGS = ("액션아이템", "actionitems", "actionitem", "할일", "할일목록", "todo", "todos")

# 보드에 보이는 이름(급해요!·곧 해요·여유 있어요)으로 적어도 알아듣는다. 예전 이름 '보통이에요'도.
PRIORITY_WORDS = {
    "높음": PRIORITY_HIGH,
    "급해요": PRIORITY_HIGH,
    "보통": PRIORITY_NORMAL,
    "보통이에요": PRIORITY_NORMAL,
    "곧해요": PRIORITY_NORMAL,
    "낮음": PRIORITY_LOW,
    "여유": PRIORITY_LOW,
    "여유있어요": PRIORITY_LOW,
    "P1": PRIORITY_HIGH,
    "P2": PRIORITY_NORMAL,
    "P3": PRIORITY_LOW,
}
PRIORITY_TAG = re.compile(
    r"[\[(]\s*(높음|급해요!?|보통이에요|보통|곧\s*해요|낮음|여유\s*있어요|여유|P[123])\s*[\])]",
    re.IGNORECASE,
)
TRAILING_BANG = re.compile(r"\s*!+\s*$")


def _normalize_heading(text: str) -> str:
    return re.sub(r"[\s:：]", "", text).lower()


def split_priority(text: str) -> tuple[str, int]:
    """우선순위 표시를 떼고 (제목, 우선순위). 표시가 없으면 보통."""
    priority = PRIORITY_NORMAL
    match = PRIORITY_TAG.search(text)
    if match:
        word = re.sub(r"[\s!]", "", match.group(1))
        priority = PRIORITY_WORDS.get(word.upper(), PRIORITY_WORDS.get(word))
        text = PRIORITY_TAG.sub("", text, count=1)
    if TRAILING_BANG.search(text):
        # 끝의 느낌표는 "급함" 표시로 보고 높음으로 둔다.
        priority = PRIORITY_HIGH
        text = TRAILING_BANG.sub("", text)
    return " ".join(text.split())[:MAX_TITLE], priority


class _Scanner:
    """줄을 하나씩 보며 지금 액션 아이템 절 안인지 기억한다. 절은 다음 제목까지 이어진다."""

    def __init__(self) -> None:
        self.in_action = False

    def body_of(self, line: str) -> str | None:
        heading = HEADING.match(line)
        if heading:
            self.in_action = _normalize_heading(heading.group("body")) in ACTION_HEADINGS
            return None
        if CHECKED.match(line):  # 이미 끝난 항목
            return None
        checkbox = CHECKBOX.match(line)
        if checkbox:
            return checkbox.group("body")
        prefixed = PREFIXED.match(line)
        if prefixed:
            return self._prefixed_body(prefixed.group("body").strip())
        bullet = BULLET.match(line)
        return bullet.group("body") if bullet and self.in_action else None

    def _prefixed_body(self, body: str) -> str | None:
        if not body:  # "할 일:" 처럼 혼자 있는 줄은 절 제목으로 본다
            self.in_action = True
            return None
        return body


def parse_rules(text: str) -> list[Candidate]:
    scanner = _Scanner()
    seen: set[str] = set()
    candidates: list[Candidate] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        body = scanner.body_of(raw.strip())
        if body is None:
            continue
        title, priority = split_priority(body)
        key = title.casefold()
        if not title or key in seen:
            continue
        seen.add(key)
        candidates.append(Candidate(title=title, priority=priority, source_line=number))
    return candidates
