"""B13 presence 블록 시험: 쓰는 중(메모판 앞 메모·화이트보드 앞 할 일)의 표시·거두기·보드 버전,
그리고 복도에 지금 있는 사람(F25)."""

from datetime import timedelta

import pytest

from src import accounts, board, characters, memos, presence, shop
from src.db import utc_now
from src.errors import PermissionDenied, ValidationError
from src.models import MemoDraft, TaskDraft, UserChanges
from tests.block.conftest import HEADERS, ids, login
from tests.conftest import give_coins, image_bytes

PIN = "1234"


def test_memo_writing_shows_until_closed_or_posted(conn, people, room):
    member = people["member"]
    before = board.board_version(conn, member.id, room["id"])
    presence.set_writing(conn, member.id, room["id"], "memo", True)
    assert presence.writer_spots(conn, room["id"]) == {member.id: "memo"}
    after_start = board.board_version(conn, member.id, room["id"])
    assert after_start > before
    # 쓰는 동안 되풀이해 알려도 모습은 그대로라 보드 버전은 그대로
    presence.set_writing(conn, member.id, room["id"], "memo", True)
    assert board.board_version(conn, member.id, room["id"]) == after_start
    memos.post_memo(conn, member.id, room["id"], MemoDraft(text="다 썼어요", pin=PIN))
    assert presence.writer_spots(conn, room["id"]) == {}
    presence.set_writing(conn, member.id, room["id"], "memo", True)
    presence.set_writing(conn, member.id, room["id"], "memo", False)
    assert presence.writer_spots(conn, room["id"]) == {}


def test_task_writing_shows_at_whiteboard_until_task_posted(conn, people, room, sprint):
    member = people["member"]
    presence.set_writing(conn, member.id, room["id"], "task", True)
    assert presence.writer_spots(conn, room["id"]) == {member.id: "task"}
    board.create_task(conn, member.id, sprint["id"], TaskDraft(title="새 할 일"))
    assert presence.writer_spots(conn, room["id"]) == {}


def test_closing_one_spot_keeps_the_other(conn, people, room, sprint):
    """늦게 닿은 '메모 창 닫힘'이 화이트보드 앞에서 쓰는 모습을 지우지 않는다. 자리를 바꾸면 보드
    버전이 오른다.
    """
    member = people["member"]
    presence.set_writing(conn, member.id, room["id"], "memo", True)
    before = board.board_version(conn, member.id, room["id"])
    presence.set_writing(conn, member.id, room["id"], "task", True)
    assert board.board_version(conn, member.id, room["id"]) > before
    presence.set_writing(conn, member.id, room["id"], "memo", False)
    memos.post_memo(conn, member.id, room["id"], MemoDraft(text="메모", pin=PIN))
    assert presence.writer_spots(conn, room["id"]) == {member.id: "task"}


def test_stale_writing_expires_and_bumps_version(conn, people, room):
    member = people["member"]
    presence.set_writing(conn, member.id, room["id"], "task", True)
    conn.execute("UPDATE writers SET seen_at = '2000-01-01T00:00:00+00:00'")
    assert presence.writer_spots(conn, room["id"]) == {}
    before = board.board_version(conn, member.id, room["id"])
    assert presence.expire_writers(conn, room["id"]) is True
    assert board.board_version(conn, member.id, room["id"]) == before + 1
    assert presence.expire_writers(conn, room["id"]) is False


def test_writing_rules(conn, people, room):
    with pytest.raises(PermissionDenied):
        presence.set_writing(conn, people["outsider"].id, room["id"], "task", True)
    with pytest.raises(ValidationError):
        presence.set_writing(conn, people["member"].id, room["id"], "desk", True)


def test_writing_api_puts_member_at_whiteboard(app):
    project_id = ids(app)["project"]
    member_id = ids(app)["member"]
    member = login(app.test_client(), "member")
    url = f"/api/projects/{project_id}/writing"
    assert (
        member.post(url, headers=HEADERS, json={"spot": "task", "writing": True}).status_code == 200
    )
    owner = login(app.test_client(), "owner")
    people = owner.get(f"/api/projects/{project_id}/board").get_json()["members"]
    writing = {person["id"]: person["writing"] for person in people}
    assert writing[member_id] == "task"
    assert [spot for person_id, spot in writing.items() if person_id != member_id] == [None] * (
        len(writing) - 1
    )
    # 할 일을 붙이면 화이트보드 앞에서 내려온다
    created = member.post(
        f"/api/sprints/{ids(app)['sprint']}/tasks",
        headers=HEADERS,
        json={"title": "붙였어요", "priority": 2},
    )
    assert created.status_code == 201
    people = owner.get(f"/api/projects/{project_id}/board").get_json()["members"]
    assert {person["id"]: person["writing"] for person in people}[member_id] is None
    assert (
        member.post(url, headers=HEADERS, json={"spot": "wall", "writing": True}).status_code == 400
    )
    outsider = login(app.test_client(), "outsider")
    assert (
        outsider.post(url, headers=HEADERS, json={"spot": "task", "writing": True}).status_code
        == 403
    )
    # CSRF 머리말 없음
    assert member.post(url, json={"spot": "task", "writing": True}).status_code == 403


# --- 복도 (F25) ---------------------------------------------------------------------------
def _ids(people_list):
    return [person["id"] for person in people_list]


