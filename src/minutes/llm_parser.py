"""회의록 LLM 파서: Anthropic Messages API 의 구조화 출력으로 할 일을 뽑는다."""

import json
from typing import Any

from src.board_rules import MAX_TITLE
from src.models import PRIORITY_HIGH, PRIORITY_LOW, PRIORITY_NORMAL, Candidate

MAX_OUTPUT_TOKENS = 8000
MAX_ITEMS = 100
PRIORITY_NAMES = {"high": PRIORITY_HIGH, "normal": PRIORITY_NORMAL, "low": PRIORITY_LOW}
SYSTEM_PROMPT = (
    "너는 회의록에서 팀이 앞으로 해야 할 일(액션 아이템)만 뽑는 도우미다. "
    "결정 사항·논의 내용·이미 끝난 일은 넣지 않는다. "
    "각 할 일은 짧은 한 문장 제목으로, 회의록에 담당자 이름이 있으면 제목 끝에 괄호로 붙인다. "
    "급하거나 중요하다고 한 일은 high, 나중에 해도 된다고 한 일은 low, 나머지는 normal 이다. "
    "할 일이 없으면 빈 목록을 돌려준다."
)
PRIORITY_FIELD = {"type": "string", "enum": list(PRIORITY_NAMES)}


def items_schema(fields: dict[str, dict]) -> dict:
    """구조화 출력 스키마 {"items": [{칸...}]}. 칸은 모두 필수다 (할 일 정리 task_ai 도 쓴다)."""
    return {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": fields,
                    "required": list(fields),
                    "additionalProperties": False,
                },
            }
        },
        "required": ["items"],
        "additionalProperties": False,
    }


OUTPUT_SCHEMA = items_schema({"title": {"type": "string"}, "priority": PRIORITY_FIELD})


class ParseError(Exception):
    """LLM 응답을 할 일 목록으로 쓸 수 없을 때. 호출한 쪽이 규칙 파서로 대신한다."""


def response_json(response: Any) -> dict:
    """구조화 출력 응답의 첫 글 조각을 JSON 으로. 거절·잘림·형식 오류는 ParseError (B12 도 쓴다)."""
    try:
        return json.loads(_response_text(response))
    except json.JSONDecodeError as err:
        raise ParseError("LLM 응답이 JSON 이 아니에요") from err


def _response_text(response: Any) -> str:
    if response.stop_reason == "refusal":
        raise ParseError("LLM 이 이 요청 처리를 거절했어요")
    if response.stop_reason == "max_tokens":
        raise ParseError("LLM 응답이 너무 길어 잘렸어요")
    texts = [block.text for block in response.content if block.type == "text"]
    if not texts:
        raise ParseError("LLM 응답에 글이 없어요")
    return texts[0]


def to_candidates(payload: dict) -> list[Candidate]:
    items = payload.get("items") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        raise ParseError("LLM 응답 형식이 달라요")
    candidates = []
    for item in items[:MAX_ITEMS]:
        title = " ".join(str(item.get("title", "")).split())[:MAX_TITLE]
        priority = PRIORITY_NAMES.get(item.get("priority"), PRIORITY_NORMAL)
        if title:
            candidates.append(Candidate(title=title, priority=priority))
    return candidates


def parse_llm(text: str, client: Any, model: str) -> list[Candidate]:
    """client 는 anthropic.Anthropic (시험에서는 같은 모양의 가짜)."""
    response = client.messages.create(
        model=model,
        max_tokens=MAX_OUTPUT_TOKENS,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"<minutes>\n{text}\n</minutes>"}],
        # 단순 추출이라 생각 깊이를 낮춰 빠르고 싸게 한다.
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA}},
    )
    return to_candidates(response_json(response))
