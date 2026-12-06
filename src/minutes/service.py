"""회의록 서비스: 글 읽기, 후보 뽑기(LLM 실패 시 규칙으로), 일괄 등록(requester = ALL).

음성 녹음은 받지 않는다. 녹음은 클로바노트·휴대폰 녹음 앱·화상회의(Zoom·Teams·Meet) 자동 기록으로
글자를 받아
붙여넣거나 올린다. 화상회의 자막 파일(.vtt·.srt)은 번호·시각 줄을 빼고 말한 내용만 남긴다.
"""

import logging
import re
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
MAX_API_KEY_LEN = 300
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
    raise ValidationError("회의록은 UTF-8 또는 CP949 글 파일(.txt·.md·.vtt·.srt)로 올려 주세요.")


# 자막의 시각 줄: '00:01:02.345 --> 00:01:05.000' (WebVTT) · '00:01:02,345 --> …' (SRT)
SUBTITLE_TIME = re.compile(r"^\s*(\d{1,2}:)?\d{1,2}:\d{2}[.,]\d{3}\s*-->")
SUBTITLE_CUE_NUMBER = re.compile(r"\d+")
SUBTITLE_HEADERS = ("WEBVTT", "NOTE", "Kind:", "Language:", "STYLE", "REGION")
SUBTITLE_VOICE = re.compile(r"<v(?:\.[^\s>]*)?\s+([^>]+)>")  # <v 민지> → '민지: '
SUBTITLE_TAG = re.compile(r"</?[^>]+>")


def readable_minutes(text: str) -> str:
    """화상회의 자막(.vtt·.srt)이면 번호·시각·머리말 줄을 빼고 말한 줄만 남긴다. 보통 회의록은
    그대로.
    """
    lines = text.splitlines()
    if not any(SUBTITLE_TIME.match(line) for line in lines):
        return text
    spoken = []
    for raw in lines:
        line = raw.strip()
        if (
            not line
            or SUBTITLE_TIME.match(line)
            or SUBTITLE_CUE_NUMBER.fullmatch(line)
            or line.startswith(SUBTITLE_HEADERS)
        ):
            continue
        line = SUBTITLE_TAG.sub(
            "", SUBTITLE_VOICE.sub(lambda match: f"{match.group(1).strip()}: ", line)
        ).strip()
        if line and (not spoken or spoken[-1] != line):  # 자동 자막은 같은 줄이 겹쳐 나오기도 한다
            spoken.append(line)
    return "\n".join(spoken)


def check_size(data: bytes) -> None:
    if len(data) > MAX_MINUTES_BYTES:
        raise ValidationError("회의록은 200KB 이하로 올려 주세요.")
    if not data.strip():
        raise ValidationError("회의록 내용이 비어 있어요.")


def make_client(api_key: str) -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=api_key)


def clean_api_key(api_key: str | None) -> str | None:
    """사람이 직접 넣은 개인 키. 이번 요청에만 쓰고 저장·기록하지 않는다."""
    key = (api_key or "").strip()
    if not key:
        return None
    if len(key) > MAX_API_KEY_LEN or not key.isascii() or any(ch.isspace() for ch in key):
        raise ValidationError("API 키 형식이 올바르지 않아요.")
    return key


def run_llm(
    settings: Settings, call: Callable[[Any], T], purpose: str, api_key: str | None = None
) -> tuple[T | None, str | None]:
    """call(client) 을 부른다. 키가 없거나 실패하면 (None, 이유). 회의록·보고서(B12)가 함께 쓴다.

    api_key 를 주면(사람이 넣은 개인 키) 서버 키 대신 쓴다.
    purpose 는 로그에 남길 용도 이름 — 내용(회의록·할 일)과 키는 로그에 남기지 않고 실패 종류만
    남긴다.
    """
    key = api_key or settings.anthropic_api_key
    if not key:
        return None, "AI 키가 없어요"
    try:
        return call(make_client(key)), None
    except ParseError as err:
        reason = str(err)
    except anthropic.AuthenticationError:
        reason = "API 키가 올바르지 않아요"
    except anthropic.RateLimitError:
        reason = "LLM 사용량 한도에 걸렸어요"
    except anthropic.APIStatusError as err:
        reason = f"LLM 서버 오류({err.status_code})"
    except anthropic.APIConnectionError:
        reason = "LLM 서버에 연결하지 못했어요"
    log.warning("%s LLM 실패: %s", purpose, reason)
    return None, reason


def _try_llm(
    text: str, settings: Settings, api_key: str | None
) -> tuple[list[Candidate] | None, str | None]:
    candidates, reason = run_llm(
        settings, lambda client: parse_llm(text, client, settings.llm_model), "회의록", api_key
    )
    if candidates is None:
        return None, f"{reason}. 규칙으로 대신 뽑았어요."
    return candidates, None


def extract_candidates(
    text: str, settings: Settings, use_llm: bool, api_key: str | None = None
) -> ParseResult:
    """use_llm 이면 AI 로 뽑고(api_key: 사람이 넣은 개인 키, 없으면 서버 키), 안 되면 규칙으로
    대신한다.
    """
    check_size(text.encode("utf-8"))
    if use_llm:
        candidates, reason = _try_llm(text, settings, clean_api_key(api_key))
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
