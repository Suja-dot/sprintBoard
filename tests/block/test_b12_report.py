"""B12 report 블록 시험: 두 스프린트 비교, 이월·버린 일 처리, 권한."""

from datetime import date

import pytest

from src import board, characters, projects, report, sprints
from src.errors import PermissionDenied
from src.models import MoveRequest, SprintPlan, TaskDraft
from tests.conftest import TODAY, add_member, image_bytes, make_user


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
    members = built["members"]["items"]
    assert {member["name"] for member in members} == {"참여", "담당"}
    assert all(set(member) == {"id", "name", "character"} for member in members)  # 얼굴만 (F48)
    assert built["sprint"]["in_progress"] is True
    assert built["grade"] == report.grade_of(stats["percent"]["now"], 4)


def test_past_sprint_report_excludes_carried_originals(conn, people, two_sprints):
    """설계 B12: 넘긴 원래 일은 목록·완료율에서 빼고(보드 진행률과 같은 기준), 넘긴 수로만 센다."""
    first, _ = two_sprints
    built = report.build_report(conn, people["member"].id, first["id"], TODAY)
    assert built["previous"] is None
    stats = {row["key"]: row for row in built["stats"]}
    assert (stats["done"]["now"], stats["unfinished"]["now"], stats["percent"]["now"]) == (
        1,
        1,
        100,
    )
    assert built["unfinished"]["items"] == []
    assert built["carried_count"] == 1
    assert [task["title"] for task in built["done_tasks"]] == ["로그인 기능 추가"]
    board_view = board.get_board(conn, people["member"].id, first["id"], TODAY)
    assert board_view["progress"]["percent"] == stats["percent"]["now"]


def test_same_name_members_are_counted_separately(conn, people, room, sprint):
    twin = make_user(conn, "member2", "참여")
    add_member(conn, people["owner"].id, room["id"], twin.id)
    finish(conn, people["member"], add(conn, people["member"], sprint["id"], "일 하나"))
    built = report.build_report(conn, people["member"].id, sprint["id"], TODAY)
    same_name = [m["id"] for m in built["members"]["items"] if m["name"] == "참여"]
    assert same_name == [people["member"].id, twin.id]  # 완료한 사람부터, id 로 따로


def test_long_text_is_shortened_for_one_page(conn, people, sprint):
    task = board.create_task(conn, people["member"].id, sprint["id"], TaskDraft(title="가" * 90))
    finish(conn, people["member"], task, "나" * 300)
    item = report.build_report(conn, people["member"].id, sprint["id"], TODAY)["done_tasks"][0]
    assert len(item["title"]) == report.REPORT_TITLE_CHARS
    assert len(item["result"]) == report.REPORT_RESULT_CHARS
    assert item["result"].endswith(report.ELLIPSIS)


def test_outsider_cannot_build_report(conn, people, sprint):
    with pytest.raises(PermissionDenied):
        report.build_report(conn, people["outsider"].id, sprint["id"], TODAY)


def test_report_faces_hide_photo_of_someone_who_left(conn, people, room, sprint):
    """F48: 얼굴 사진은 복도·쪽지와 같이 같은 교실 사람·관리자만 (떠난 완료자는 그린 모습만)."""
    leaver = make_user(conn, "leaver", "떠난이")
    add_member(conn, people["owner"].id, room["id"], leaver.id)
    finish(conn, leaver, add(conn, leaver, sprint["id"], "남긴 일"))
    characters.save_upload(conn, leaver.id, image_bytes())
    projects.remove_member(conn, people["owner"].id, room["id"], leaver.id)
    built = report.build_report(conn, people["member"].id, sprint["id"], TODAY)
    face = next(m["character"] for m in built["members"]["items"] if m["id"] == leaver.id)
    assert face["has_photo"] is False and "photo_url" not in face
