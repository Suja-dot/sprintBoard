"""막 적은 글을 할 일로 정리하기 (할 일 붙이기 창의 'AI로 정리').

생각나는 대로 나열한 글에서 할 일마다 짧은 제목·설명·우선순위를 뽑는다. AI 는 내 정보에 등록한 내 키
(없으면 서버 키)로 부르고, 키가 없거나 AI 가 안 되면 한 줄을 할 일 하나로 나눈다(글머리표·번호는
뗀다).
붙이기 전에 사람이 고르고 고친 뒤 붙이며, 요청한 사람은 붙인 사람이다.
"""

import re
from dataclasses import dataclass
from typing import Any

from src.board_rules import MAX_DESCRIPTION, MAX_TITLE
from src.minutes.llm_parser import (
    PRIORITY_FIELD,
    PRIORITY_NAMES,
    ParseError,
    items_schema,
    response_json,
)
from src.models import PRIORITY_NORMAL

MAX_OUTPUT_TOKENS = 8000
MAX_ITEMS = 50
MAX_TEXT = 5000
LIST_MARK = re.compile(r"^\s*(?:[-*•·]|\d+[.)]|\[[ xX]?\])\s*")
SYSTEM_PROMPT = (
    "너는 팀원이 생각나는 대로 적은 글을 스프린트 보드에 붙일 할 일 목록으로 정리하는 도우미다. "
    "할 일마다 무엇을 할지 바로 알 수 있는 짧은 제목(40자 안쪽)을 짓고, 글에 있는 자세한 내용"
    "(배경·조건·링크·숫자)은 설명에 정리한다. 설명할 내용이 없으면 설명은 빈 글로 둔다. "
    "같은 일은 하나로 합치고, 할 일이 아닌 잡담·감상은 뺀다. 글에 없는 내용은 지어내지 않는다. "
    "급하다·오늘·바로 같은 말이 있으면 high, 나중에·여유 같은 말이 있으면 low, 나머지는 normal"
    " 이다. "
    "할 일이 없으면 빈 목록을 돌려준다."
)
OUTPUT_SCHEMA = items_schema(
    {"title": {"type": "string"}, "description": {"type": "string"}, "priority": PRIORITY_FIELD}
)


@dataclass(frozen=True)
class TaskIdea:
    title: str
    description: str
    priority: int

    def as_dict(self) -> dict:
        return {"title": self.title, "description": self.description, "priority": self.priority}


def _squeeze(text: object, limit: int) -> str:
    return " ".join(str(text or "").split())[:limit]


def to_ideas(payload: dict) -> list[TaskIdea]:
    items = payload.get("items") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        raise ParseError("LLM 응답 형식이 달라요")
    ideas = []
    for item in items[:MAX_ITEMS]:
        if not isinstance(item, dict):
            continue
        title = _squeeze(item.get("title"), MAX_TITLE)
        description = str(item.get("description") or "").strip()[:MAX_DESCRIPTION]
        if title:
            ideas.append(
                TaskIdea(
                    title, description, PRIORITY_NAMES.get(item.get("priority"), PRIORITY_NORMAL)
                )
            )
    return ideas


def organize_llm(text: str, client: Any, model: str) -> list[TaskIdea]:
    """client 는 anthropic.Anthropic (시험에서는 같은 모양의 가짜)."""
    response = client.messages.create(
        model=model,
        max_tokens=MAX_OUTPUT_TOKENS,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"<notes>\n{text}\n</notes>"}],
        # 정리만 하면 되는 일이라 생각 깊이를 낮춰 빠르고 싸게 한다.
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA}},
    )
    return to_ideas(response_json(response))


def organize_lines(text: str) -> list[TaskIdea]:
    """AI 없이: 빈 줄이 아닌 줄 하나를 할 일 하나로 (글머리표·번호·체크칸은 뗀다)."""
    ideas = []
    for line in text.splitlines():
        title = _squeeze(LIST_MARK.sub("", line), MAX_TITLE)
        if title:
            ideas.append(TaskIdea(title, "", PRIORITY_NORMAL))
    return ideas[:MAX_ITEMS]
