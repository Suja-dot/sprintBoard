"""B5 sprints: 스프린트 만들기(시작일 규칙)·종료일 수정·D-day·이월 호출."""

import sqlite3
from collections.abc import Callable
from datetime import date, timedelta

from src.db import transaction, utc_now_iso
from src.errors import NotFound, PermissionDenied, ValidationError
from src.models import SprintPlan
from src.projects import bump_version, require_owner


def _to_sprint(row: sqlite3.Row) -> dict:
    sprint = dict(row)
    sprint["start_date"] = date.fromisoformat(sprint["start_date"])
    sprint["end_date"] = date.fromisoformat(sprint["end_date"])
    return sprint


def get_sprint(conn: sqlite3.Connection, sprint_id: int) -> dict:
    row = conn.execute("SELECT * FROM sprints WHERE id = ?", (sprint_id,)).fetchone()
    if row is None:
        raise NotFound("스프린트를 찾을 수 없어요.")
    return _to_sprint(row)


def list_sprints(conn: sqlite3.Connection, project_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM sprints WHERE project_id = ? ORDER BY number", (project_id,)
    ).fetchall()
    return [_to_sprint(row) for row in rows]


def current_sprint(conn: sqlite3.Connection, project_id: int) -> dict | None:
    row = conn.execute(
        "SELECT * FROM sprints WHERE project_id = ? ORDER BY number DESC LIMIT 1", (project_id,)
    ).fetchone()
    return _to_sprint(row) if row else None


# 오늘 날짜. 앱이 설정의 시간대로 바꿔 끼운다(create_app → set_clock). 시험은 원하는 날로 바꾼다
_clock: Callable[[], date] = date.today


def set_clock(clock: Callable[[], date]) -> None:
    global _clock  # noqa: PLW0603 - 앱 하나에 '오늘'은 하나
    _clock = clock


def today() -> date:
    return _clock()


def is_past(sprint: dict, today: date) -> bool:
    """지난 스프린트인지는 오늘 날짜로 정한다: 종료일이 오늘보다 앞이면 지났다."""
    return sprint["end_date"] < today


def is_last(sprint: dict, sprints: list[dict]) -> bool:
    return bool(sprints) and sprints[-1]["id"] == sprint["id"]


def is_editable(sprint: dict, sprints: list[dict], today: date) -> bool:
    """보드를 바꿀 수 있는 스프린트: 오늘 기준으로 아직 끝나지 않았거나(다음 스프린트를 미리 만들어
    둬도),
    마지막 스프린트(종료일이 지나도 다음 스프린트를 만들 때까지는 계속 쓴다). 그 밖의 지난
    스프린트는 기록으로 남긴다."""
    if not sprints:
        return False
    return is_last(sprint, sprints) or not is_past(sprint, today)


def dday_label(end_date: date, today: date) -> str:
    days = (end_date - today).days
    if days > 0:
        return f"D-{days}"
    if days == 0:
        return "D-DAY"
    return f"D+{-days}"


def next_start_date(previous: dict | None, requested: date | None) -> date:
    if previous is None:
        if requested is None:
            raise ValidationError("첫 스프린트는 시작일을 정해 주세요.")
        return requested
    start = previous["end_date"] + timedelta(days=1)
    if requested is not None and requested != start:
        raise ValidationError(f"시작일은 이전 스프린트 종료일 다음날({start})로 정해져요.")
    return start


def check_range(start: date, end: date) -> None:
    if end < start:
        raise ValidationError("종료일은 시작일과 같거나 뒤여야 해요.")


def create_sprint(
    conn: sqlite3.Connection, actor_id: int, project_id: int, plan: SprintPlan, today: date
) -> dict:
    """today 는 이미 지난 날짜로 끝나는 스프린트를 막는 데 쓴다."""
    require_owner(conn, actor_id, project_id)
    if plan.end_date < today:
        raise ValidationError("종료일은 오늘이거나 그 뒤여야 해요.")
    with transaction(conn):
        previous = current_sprint(conn, project_id)
        start = next_start_date(previous, plan.start_date)
        check_range(start, plan.end_date)
        number = previous["number"] + 1 if previous else 1
        cursor = conn.execute(
            "INSERT INTO sprints (project_id, number, start_date, end_date, created_by,"
            " created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                project_id,
                number,
                start.isoformat(),
                plan.end_date.isoformat(),
                actor_id,
                utc_now_iso(),
            ),
        )
        if previous and plan.carry_over:
            # board 가 sprints 를 쓰므로 여기서 늦게 불러 순환 import 를 피한다.
            from src.board import carry_over

            carry_over(conn, actor_id, previous["id"], cursor.lastrowid)
        bump_version(conn, project_id)
    return get_sprint(conn, cursor.lastrowid)


def update_end_date(
    conn: sqlite3.Connection, actor_id: int, sprint_id: int, end_date: date
) -> dict:
    sprint = get_sprint(conn, sprint_id)
    require_owner(conn, actor_id, sprint["project_id"])
    # 다음 스프린트는 이 스프린트 종료일 다음날 시작하므로, 날짜는 마지막 스프린트만 바꾼다
    if not is_last(sprint, list_sprints(conn, sprint["project_id"])):
        raise PermissionDenied("다음 스프린트가 있는 스프린트의 날짜는 바꿀 수 없어요.")
    check_range(sprint["start_date"], end_date)
    with transaction(conn):
        conn.execute(
            "UPDATE sprints SET end_date = ? WHERE id = ?", (end_date.isoformat(), sprint_id)
        )
        bump_version(conn, sprint["project_id"])
    return get_sprint(conn, sprint_id)


def sprint_json(sprint: dict, sprints: list[dict], today: date) -> dict:
    return {
        "id": sprint["id"],
        "number": sprint["number"],
        "start_date": sprint["start_date"].isoformat(),
        "end_date": sprint["end_date"].isoformat(),
        "dday": dday_label(sprint["end_date"], today),
        "past": is_past(sprint, today),
        "editable": is_editable(sprint, sprints, today),
        # 종료일은 마지막 스프린트만 바꾼다 (update_end_date 와 같은 규칙, 9차 F98)
        "end_editable": is_last(sprint, sprints),
    }
