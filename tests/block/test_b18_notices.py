"""B18 notices 블록 시험: 공지 쓰기·고치기·내리기는 관리자만, 새 공지 점 (F31)."""

from datetime import timedelta

import pytest

from src import notices
from src.db import utc_now
from src.errors import NotFound, PermissionDenied, ValidationError


def post(conn, actor, title="업데이트", body="쪽지가 생겼어요", now=None):
    return notices.post_notice(conn, actor.id, title, body, now or utc_now())


def test_only_admin_writes(conn, people):
    with pytest.raises(PermissionDenied):
        post(conn, people["owner"])
    notice = post(conn, people["admin"], " 12월 업데이트 ", "줄1\n줄2")
    assert notice["title"] == "12월 업데이트"
    assert notice["body"] == "줄1\n줄2"
    assert notice["author"] == "관리자"
    with pytest.raises(PermissionDenied):
        notices.edit_notice(conn, people["member"].id, notice["id"], "a", "b", utc_now())
    with pytest.raises(PermissionDenied):
        notices.remove_notice(conn, people["member"].id, notice["id"], utc_now())


@pytest.mark.parametrize(
    ("title", "body"),
    [
        ("", "본문"),
        ("가" * (notices.MAX_TITLE_LEN + 1), "본문"),
        ("제목", "  "),
        ("제목", "가" * (notices.MAX_BODY_LEN + 1)),
    ],
)
def test_lengths(conn, people, title, body):
    with pytest.raises(ValidationError):
        post(conn, people["admin"], title, body)


def test_unread_dot_clears_when_list_opened(conn, people):
    start = utc_now()
    assert notices.has_unread(conn, people["member"].id) is False
    post(conn, people["admin"], now=start)
    assert notices.has_unread(conn, people["member"].id) is True
    listed = notices.list_notices(conn, people["member"].id, start + timedelta(seconds=1))
    assert [n["title"] for n in listed] == ["업데이트"]
    assert notices.has_unread(conn, people["member"].id) is False
    assert notices.has_unread(conn, people["owner"].id) is True


def test_edit_is_not_a_new_notice(conn, people):
    start = utc_now()
    notice = post(conn, people["admin"], now=start)
    notices.list_notices(conn, people["member"].id, start + timedelta(seconds=1))
    later = start + timedelta(minutes=5)
    edited = notices.edit_notice(conn, people["admin"].id, notice["id"], "고침", "새 본문", later)
    assert (edited["title"], edited["body"]) == ("고침", "새 본문")
    assert notices.has_unread(conn, people["member"].id) is False


def test_removed_notice_disappears(conn, people):
    notice = post(conn, people["admin"])
    notices.remove_notice(conn, people["admin"].id, notice["id"], utc_now())
    assert notices.list_notices(conn, people["member"].id, utc_now()) == []
    assert notices.has_unread(conn, people["owner"].id) is False
    with pytest.raises(NotFound):
        notices.edit_notice(conn, people["admin"].id, notice["id"], "a", "b", utc_now())
