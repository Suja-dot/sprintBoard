"""회의록 서비스: 글 읽기, 후보 뽑기(LLM 실패 시 규칙으로), 일괄 등록(requester = ALL)."""

import logging
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypeVar

import anthropic

from src.board import REQUESTER_ALL, create_task
from src.board_rules import check_priority
from src.config import Settings
from src.db import transaction, utc_now_iso
from src.errors import ValidationError
from src.minutes.llm_parser import ParseError, parse_llm
from src.minutes.rule_parser import parse_rules
from src.models import Candidate, MinutesUpload, TaskDraft
from src.sprints import get_sprint

MAX_MINUTES_BYTES = 200 * 1024
MAX_FILENAME = 100
MAX_COMMIT_ITEMS = 100
TEXT_ENCODINGS = ("utf-8-sig", "cp949")
PARSERS = ("rule", "llm")
log = logging.getLogger(__name__)
T = TypeVar("T")


@dataclass(frozen=True)
class ParseResult:
    candidates: list[Candidate]
    parser_used: str
    fallback_reason: str | None = None


def decode_minutes(data: bytes) -> str:
    check_size(data)
    for encoding in TEXT_ENCODINGS:
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValidationError("회의록은 UTF-8 또는 CP949 글 파일(.txt·.md)로 올려 주세요.")


def check_size(data: bytes) -> None:
    if len(data) > MAX_MINUTES_BYTES:
        raise ValidationError("회의록은 200KB 이하로 올려 주세요.")
    if not data.strip():
        raise ValidationError("회의록 내용이 비어 있어요.")


def make_client(api_key: str) -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=api_key)


def run_llm(
    settings: Settings, call: Callable[[Any], T], purpose: str
) -> tuple[T | None, str | None]:
    """call(client) 을 부른다. 키가 없거나 실패하면 (None, 이유). 회의록·보고서(B12)가 함께 쓴다.

    purpose 는 로그에 남길 용도 이름 — 내용(회의록·할 일)은 로그에 남기지 않고 실패 종류만 남긴다.
    """
    if not settings.anthropic_api_key:
        return None, "LLM 키가 없어요"
    try:
        return call(make_client(settings.anthropic_api_key)), None
    except ParseError as err:
        reason = str(err)
    except anthropic.RateLimitError:
        reason = "LLM 사용량 한도에 걸렸어요"
    except anthropic.APIStatusError as err:
        reason = f"LLM 서버 오류({err.status_code})"
    except anthropic.APIConnectionError:
        reason = "LLM 서버에 연결하지 못했어요"
    log.warning("%s LLM 실패: %s", purpose, reason)
    return None, reason


def _try_llm(text: str, settings: Settings) -> tuple[list[Candidate] | None, str | None]:
    candidates, reason = run_llm(
        settings, lambda client: parse_llm(text, client, settings.llm_model), "회의록")
    if candidates is None:
        return None, f"{reason}. 규칙으로 대신 뽑았어요."
    return candidates, None


def extract_candidates(text: str, settings: Settings, use_llm: bool) -> ParseResult:
    check_size(text.encode("utf-8"))
    if use_llm:
        candidates, reason = _try_llm(text, settings)
        if candidates is not None:
            return ParseResult(candidates, "llm")
        return ParseResult(parse_rules(text), "rule", reason)
    return ParseResult(parse_rules(text), "rule")


def _check_upload(upload: MinutesUpload) -> None:
    check_size(upload.text.encode("utf-8"))
    if upload.parser not in PARSERS:
        raise ValidationError("파서 종류가 올바르지 않아요.")
    if not upload.candidates:
        raise ValidationError("등록할 할 일을 하나 이상 골라 주세요.")
    if len(upload.candidates) > MAX_COMMIT_ITEMS:
        raise ValidationError(f"한 번에 {MAX_COMMIT_ITEMS}개까지 등록할 수 있어요.")
    for candidate in upload.candidates:
        check_priority(candidate.priority)


def commit_minutes(
    conn: sqlite3.Connection, actor_id: int, sprint_id: int, upload: MinutesUpload
) -> list[dict]:
    _check_upload(upload)
    get_sprint(conn, sprint_id)
    filename = (upload.filename or "붙여넣은 회의록").strip()[:MAX_FILENAME]
    with transaction(conn):
        cursor = conn.execute(
            "INSERT INTO minutes (sprint_id, uploaded_by, filename, content, parser, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (sprint_id, actor_id, filename, upload.text, upload.parser, utc_now_iso()),
        )
        # create_task 가 권한·지난 스프린트 검사를 하고, 실패하면 회의록 저장까지 함께 되돌린다.
        return [
            create_task(
                conn,
                actor_id,
                sprint_id,
                TaskDraft(
                    title=candidate.title,
                    priority=candidate.priority,
                    requester=REQUESTER_ALL,
                    minutes_id=cursor.lastrowid,
                ),
            )
            for candidate in upload.candidates
        ]
