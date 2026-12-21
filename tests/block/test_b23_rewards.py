"""B23 rewards 블록 시험: 출석 코인과 끝난 스프린트 성적 코인 (9차 F93·F94).

coins·board·sprints·report 는 실제로 쓰고 임시 DB 만 바꾼다.
"""

from datetime import date, datetime, timezone

import pytest

from src import board, coins, projects, rewards, sprints
from src.config import Settings
from src.models import MoveRequest, SprintPlan, TaskDraft
from tests.block.conftest import HEADERS, login
from tests.conftest import add_member

START = date(2027, 1, 1)
END = date(2027, 1, 10)
AFTER = date(2027, 1, 11)
NOW = datetime(2027, 1, 11, 1, tzinfo=timezone.utc)
SEASON_DAYS = 10  # 01-01 ~ 01-10
A_PLUS = 14  # 1주 10 × 10일 ÷ 7 = 14.3 → 14 (9차 고침 4, 기간 비례)


@pytest.fixture
def season(conn, people, room) -> dict:
    """2027-01-01 ~ 01-10 스프린트 (REWARD_FROM 뒤에 끝남)."""
    plan = SprintPlan(end_date=END, start_date=START)
    return sprints.create_sprint(conn, people["owner"].id, room["id"], plan, START)


def done_task(conn, user, sprint, title="할 일"):
    task = board.create_task(conn, user.id, sprint["id"], TaskDraft(title=title, priority=3))
    return board.move_task(
        conn, user.id, task["id"], MoveRequest("done", result="끝"), task["version"]
    )


def todo_task(conn, user, sprint, title="남은 일"):
    return board.create_task(conn, user.id, sprint["id"], TaskDraft(title=title, priority=3))


def grade_rows(conn, user_id):
    return conn.execute(
        "SELECT amount, ref FROM coin_ledger WHERE user_id = ? AND reason = 'sprint_grade'",
        (user_id,),
    ).fetchall()


def created_at(conn, sprint) -> str:
    row = conn.execute("SELECT created_at FROM sprints WHERE id = ?", (sprint["id"],)).fetchone()
    return row["created_at"]


def test_reused_sprint_id_after_room_deleted_still_pays(conn, people, room, season):
    """가장 최근 스프린트를 가진 교실을 없애면 다음 스프린트가 같은 id 를 받는다 (리뷰 9차)."""
    admin, owner, member = people["admin"], people["owner"], people["member"]
    # 시험은 한 초 안에 다시 만들어 시각이 같아지므로 옛 스프린트를 앞서 만든 것으로 둔다
    conn.execute(
        "UPDATE sprints SET created_at = ? WHERE id = ?",
        ("2026-12-31T00:00:00+00:00", season["id"]),
    )
    done_task(conn, member, season)
    assert [gain["kind"] for gain in rewards.check_in(conn, member.id, AFTER, NOW)] == [
        "attendance",
        "sprint_grade",
    ]
    projects.delete_project(conn, admin.id, room["id"], room["name"])
    again = projects.create_project(conn, admin.id, "새방", (owner.id,))
    add_member(conn, owner.id, again["id"], member.id)
    plan = SprintPlan(end_date=END, start_date=START)
    reused = sprints.create_sprint(conn, owner.id, again["id"], plan, START)
    assert reused["id"] == season["id"]
    done_task(conn, member, reused)
    todo_task(conn, owner, reused)  # 옛 스프린트(A+)와 성적이 달라야 새로 매긴 것을 가려낸다
    gains = rewards.check_in(conn, member.id, date(2027, 1, 12), NOW)
    assert [(gain["kind"], gain.get("room")) for gain in gains] == [
        ("attendance", None),
        ("sprint_grade", "새방"),
    ]
    grade = gains[1]["grade"]
    assert grade != "A+"
    assert gains[1]["amount"] == rewards.grade_coins(grade, SEASON_DAYS)
    assert len(grade_rows(conn, member.id)) == 2


def test_attendance_once_a_day(conn, people):
    member = people["member"]
    first = rewards.check_in(conn, member.id, AFTER, NOW)
    assert first == [{"kind": "attendance", "amount": rewards.ATTENDANCE_COINS}]
    assert rewards.check_in(conn, member.id, AFTER, NOW) == []
    assert coins.coins_of(conn, member.id) == rewards.ATTENDANCE_COINS
    rewards.check_in(conn, member.id, date(2027, 1, 12), NOW)
    assert coins.coins_of(conn, member.id) == rewards.ATTENDANCE_COINS * 2


def test_grade_coins_only_for_finishers_once(conn, people, room, season):
    owner, member = people["owner"], people["member"]
    done_task(conn, member, season)
    done_task(conn, member, season, "둘째")
    # 종료일 당일에는 아직 안 줌
    assert [gain["kind"] for gain in rewards.check_in(conn, member.id, END, NOW)] == ["attendance"]
    gains = rewards.check_in(conn, member.id, AFTER, NOW)
    assert {
        "kind": "sprint_grade",
        "amount": A_PLUS,
        "grade": "A+",
        "room": room["name"],
        "sprint_number": season["number"],
        "days": SEASON_DAYS,
    } in gains
    assert rewards.check_in(conn, member.id, AFTER, NOW) == []
    assert [tuple(row) for row in grade_rows(conn, member.id)] == [
        (A_PLUS, f"sprint:{season['id']}:{created_at(conn, season)}")
    ]
    # 담당자는 완료한 일이 없어 성적 코인이 없다
    owner_gains = rewards.check_in(conn, owner.id, AFTER, NOW)
    assert [gain["kind"] for gain in owner_gains] == ["attendance"]


