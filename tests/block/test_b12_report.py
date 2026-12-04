"""B12 report 블록 시험: 두 스프린트 비교, 이월·버린 일 처리, 권한."""

from datetime import date

import pytest

from src import board, report, sprints
from src.errors import PermissionDenied
from src.models import MoveRequest, SprintPlan, TaskDraft
from tests.conftest import TODAY


def add(conn, user, sprint_id, title):
    return board.create_task(conn, user.id, sprint_id, TaskDraft(title=title))


def finish(conn, user, task, result="끝"):
    return board.move_task(
        conn, user.id, task["id"], MoveRequest("done", result=result), task["version"]
    )


@pytest.fixture
def two_sprints(conn, people, room, sprint):
    member = people["member"]
    finish(conn, member, add(conn, member, sprint["id"], "로그인 기능 추가"))
    add(conn, member, sprint["id"], "남은 일 넘기기")
    trashed = add(conn, member, sprint["id"], "버릴 일")
    board.discard_task(conn, member.id, trashed["id"], None, trashed["version"])
    second = sprints.create_sprint(
        conn, people["owner"].id, room["id"], SprintPlan(end_date=date(2026, 12, 26)), TODAY
    )
    finish(conn, member, add(conn, member, second["id"], "결제 버그 수정"), "원인 찾음")
    finish(conn, people["owner"], add(conn, people["owner"], second["id"], "검색 성능 개선"))
    add(conn, member, second["id"], "새 화면 만들기")
    return sprint, second


def test_report_compares_with_previous_sprint(conn, people, two_sprints):
    first, second = two_sprints
    built = report.build_report(conn, people["member"].id, second["id"], TODAY)
    assert built["previous"]["number"] == 1
    stats = {row["key"]: row for row in built["stats"]}
    assert (stats["done"]["now"], stats["done"]["before"], stats["done"]["delta"]) == (2, 1, 1)
    # 두 번째 스프린트: 새로 붙인 3개 + 넘어온 1개, 첫 스프린트: 새로 붙인 3개(버린 것 포함)
    assert (stats["new"]["now"], stats["new"]["before"]) == (3, 3)
    assert (stats["discarded"]["now"], stats["discarded"]["before"]) == (0, 1)
    groups = {group["key"]: [task["title"] for task in group["items"]] for group in built["groups"]}
    assert groups == {"fix": ["결제 버그 수정"], "improve": ["검색 성능 개선"]}
    unfinished = [task["title"] for task in built["unfinished"]["items"]]
    assert sorted(unfinished) == ["남은 일 넘기기", "새 화면 만들기"]
    members = {member["name"]: member["done_count"] for member in built["members"]}
    assert members == {"참여": 1, "담당": 1}
    assert built["sprint"]["in_progress"] is True


def test_past_sprint_report_counts_carried_as_unfinished(conn, people, two_sprints):
    first, _ = two_sprints
    built = report.build_report(conn, people["member"].id, first["id"], TODAY)
    assert built["previous"] is None
    stats = {row["key"]: row for row in built["stats"]}
    assert (stats["done"]["now"], stats["unfinished"]["now"], stats["percent"]["now"]) == (1, 1, 50)
    assert [task["title"] for task in built["done_tasks"]] == ["로그인 기능 추가"]


def test_outsider_cannot_build_report(conn, people, sprint):
    with pytest.raises(PermissionDenied):
        report.build_report(conn, people["outsider"].id, sprint["id"], TODAY)