def test_hall_signal_shows_others_but_not_me(conn, people):
    now = utc_now()
    presence.hall_here(conn, people["member"].id, now)
    presence.hall_here(conn, people["outsider"].id, now + timedelta(seconds=1))
    seen = presence.hall_people(conn, people["member"].id, now + timedelta(seconds=2))
    assert _ids(seen) == [people["outsider"].id]
    assert seen[0]["name"] == "바깥" and seen[0]["character"]["kind"] == "preset"
    # 들어온 순서 (되풀이해 알려도 들어온 때는 그대로)
    presence.hall_here(conn, people["member"].id, now + timedelta(seconds=3))
    order = presence.hall_people(conn, people["owner"].id, now + timedelta(seconds=4))
    assert _ids(order) == [people["member"].id, people["outsider"].id]
    assert order[0]["since"] == now.isoformat(timespec="seconds")


def test_hall_people_expire_after_15_seconds(conn, people):
    now = utc_now()
    presence.hall_here(conn, people["member"].id, now)
    viewer = people["owner"].id
    assert _ids(presence.hall_people(conn, viewer, now + timedelta(seconds=14))) == [
        people["member"].id
    ]
    assert presence.hall_people(conn, viewer, now + timedelta(seconds=16)) == []
    # 다음 신호 때 오래된 줄은 지워지고, 돌아오면 새로 들어온 사람이 된다
    presence.hall_here(conn, viewer, now + timedelta(seconds=20))
    assert conn.execute("SELECT COUNT(*) FROM hall_presence").fetchone()[0] == 1
    presence.hall_here(conn, people["member"].id, now + timedelta(seconds=21))
    back = presence.hall_people(conn, viewer, now + timedelta(seconds=22))
    assert back[0]["since"] == (now + timedelta(seconds=21)).isoformat(timespec="seconds")


def test_hall_leave_removes_at_once(conn, people):
    now = utc_now()
    presence.hall_here(conn, people["member"].id, now)
    presence.hall_leave(conn, people["member"].id)
    assert presence.hall_people(conn, people["owner"].id, now) == []
    presence.hall_leave(conn, people["member"].id)  # 없는데 또 나가도 괜찮다


def test_inactive_users_are_not_in_hall(conn, people):
    now = utc_now()
    presence.hall_here(conn, people["outsider"].id, now)
    accounts.admin_update_user(
        conn, people["admin"].id, people["outsider"].id, UserChanges(is_active=False)
    )
    assert presence.hall_people(conn, people["member"].id, now) == []


def test_photo_face_only_for_roommates_and_admin(conn, people, room):
    now = utc_now()
    characters.save_upload(conn, people["member"].id, image_bytes())
    presence.hall_here(conn, people["member"].id, now)

    def face(viewer):
        return presence.hall_people(conn, people[viewer].id, now)[0]["character"]

    assert face("owner")["photo_url"].startswith(f"/avatars/{people['member'].id}.png?v=")
    assert face("admin")["has_photo"] is True and "photo_url" in face("admin")
    stranger = face("outsider")
    assert "photo_url" not in stranger and stranger["has_photo"] is False
    assert stranger["look"]["base"]  # 그려진 모습은 보인다


def test_hall_api_login_csrf_and_leave(app):
    assert app.test_client().post("/api/hall/here", headers=HEADERS, json={}).status_code == 401
    member = login(app.test_client(), "member")
    owner = login(app.test_client(), "owner")
    assert member.post("/api/hall/here", json={}).status_code == 403  # CSRF 머리말 없음
    first = member.post("/api/hall/here", headers=HEADERS, json={})
    assert first.status_code == 200 and first.get_json() == {"people": []}
    seen = owner.post("/api/hall/here", headers=HEADERS, json={}).get_json()["people"]
    assert [person["id"] for person in seen] == [ids(app)["member"]]
    assert set(seen[0]) == {"id", "name", "character", "since", "browsing", "pets"}
    assert member.post("/api/hall/leave", headers=HEADERS, json={}).status_code == 200
    assert owner.post("/api/hall/here", headers=HEADERS, json={}).get_json()["people"] == []
    assert member.post("/api/hall/leave", json={}).status_code == 403


def test_shop_and_hall_people_are_apart_and_browsing_is_shared(app):
    member = login(app.test_client(), "member")
    owner = login(app.test_client(), "owner")
    shop_here = {"place": "shop", "browsing": True}
    assert member.post("/api/hall/here", headers=HEADERS, json=shop_here).status_code == 200
    in_hall = owner.post("/api/hall/here", headers=HEADERS, json={}).get_json()["people"]
    assert in_hall == []  # 매점에 있는 사람은 복도에 그리지 않는다
    in_shop = owner.post("/api/hall/here", headers=HEADERS, json={"place": "shop"}).get_json()
    assert [(person["id"], person["browsing"]) for person in in_shop["people"]] == [
        (ids(app)["member"], True)
    ]
    wrong = member.post("/api/hall/here", headers=HEADERS, json={"place": "roof"})
    assert wrong.status_code == 400


def test_moving_to_the_shop_walks_in_anew_with_my_pets(conn, people):
    now = utc_now()
    give_coins(conn, people["member"].id, 100)
    shop.buy(conn, people["member"].id, shop.Order("cat", "black"), now.date(), now)
    presence.hall_here(conn, people["member"].id, now)
    later = now + timedelta(seconds=5)
    presence.hall_here(conn, people["member"].id, later, presence.Here("shop", browsing=False))
    seen = presence.hall_people(conn, people["owner"].id, later, presence.PLACE_SHOP)
    assert seen[0]["since"] == later.isoformat(timespec="seconds")  # 장소가 바뀌면 새로 들어온다
    assert seen[0]["pets"] == [{"item_id": "cat", "variant": "black"}]
    assert presence.hall_people(conn, people["owner"].id, later) == []
    with pytest.raises(ValidationError):
        presence.hall_here(conn, people["member"].id, later, presence.Here("roof"))
