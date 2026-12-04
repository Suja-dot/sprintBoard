"""B11 memos 블록 시험: 익명성·권한·한도·보드 버전."""

import json

import pytest

from src import board, memos
from src.errors import NotFound, PermissionDenied, ValidationError
from src.models import MemoDraft


def test_anonymous_memo_hides_author_everywhere(conn, people, room):
    memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="익명 칭찬해요"))
    for viewer in ("member", "owner", "admin"):
        listed = memos.list_memos(conn, people[viewer].id, room["id"])
        serialized = json.dumps(listed, ensure_ascii=False)
        assert listed[0]["author"] is None
        assert "참여" not in serialized  # 작성자 이름
        assert "author_id" not in serialized
        assert set(listed[0]) == {
            "id",
            "text",
            "color",
            "created_at",
            "author",
            "mine",
            "removable",
        }


def test_named_memo_shows_author(conn, people, room):
    memos.post_memo(
        conn,
        people["member"].id,
        room["id"],
        MemoDraft(text="실명 메모", anonymous=False, color="mint"),
    )
    listed = memos.list_memos(conn, people["owner"].id, room["id"])
    assert listed[0]["author"] == {"name": "참여"}
    assert listed[0]["color"] == "mint"


def test_mine_and_removable_flags(conn, people, room):
    memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="내 메모"))
    mine = memos.list_memos(conn, people["member"].id, room["id"])[0]
    as_owner = memos.list_memos(conn, people["owner"].id, room["id"])[0]
    assert (mine["mine"], mine["removable"]) == (True, True)
    assert (as_owner["mine"], as_owner["removable"]) == (False, True)


def test_only_author_or_manager_removes(conn, people, room):
    memo = memos.post_memo(conn, people["owner"].id, room["id"], MemoDraft(text="담당 메모"))
    with pytest.raises(PermissionDenied):
        memos.remove_memo(conn, people["member"].id, memo["id"])
    mine = memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="참여 메모"))
    memos.remove_memo(conn, people["member"].id, mine["id"])
    memos.remove_memo(conn, people["admin"].id, memo["id"])
    assert memos.list_memos(conn, people["member"].id, room["id"]) == []
    removed_by = conn.execute("SELECT removed_by FROM memos WHERE id = ?", (memo["id"],)).fetchone()
    assert removed_by[0] == people["admin"].id
    with pytest.raises(NotFound):
        memos.remove_memo(conn, people["admin"].id, memo["id"])


def test_outsider_and_validation(conn, people, room):
    with pytest.raises(PermissionDenied):
        memos.list_memos(conn, people["outsider"].id, room["id"])
    with pytest.raises(PermissionDenied):
        memos.post_memo(conn, people["outsider"].id, room["id"], MemoDraft(text="몰래"))
    with pytest.raises(ValidationError):
        memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="   "))
    with pytest.raises(ValidationError):
        memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="가" * 201))
    with pytest.raises(ValidationError):
        memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="a", color="black"))


def test_board_full_at_fifty(conn, people, room, monkeypatch):
    monkeypatch.setattr(memos, "MAX_MEMOS_PER_PROJECT", 2)
    memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="1"))
    memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="2"))
    with pytest.raises(ValidationError, match="가득"):
        memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="3"))


def test_memo_changes_bump_board_version(conn, people, room):
    before = board.board_version(conn, people["member"].id, room["id"])
    memo = memos.post_memo(conn, people["member"].id, room["id"], MemoDraft(text="버전"))
    memos.remove_memo(conn, people["member"].id, memo["id"])
    assert board.board_version(conn, people["member"].id, room["id"]) == before + 2
