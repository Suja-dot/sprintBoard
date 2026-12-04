"""B7 minutes 블록 시험: 파싱 → 등록, requester ALL, 원문 저장."""

import httpx2
import pytest

from src import board
from src.errors import PermissionDenied, ValidationError
from src.minutes import service
from src.models import Candidate, MinutesUpload
from tests.conftest import TODAY, make_settings

TEXT = "## 액션 아이템\n- 배포 준비 [높음]\n- 문서 정리\n"


def test_parse_then_commit_sets_requester_all(conn, people, sprint, tmp_path):
    parsed = service.extract_candidates(TEXT, make_settings(tmp_path), use_llm=False)
    upload = MinutesUpload(filename="1204.md", text=TEXT, candidates=tuple(parsed.candidates))
    tasks = service.commit_minutes(conn, people["member"].id, sprint["id"], upload)
    assert [task["title"] for task in tasks] == ["배포 준비", "문서 정리"]
    assert all(task["requester"] == {"kind": "all", "name": "ALL"} for task in tasks)
    assert all(task["from_minutes"] for task in tasks)
    assert tasks[0]["priority"] == 1
    row = conn.execute("SELECT filename, content, uploaded_by, parser FROM minutes").fetchone()
    assert (row["filename"], row["content"], row["uploaded_by"], row["parser"]) == (
        "1204.md",
        TEXT,
        people["member"].id,
        "rule",
    )
    view = board.get_board(conn, people["member"].id, sprint["id"], TODAY)
    assert len(view["columns"]["todo"]["1"]) == 1


def test_commit_requires_items(conn, people, sprint):
    with pytest.raises(ValidationError, match="하나 이상"):
        service.commit_minutes(
            conn,
            people["member"].id,
            sprint["id"],
            MinutesUpload(filename="a", text="x", candidates=()),
        )


def test_outsider_commit_rolls_back_minutes(conn, people, sprint):
    upload = MinutesUpload(filename="a", text=TEXT, candidates=(Candidate("몰래"),))
    with pytest.raises(PermissionDenied):
        service.commit_minutes(conn, people["outsider"].id, sprint["id"], upload)
    assert conn.execute("SELECT COUNT(*) FROM minutes").fetchone()[0] == 0


def test_bad_candidate_rolls_back_everything(conn, people, sprint):
    upload = MinutesUpload(
        filename="a", text=TEXT, candidates=(Candidate("좋은 일"), Candidate("   "))
    )
    with pytest.raises(ValidationError):
        service.commit_minutes(conn, people["member"].id, sprint["id"], upload)
    assert conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM minutes").fetchone()[0] == 0


class _OfflineClient:
    """연결이 끊긴 것처럼 실제 SDK 예외를 내는 가짜 client."""

    class _Messages:
        @staticmethod
        def create(**_kwargs):
            request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
            raise service.anthropic.APIConnectionError(request=request)

    messages = _Messages()


def test_llm_connection_failure_falls_back_to_rules(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "make_client", lambda _key: _OfflineClient())
    result = service.extract_candidates(TEXT, make_settings(tmp_path, "key"), use_llm=True)
    assert result.parser_used == "rule"
    assert "연결" in result.fallback_reason
    assert [c.title for c in result.candidates] == ["배포 준비", "문서 정리"]
