"""B11 memos 블록 시험: 익명성·권한·한도·보드 버전."""

import json

import pytest

from src import board, memos
from src.errors import NotFound, PermissionDenied, ValidationError
from src.models import MemoDraft

PIN = "1234"


def test_memo_is_always_anonymous(conn, people, room):
    memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="익명 칭찬해요", pin=PIN))
    for viewer in ("member", "owner", "admin"):
        listed = memos.list_memos(conn, people[viewer].id, room["id"])
        serialized = json.dumps(listed, ensure_ascii=False)
        assert "참여" not in serialized  # 작성자 이름
        assert "author" not in serialized
        assert PIN not in serialized
        # 쓴 사람 자신에게도 '내 메모'라는 표시가 없다 (옆 사람이 화면을 봐도 모르게)
        assert set(listed[0]) == {"id", "text", "color", "created_at", "x", "y", "removable", "pin"}
    as_member = memos.list_memos(conn, people["member"].id, room["id"])[0]
    as_owner = memos.list_memos(conn, people["owner"].id, room["id"])[0]
    assert (as_member["removable"], as_member["pin"]) == (False, True)
    assert as_owner["removable"] is True


@pytest.mark.parametrize("pin", [None, "", "123", "12345", "abcd", "12 4"])
def test_pin_must_be_four_digits(conn, people, room, pin):
    with pytest.raises(ValidationError, match="4자리"):
        memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="메모", pin=pin))


def test_anyone_with_pin_removes(conn, people, room):
    memo = memos.post_memo(
        conn, people["owner"].id, room["id"], MemoDraft(text="담당 메모", pin=PIN)
    )
    with pytest.raises(ValidationError, match="비밀번호"):
        memos.remove_memo(conn, people["member"].id, memo["id"])
    with pytest.raises(PermissionDenied, match="맞지 않아요"):
        memos.remove_memo(conn, people["member"].id, memo["id"], "0000")
    memos.remove_memo(conn, people["member"].id, memo["id"], PIN)
    assert memos.list_memos(conn, people["member"].id, room["id"]) == []
    with pytest.raises(NotFound):
        memos.remove_memo(conn, people["admin"].id, memo["id"])


def test_wrong_pins_lock_memo_for_managers_only(conn, people, room):
    memo = memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="잠김", pin=PIN))
    for _ in range(memos.MAX_PIN_FAILURES):
        with pytest.raises(PermissionDenied):
            memos.remove_memo(conn, people["member"].id, memo["id"], "9999")
    with pytest.raises(PermissionDenied, match="담당자만"):
        memos.remove_memo(conn, people["member"].id, memo["id"], PIN)
    assert memos.list_memos(conn, people["member"].id, room["id"])[0]["pin"] is False
    memos.remove_memo(conn, people["owner"].id, memo["id"])


@pytest.mark.parametrize("manager", ["owner", "admin"])
def test_managers_remove_without_pin(conn, people, room, manager):
    memo = memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="떼기", pin=PIN))
    memos.remove_memo(conn, people[manager].id, memo["id"])
    removed_by = conn.execute("SELECT removed_by FROM memos WHERE id = ?", (memo["id"],)).fetchone()
    assert removed_by[0] == people[manager].id


def test_old_memo_without_pin_only_managers_remove(conn, people, room):
    conn.execute(
        "INSERT INTO memos (project_id, author_id, anonymous, text, color, created_at)"
        " VALUES (?, ?, 0, '예전 메모', 'yellow', '2026-01-01T00:00:00+00:00')",
        (room["id"], people["member"].id),
    )
    memo = memos.list_memos(conn, people["member"].id, room["id"])[0]
    assert memo["pin"] is False
    with pytest.raises(PermissionDenied, match="담당자만"):
        memos.remove_memo(conn, people["member"].id, memo["id"], PIN)
    memos.remove_memo(conn, people["owner"].id, memo["id"])


def test_outsider_and_validation(conn, people, room):
    with pytest.raises(PermissionDenied):
        memos.list_memos(conn, people["outsider"].id, room["id"])
    with pytest.raises(PermissionDenied):
        memos.post_memo(conn, people["outsider"].id, room["id"], MemoDraft(text="몰래", pin=PIN))
    with pytest.raises(ValidationError):
        memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="   ", pin=PIN))
    with pytest.raises(ValidationError):
        memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="가" * 201, pin=PIN))
    with pytest.raises(ValidationError):
        memos.post_memo(
            conn, people["member"].id, room["id"], MemoDraft(text="a", color="black", pin=PIN)
        )


