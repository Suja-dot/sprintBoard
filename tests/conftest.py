"""공용 시험 준비물. 실제 환경변수 파일 대신 임시 DB 와 직접 만든 Settings 를 쓴다."""

import io
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from PIL import Image

from src import sprints as sprints_module
from src.accounts import User, create_admin, signup
from src.config import Settings
from src.db import connect, init_schema, utc_now
from src.models import SprintPlan
from src.projects import clear_invite, create_project, join_by_code, make_invite
from src.sprints import create_sprint

TODAY = date(2026, 12, 4)
PASSWORD = "password123"  # noqa: S105 - 시험용 임시 DB 에만 쓰는 값


@pytest.fixture(autouse=True)
def fixed_sprint_clock(monkeypatch):
    """지난 스프린트 판단의 '오늘'을 시험마다 TODAY 로 고정하고,
    앱이 바꿔도 시험이 끝나면 되돌린다."""
    monkeypatch.setattr(sprints_module, "_clock", lambda: TODAY)


@pytest.fixture
def conn(tmp_path: Path):
    connection = connect(tmp_path / "test.db")
    init_schema(connection)
    yield connection
    connection.close()


def make_settings(tmp_path: Path, api_key: str | None = None) -> Settings:
    return Settings(
        secret_key="test-secret",  # noqa: S106 - 시험용 값
        db_path=tmp_path / "web.db",
        tz=ZoneInfo("Asia/Seoul"),
        cookie_secure=False,
        anthropic_api_key=api_key,
        llm_model="test-model",
        port=5006,
    )


def add_member(conn, owner_id: int, project_id: int, user_id: int) -> None:
    """담당자가 초대 코드를 만들어 건네고 그 사람이 코드로 참여한 뒤, 코드는 끈다(시험마다 코드가
    없는 상태에서 시작)."""
    code = make_invite(conn, owner_id, project_id)
    join_by_code(conn, user_id, code, utc_now())
    clear_invite(conn, owner_id, project_id)


def give_coins(conn, user_id: int, amount: int) -> None:
    """할 일 완료로 받은 것처럼 코인을 넣는다 (매점 시험용, 2단계)."""
    conn.execute(
        "INSERT INTO coin_ledger (user_id, amount, reason, created_at)"
        " VALUES (?, ?, 'task_done', '2026-06-01T00:00:00+00:00')",
        (user_id, amount),
    )


def make_user(conn, login_id: str, name: str, *, admin: bool = False) -> User:
    if admin:
        return create_admin(conn, login_id, PASSWORD, name)
    return signup(conn, login_id, PASSWORD, name, f"{login_id}@example.com")


@pytest.fixture
def people(conn) -> dict[str, User]:
    return {
        "admin": make_user(conn, "admin", "관리자", admin=True),
        "owner": make_user(conn, "owner", "담당"),
        "member": make_user(conn, "member", "참여"),
        "outsider": make_user(conn, "outsider", "바깥"),
    }


@pytest.fixture
def room(conn, people) -> dict:
    """담당자 owner, 승인된 참여자 member 가 있는 방."""
    project = create_project(conn, people["admin"].id, "우리방", (people["owner"].id,))
    add_member(conn, people["owner"].id, project["id"], people["member"].id)
    return project


@pytest.fixture
def sprint(conn, people, room) -> dict:
    plan = SprintPlan(end_date=date(2026, 12, 12), start_date=date(2026, 12, 1))
    return create_sprint(conn, people["owner"].id, room["id"], plan, TODAY)


def image_bytes(fmt: str = "PNG", size: tuple[int, int] = (40, 30)) -> bytes:
    output = io.BytesIO()
    Image.new("RGB", size, (255, 200, 150)).save(output, format=fmt)
    return output.getvalue()
