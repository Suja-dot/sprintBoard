"""B22 ideas 블록 시험: 아이디어판 쓰기·옮기기·고치기·지우기·모두 지우기와 권한 (9차 F99).

projects 권한은 실제로 쓰고 임시 DB 만 바꾼다.
"""

import pytest

from src import ideas
from src.errors import NotFound, PermissionDenied, ValidationError
from src.projects import create_project
from tests.block.conftest import HEADERS, ids, login

LINE = {"kind": "stroke", "points": [[10, 10], [200, 120]], "color": "red", "size": 4}
NOTE = {"kind": "text", "text": "  점심 메뉴 투표  ", "x": 300, "y": 400, "color": "blue"}


def version(conn, project_id):
    return conn.execute(
        "SELECT board_version FROM projects WHERE id = ?", (project_id,)
    ).fetchone()[0]


def stroke(conn, user, room):
    draft = ideas.StrokeDraft(LINE["points"], LINE["color"], LINE["size"])
    return ideas.add_stroke(conn, user.id, room["id"], draft)


def note(conn, user, room, text="메모"):
    return ideas.add_text(conn, user.id, room["id"], ideas.TextDraft(text, 10, 20, "ink"))


def test_members_write_and_everyone_sees(conn, people, room):
    owner, member = people["owner"], people["member"]
    before = version(conn, room["id"])
    line = stroke(conn, member, room)
    text = note(conn, owner, room, "  안녕  ")
    assert version(conn, room["id"]) == before + 2
    assert line["points"] == LINE["points"] and line["mine"] is True
    assert text["text"] == "안녕" and (text["x"], text["y"]) == (10, 20)
    seen = ideas.list_items(conn, member.id, room["id"])
    assert [item["id"] for item in seen] == [line["id"], text["id"]]
    assert [item["mine"] for item in seen] == [True, False]
    assert all("author" not in item for item in seen)


def test_edit_and_move_text_but_not_strokes(conn, people, room):
    owner, member = people["owner"], people["member"]
    text = note(conn, owner, room)
    edited = ideas.edit_text(conn, member.id, text["id"], "고친 글", (40, 50))
    assert (edited["text"], edited["x"], edited["y"]) == ("고친 글", 40, 50)
    moved = ideas.edit_text(conn, member.id, text["id"], None, (1, 2))
    assert (moved["text"], moved["x"]) == ("고친 글", 1)
    with pytest.raises(ValidationError):
        ideas.edit_text(conn, member.id, stroke(conn, owner, room)["id"], "글")


def test_anyone_in_the_room_erases_and_it_is_kept(conn, people, room):
    owner, member = people["owner"], people["member"]
    line = stroke(conn, owner, room)
    assert ideas.erase(conn, member.id, [line["id"]]) == 1
    assert ideas.erase(conn, member.id, [line["id"]]) == 0  # 이미 지움
    assert ideas.list_items(conn, owner.id, room["id"]) == []
    row = conn.execute(
        "SELECT removed_by, removed_at FROM idea_items WHERE id = ?", (line["id"],)
    ).fetchone()
    assert row["removed_by"] == member.id and row["removed_at"]
    with pytest.raises(NotFound):
        ideas.edit_text(conn, member.id, note(conn, owner, room)["id"] + 99, "없음")


def test_clear_is_for_owner_and_admin(conn, people, room):
    owner, member = people["owner"], people["member"]
    stroke(conn, member, room)
    note(conn, member, room)
    with pytest.raises(PermissionDenied):
        ideas.clear_board(conn, member.id, room["id"])
    assert ideas.clear_board(conn, owner.id, room["id"]) == 2
    stroke(conn, member, room)
    assert ideas.clear_board(conn, people["admin"].id, room["id"]) == 1


def test_outsiders_and_view_only_admin(conn, people, room):
    outsider, admin = people["outsider"], people["admin"]
    with pytest.raises(PermissionDenied):
        ideas.list_items(conn, outsider.id, room["id"])
    with pytest.raises(PermissionDenied):
        stroke(conn, outsider, room)
    # 관리자는 참여하지 않은 교실을 보기만 한다
    assert ideas.list_items(conn, admin.id, room["id"]) == []
    assert ideas.can_write(conn, admin.id, room["id"]) is False
    with pytest.raises(PermissionDenied):
        stroke(conn, admin, room)


def test_erase_only_one_room_at_a_time(conn, people, room):
    owner = people["owner"]
    other = create_project(conn, people["admin"].id, "다른방", (owner.id,))
    here = stroke(conn, owner, room)
    there = ideas.add_text(conn, owner.id, other["id"], ideas.TextDraft("저기", 0, 0, "ink"))
    with pytest.raises(NotFound):
        ideas.erase(conn, owner.id, [here["id"], there["id"]])
    with pytest.raises(ValidationError):
        ideas.erase(conn, owner.id, [])


def test_board_is_full_at_the_limit(conn, people, room, monkeypatch):
    monkeypatch.setattr(ideas, "MAX_ITEMS", 2)
    member = people["member"]
    stroke(conn, member, room)
    note(conn, member, room)
    with pytest.raises(ValidationError, match="꽉 찼어요"):
        stroke(conn, member, room)


def test_api_round_trip(app):
    project = ids(app)["project"]
    member = login(app.test_client(), "member")
    url = f"/api/projects/{project}/ideas"
    made = member.post(url, json=LINE, headers=HEADERS)
    assert made.status_code == 201
    text = member.post(url, json=NOTE, headers=HEADERS).get_json()["item"]
    assert text["text"] == "점심 메뉴 투표"
    listed = member.get(url).get_json()
    assert len(listed["items"]) == 2
    assert listed["can_write"] is True and listed["can_clear"] is False
    patched = member.patch(f"/api/ideas/{text['id']}", json={"x": 5, "y": 6}, headers=HEADERS)
    assert patched.get_json()["item"]["x"] == 5
    half = member.patch(f"/api/ideas/{text['id']}", json={"x": 5}, headers=HEADERS)
    assert half.status_code == 400
    erased = member.post(f"{url}/erase", json={"ids": [text["id"]]}, headers=HEADERS)
    assert erased.get_json() == {"erased": 1}
    assert member.post(f"{url}/clear", json={}, headers=HEADERS).status_code == 403
    owner = login(app.test_client(), "owner")
    assert owner.post(f"{url}/clear", json={}, headers=HEADERS).get_json() == {"erased": 1}


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "circle"},
        {**LINE, "points": [[1, 1]]},
        {**LINE, "color": "gold"},
        {**NOTE, "text": ""},
        {**NOTE, "x": -1},
    ],
)
def test_api_refuses_bad_input(app, body):
    member = login(app.test_client(), "member")
    url = f"/api/projects/{ids(app)['project']}/ideas"
    assert member.post(url, json=body, headers=HEADERS).status_code == 400


def test_api_missing_and_forbidden(app):
    project = ids(app)["project"]
    outsider = login(app.test_client(), "outsider")
    assert outsider.get(f"/api/projects/{project}/ideas").status_code == 403
    member = login(app.test_client(), "member")
    assert member.patch("/api/ideas/999", json={"text": "x"}, headers=HEADERS).status_code == 404
    gone = member.post("/api/projects/999/ideas/erase", json={"ids": [1]}, headers=HEADERS)
    assert gone.status_code == 404