def test_grade_is_frozen_at_first_settle(conn, people, season):
    owner, member = people["owner"], people["member"]
    done_task(conn, member, season)
    left = todo_task(conn, owner, season)
    rewards.check_in(conn, member.id, AFTER, NOW)  # 1/2 = 50% → D
    assert rewards.settle(conn, season["id"], NOW)["grade"] == "D"
    # 마지막 스프린트라 지나서도 완료할 수 있지만 굳힌 성적은 그대로
    board.move_task(conn, owner.id, left["id"], MoveRequest("done", result="늦게"), left["version"])
    gains = rewards.check_in(conn, owner.id, AFTER, NOW)
    grade_gain = next(gain for gain in gains if gain["kind"] == "sprint_grade")
    assert grade_gain["grade"] == "D"
    assert grade_gain["amount"] == rewards.grade_coins("D", SEASON_DAYS) == 3
    count = conn.execute("SELECT COUNT(*) FROM sprint_results").fetchone()[0]
    assert count == 1


def test_failing_grade_writes_no_ledger_row(conn, people, season):
    owner, member = people["owner"], people["member"]
    done_task(conn, member, season)
    for index in range(3):
        todo_task(conn, owner, season, f"남은 일 {index}")
    gains = rewards.check_in(conn, member.id, AFTER, NOW)  # 1/4 = 25% → F
    assert [gain["kind"] for gain in gains] == ["attendance"]
    assert grade_rows(conn, member.id) == []
    assert rewards.settle(conn, season["id"], NOW)["grade"] == "F"


def test_empty_sprint_has_no_grade(conn, season):
    assert rewards.settle(conn, season["id"], NOW)["grade"] is None


def test_sprint_ended_before_reward_from_pays_nothing(conn, people, room):
    member = people["member"]
    start = date(2026, 12, 10)
    plan = SprintPlan(end_date=date(2026, 12, 20), start_date=start)
    old = sprints.create_sprint(conn, people["owner"].id, room["id"], plan, start)
    done_task(conn, member, old)
    gains = rewards.check_in(conn, member.id, date(2026, 12, 22), NOW)
    assert [gain["kind"] for gain in gains] == ["attendance"]


def test_removed_finisher_still_gets_paid(conn, people, room, season):
    owner, member = people["owner"], people["member"]
    done_task(conn, member, season)
    projects.remove_member(conn, owner.id, room["id"], member.id)
    gains = rewards.check_in(conn, member.id, AFTER, NOW)
    assert any(gain["kind"] == "sprint_grade" for gain in gains)


def test_check_in_api(app, monkeypatch):
    monkeypatch.setattr(Settings, "today", lambda self: AFTER)
    client = login(app.test_client(), "member")
    response = client.post("/api/me/check-in", json={}, headers=HEADERS)
    assert response.status_code == 200
    body = response.get_json()
    assert body["gains"] == [{"kind": "attendance", "amount": rewards.ATTENDANCE_COINS}]
    assert body["coins"] == rewards.ATTENDANCE_COINS
    again = client.post("/api/me/check-in", json={}, headers=HEADERS).get_json()
    assert again == {"coins": rewards.ATTENDANCE_COINS, "gains": []}


def test_check_in_needs_login_and_csrf_header(app):
    client = app.test_client()
    assert client.post("/api/me/check-in", json={}, headers=HEADERS).status_code == 401
    login(client, "member")
    assert client.post("/api/me/check-in", json={}).status_code == 403


def test_amount_follows_frozen_sprint_length(conn, people, room, season):
    """기간은 처음 굳힐 때 정해져, 그 뒤 종료일을 늦춰도 나중에 받는 사람의 코인이 같다."""
    owner, member = people["owner"], people["member"]
    done_task(conn, member, season)
    done_task(conn, owner, season, "담당자 일")
    gains = rewards.check_in(conn, member.id, AFTER, NOW)
    grade_gain = next(gain for gain in gains if gain["kind"] == "sprint_grade")
    assert (grade_gain["amount"], grade_gain["days"]) == (A_PLUS, SEASON_DAYS)
    sprints.update_end_date(conn, owner.id, season["id"], date(2027, 1, 28))
    later = rewards.check_in(conn, owner.id, date(2027, 1, 29), NOW)
    owner_gain = next(gain for gain in later if gain["kind"] == "sprint_grade")
    assert (owner_gain["amount"], owner_gain["days"]) == (A_PLUS, SEASON_DAYS)


def test_two_week_sprint_pays_double(conn, people, room):
    """F93 완료 조건: 2주(14일) 스프린트 A+ 는 1주 표 값의 두 배인 20."""
    owner = people["owner"]
    plan = SprintPlan(end_date=date(2027, 1, 14), start_date=START)
    two_weeks = sprints.create_sprint(conn, owner.id, room["id"], plan, START)
    done_task(conn, owner, two_weeks)
    gains = rewards.check_in(conn, owner.id, date(2027, 1, 15), NOW)
    grade_gain = next(gain for gain in gains if gain["kind"] == "sprint_grade")
    assert (grade_gain["amount"], grade_gain["days"]) == (20, 14)
