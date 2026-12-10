"""B15 코인 블록 시험: 할 일을 완료한 사람(맡아 하던 사람)에게 우선순위별 3·2·1개, 한 일(이월 사슬
포함)에 한 번만, 걷지 않는다."""

from datetime import date

from src import board, coins, projects, sprints
from src.models import MoveRequest, SprintPlan, TaskDraft
from tests.block.conftest import HEADERS, ids, login
from tests.conftest import TODAY

NORMAL_COINS = 2  # 기본 우선순위(곧 해요)를 완료하면


def create(conn, user, sprint, title="할 일", priority=2):
    return board.create_task(conn, user.id, sprint["id"], TaskDraft(title=title, priority=priority))


def finish(conn, user, task, result="끝"):
    return board.move_task(
        conn, user.id, task["id"], MoveRequest("done", result=result), task["version"]
    )


def test_coins_go_to_the_assignee_by_priority(conn, people, sprint):
    owner, member = people["owner"], people["member"]
    task = create(conn, member, sprint)
    task = board.move_task(conn, member.id, task["id"], MoveRequest("doing"), task["version"])
    assert coins.coins_of(conn, member.id) == 0
    finish(conn, owner, task)  # 담당자가 대신 완료 칸에 넣어도 맡아 하던 사람이 받는다
    assert coins.coins_of(conn, owner.id) == 0
    assert coins.coins_of(conn, member.id) == NORMAL_COINS
    finish(conn, member, create(conn, member, sprint, "급한 일", priority=1))
    finish(conn, member, create(conn, member, sprint, "여유 있는 일", priority=3))
    assert coins.coins_of(conn, member.id) == NORMAL_COINS + 3 + 1


def test_amount_table():
    assert [coins.task_done_amount(priority) for priority in (1, 2, 3)] == [3, 2, 1]


def test_same_task_never_pays_twice(conn, people, sprint):
    member = people["member"]
    task = finish(conn, member, create(conn, member, sprint))
    # 완료 칸 안에서 순서만 바꾸기
    task = board.move_task(
        conn, member.id, task["id"], MoveRequest("done", position=0.5), task["version"]
    )
    # 되돌렸다가 다시 완료하기
    task = board.move_task(conn, member.id, task["id"], MoveRequest("doing"), task["version"])
    task = finish(conn, member, task, "다시 끝")
    # 버렸다가 되살려 다시 완료하기 (버려도 받은 코인은 걷지 않는다)
    task = board.discard_task(conn, member.id, task["id"], None, task["version"])
    assert coins.coins_of(conn, member.id) == NORMAL_COINS
    task = board.restore_task(conn, member.id, task["id"])
    finish(conn, member, task, "또 끝")
    assert coins.coins_of(conn, member.id) == NORMAL_COINS
    other = finish(conn, member, create(conn, member, sprint, "다른 일"))
    assert other["status"] == "done"
    assert coins.coins_of(conn, member.id) == NORMAL_COINS * 2


def test_carried_task_is_the_same_task(conn, people, room, sprint):
    owner, member = people["owner"], people["member"]
    original = create(conn, member, sprint, "넘어갈 일")
    second = sprints.create_sprint(
        conn, owner.id, room["id"], SprintPlan(end_date=date(2026, 12, 26)), TODAY
    )
    carried = board.get_board(conn, member.id, second["id"], TODAY)["columns"]["todo"]["2"][0]
    assert coins.chain_root(conn, carried["id"]) == original["id"]
    finish(conn, member, carried)
    assert coins.coins_of(conn, member.id) == NORMAL_COINS
    # 넘긴 원래 일과 넘어온 일은 같은 일이라, 어느 쪽으로도 다시 주지 않는다
    assert coins.award_task_done(conn, member.id, original["id"], 1) is False
    assert coins.award_task_done(conn, owner.id, carried["id"], 1) is False
    assert coins.coins_of(conn, member.id) == NORMAL_COINS
    assert coins.coins_of(conn, owner.id) == 0


def test_coins_stay_when_room_is_removed(conn, people, room, sprint):
    member = people["member"]
    finish(conn, member, create(conn, member, sprint))
    projects.delete_project(conn, people["owner"].id, room["id"], room["name"])
    assert coins.coins_of(conn, member.id) == NORMAL_COINS
    assert conn.execute("SELECT task_id FROM coin_ledger").fetchone()[0] is None


def test_coin_api_and_topbar(app):
    client = login(app.test_client(), "member")
    assert client.get("/api/me", headers=HEADERS).get_json()["coins"] == 0
    assert client.get("/api/me/coins", headers=HEADERS).get_json() == {"coins": 0}
    created = client.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks",
        json={"title": "코인 받을 일", "priority": 2},
        headers=HEADERS,
    ).get_json()["task"]
    moved = client.post(
        f"/api/tasks/{created['id']}/move",
        json={"to_status": "done", "result": "끝", "version": created["version"], "position": None},
        headers=HEADERS,
    ).get_json()
    assert moved["task"]["status"] == "done"
    assert moved["coins"] == NORMAL_COINS
    assert client.get("/api/me/coins", headers=HEADERS).get_json() == {"coins": NORMAL_COINS}
    page = client.get("/").get_data(as_text=True)
    assert 'id="coin-chip"' in page
    assert '<span class="coin-count" id="coin-count">2</span>' in page


def test_coins_need_login(app):
    client = app.test_client()
    assert client.get("/api/me/coins", headers=HEADERS).status_code == 401
    assert client.get("/shop").status_code == 302
