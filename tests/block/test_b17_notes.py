"""B17 notes 블록 시험: 쪽지 보내기·목록·읽음·지우기·안 읽은 수·받는 사람 (F27)."""

from datetime import timedelta

import pytest

from src import notes
from src.accounts import admin_update_user
from src.db import utc_now
from src.errors import NotFound, PermissionDenied, ValidationError
from src.models import UserChanges


def send(conn, sender, recipient, body="안녕하세요", now=None):
    return notes.send_note(conn, sender.id, recipient.id, body, now or utc_now())


def test_send_and_both_boxes(conn, people, room):
    note = send(conn, people["owner"], people["member"], "  회의 10시예요  ")
    assert note["body"] == "회의 10시예요"
    assert note["mine"] is True and note["read"] is False
    assert note["from"]["name"] == "담당" and note["to"]["name"] == "참여"
    inbox = notes.list_notes(conn, people["member"].id, notes.BOX_INBOX)
    sent = notes.list_notes(conn, people["owner"].id, notes.BOX_SENT)
    assert [n["id"] for n in inbox] == [note["id"]] == [n["id"] for n in sent]
    assert inbox[0]["mine"] is False
    assert notes.list_notes(conn, people["owner"].id, notes.BOX_INBOX) == []


def test_only_classmates_but_admin_can_write_anyone(conn, people, room):
    with pytest.raises(PermissionDenied):
        send(conn, people["member"], people["outsider"])
    with pytest.raises(PermissionDenied):
        send(conn, people["outsider"], people["member"])
    assert send(conn, people["admin"], people["outsider"])["to"]["name"] == "바깥"


def test_not_to_myself_or_inactive(conn, people, room):
    with pytest.raises(ValidationError):
        send(conn, people["member"], people["member"])
    admin_update_user(conn, people["admin"].id, people["member"].id, UserChanges(is_active=False))
    with pytest.raises(ValidationError):
        send(conn, people["owner"], people["member"])


@pytest.mark.parametrize("body", ["", "   ", "가" * (notes.MAX_NOTE_LEN + 1)])
def test_body_length(conn, people, room, body):
    with pytest.raises(ValidationError):
        send(conn, people["owner"], people["member"], body)


def test_send_limit_per_ten_minutes(conn, people, room):
    start = utc_now()
    for index in range(notes.SEND_LIMIT):
        send(conn, people["owner"], people["member"], f"{index}", start)
    with pytest.raises(ValidationError):
        send(conn, people["owner"], people["member"], "하나 더", start)
    later = start + timedelta(minutes=notes.SEND_WINDOW_MINUTES, seconds=1)
    assert send(conn, people["owner"], people["member"], "이제 됨", later)


def test_only_recipient_marks_read(conn, people, room):
    note = send(conn, people["owner"], people["member"])
    assert notes.read_note(conn, people["owner"].id, note["id"], utc_now())["read"] is False
    assert notes.unread_count(conn, people["member"].id) == 1
    assert notes.read_note(conn, people["member"].id, note["id"], utc_now())["read"] is True
    assert notes.unread_count(conn, people["member"].id) == 0


def test_others_cannot_see_a_note(conn, people, room):
    note = send(conn, people["owner"], people["member"])
    with pytest.raises(NotFound):
        notes.read_note(conn, people["outsider"].id, note["id"], utc_now())
    with pytest.raises(NotFound):
        notes.hide_note(conn, people["outsider"].id, note["id"])


def test_hide_only_from_my_box(conn, people, room):
    note = send(conn, people["owner"], people["member"])
    notes.hide_note(conn, people["member"].id, note["id"])
    assert notes.list_notes(conn, people["member"].id, notes.BOX_INBOX) == []
    assert notes.unread_count(conn, people["member"].id) == 0
    assert [n["id"] for n in notes.list_notes(conn, people["owner"].id, notes.BOX_SENT)] == [
        note["id"]
    ]
    with pytest.raises(NotFound):
        notes.read_note(conn, people["member"].id, note["id"], utc_now())


def test_paging_and_bad_box(conn, people, room):
    start = utc_now()
    for index in range(notes.PAGE_SIZE + 2):  # 1분 간격이라 10분 제한에 걸리지 않는다
        send(conn, people["owner"], people["member"], f"{index}", start + timedelta(minutes=index))
    first = notes.list_notes(conn, people["member"].id, notes.BOX_INBOX)
    assert len(first) == notes.PAGE_SIZE
    rest = notes.list_notes(conn, people["member"].id, notes.BOX_INBOX, first[-1]["id"])
    assert [n["body"] for n in rest] == ["1", "0"]
    with pytest.raises(ValidationError):
        notes.list_notes(conn, people["member"].id, "trash")


def test_recipients_are_classmates_or_everyone_for_admin(conn, people, room):
    names = [r["name"] for r in notes.recipients(conn, people["member"].id)]
    assert names == ["담당"]
    assert "character" in notes.recipients(conn, people["member"].id)[0]
    assert notes.recipients(conn, people["outsider"].id) == []
    admin_names = {r["name"] for r in notes.recipients(conn, people["admin"].id)}
    assert admin_names == {"담당", "참여", "바깥"}