def test_board_full_at_fifty(conn, people, room, monkeypatch):
    monkeypatch.setattr(memos, "MAX_MEMOS_PER_PROJECT", 2)
    memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="1", pin=PIN))
    memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="2", pin=PIN))
    with pytest.raises(ValidationError, match="가득"):
        memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="3", pin=PIN))


def test_memo_changes_bump_board_version(conn, people, room):
    before = board.board_version(conn, people["member"].id, room["id"])
    memo = memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="버전", pin=PIN))
    memos.remove_memo(conn, people["member"].id, memo["id"], PIN)
    assert board.board_version(conn, people["member"].id, room["id"]) == before + 2


def test_memo_keeps_board_position(conn, people, room):
    memos.post_memo(
        conn,
        people["member"].id,
        room["id"],
        MemoDraft(text="여기", pos_x=0.25, pos_y=1.0, pin=PIN),
    )
    memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="아무데나", pin=PIN))
    listed = {memo["text"]: memo for memo in memos.list_memos(conn, people["owner"].id, room["id"])}
    assert (listed["여기"]["x"], listed["여기"]["y"]) == (0.25, 1.0)
    assert (listed["아무데나"]["x"], listed["아무데나"]["y"]) == (None, None)


@pytest.mark.parametrize(("pos_x", "pos_y"), [(-0.1, 0.5), (0.5, 1.5)])
def test_memo_position_outside_board_rejected(conn, people, room, pos_x, pos_y):
    with pytest.raises(ValidationError, match="0~1"):
        memos.post_memo(
            conn,
            people["member"].id,
            room["id"],
            MemoDraft(text="밖", pos_x=pos_x, pos_y=pos_y, pin=PIN),
        )


def test_any_member_moves_memo_without_leaving_a_name(conn, people, room):
    """붙은 메모는 참여자 누구나 끌어 옮긴다. 비밀번호도 필요 없고, 누가 옮겼는지도 남지 않는다."""
    memo = memos.post_memo(
        conn,
        people["owner"].id,
        room["id"],
        MemoDraft(text="옮겨 줘", pin=PIN, pos_x=0.1, pos_y=0.1),
    )
    before = board.board_version(conn, people["member"].id, room["id"])
    moved = memos.move_memo(conn, people["member"].id, memo["id"], 0.8, 0.6)
    assert (moved["x"], moved["y"]) == (0.8, 0.6)
    assert set(moved) == {"id", "text", "color", "created_at", "x", "y", "removable", "pin"}
    listed = memos.list_memos(conn, people["owner"].id, room["id"])[0]
    assert (listed["x"], listed["y"]) == (0.8, 0.6)
    assert board.board_version(conn, people["member"].id, room["id"]) == before + 1


def test_memo_move_rules(conn, people, room):
    memo = memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="자리", pin=PIN))
    with pytest.raises(PermissionDenied):
        memos.move_memo(conn, people["outsider"].id, memo["id"], 0.5, 0.5)
    with pytest.raises(ValidationError, match="0~1"):
        memos.move_memo(conn, people["member"].id, memo["id"], 1.5, 0.5)
    with pytest.raises(ValidationError, match="자리"):
        memos.move_memo(conn, people["member"].id, memo["id"], None, 0.5)
    memos.remove_memo(conn, people["member"].id, memo["id"], PIN)
    with pytest.raises(NotFound):
        memos.move_memo(conn, people["member"].id, memo["id"], 0.5, 0.5)


def test_moved_and_new_memos_go_on_top(conn, people, room):
    """9차 F97: 옮긴 메모·새로 붙인 메모가 목록 끝(맨 위). 겹쳐도 방금 옮긴 것을 다시 잡는다."""
    member = people["member"]

    def post(text):
        draft = MemoDraft(text=text, pin=PIN, pos_x=1.0, pos_y=0.0)
        return memos.post_memo(conn, member.id, room["id"], draft)["id"]

    first, second = post("아래"), post("위")
    order = [memo["id"] for memo in memos.list_memos(conn, member.id, room["id"])]
    assert order == [first, second]
    memos.move_memo(conn, member.id, first, 1.0, 0.0)
    order = [memo["id"] for memo in memos.list_memos(conn, member.id, room["id"])]
    assert order == [second, first]
    third = post("새것")
    order = [memo["id"] for memo in memos.list_memos(conn, member.id, room["id"])]
    assert order[-1] == third
