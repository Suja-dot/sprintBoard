"""쪽지(F27)·공지사항(F31) API."""

from flask import Blueprint, jsonify, request

from src import notes, notices
from src.db import utc_now
from src.errors import ValidationError
from src.routes.common import conn, get_int, get_str, json_body, login_api, me

bp = Blueprint("notes_api", __name__)


def _before_id() -> int | None:
    raw = request.args.get("before")
    if raw is None or raw == "":
        return None
    # isdigit 은 '²' 도 통과시켜 int() 에서 터진다. 아스키 숫자이고 SQLite 정수 안이어야 한다
    if not (raw.isascii() and raw.isdecimal()) or int(raw) > notes.NEWEST:
        raise ValidationError("'before' 는 쪽지 번호여야 해요.")
    return int(raw)


@bp.get("/api/notes")
@login_api
def list_notes():
    box = request.args.get("box", notes.BOX_INBOX)
    return jsonify({"notes": notes.list_notes(conn(), me().id, box, _before_id())})


@bp.post("/api/notes")
@login_api
def send_note():
    body = json_body()
    note = notes.send_note(conn(), me().id, get_int(body, "to"), get_str(body, "body"), utc_now())
    return jsonify({"note": note}), 201


@bp.post("/api/notes/<int:note_id>/read")
@login_api
def read_note(note_id: int):
    return jsonify({"note": notes.read_note(conn(), me().id, note_id, utc_now())})


@bp.delete("/api/notes/<int:note_id>")
@login_api
def hide_note(note_id: int):
    notes.hide_note(conn(), me().id, note_id)
    return jsonify({"ok": True})


@bp.get("/api/notes/unread")
@login_api
def unread():
    """위 막대가 15초마다 묻는다: 안 읽은 쪽지 수와 새 공지가 있는지."""
    user_id = me().id
    return jsonify(
        {
            "unread": notes.unread_count(conn(), user_id),
            "notices": notices.has_unread(conn(), user_id),
        }
    )


@bp.get("/api/notes/recipients")
@login_api
def recipients():
    return jsonify({"recipients": notes.recipients(conn(), me().id)})


@bp.get("/api/notices")
@login_api
def list_notices():
    return jsonify({"notices": notices.list_notices(conn(), me().id, utc_now())})


@bp.post("/api/admin/notices")
@login_api
def post_notice():
    body = json_body()
    notice = notices.post_notice(
        conn(), me().id, get_str(body, "title"), get_str(body, "body"), utc_now()
    )
    return jsonify({"notice": notice}), 201


@bp.patch("/api/admin/notices/<int:notice_id>")
@login_api
def edit_notice(notice_id: int):
    body = json_body()
    notice = notices.edit_notice(
        conn(), me().id, notice_id, get_str(body, "title"), get_str(body, "body"), utc_now()
    )
    return jsonify({"notice": notice})


@bp.delete("/api/admin/notices/<int:notice_id>")
@login_api
def remove_notice(notice_id: int):
    notices.remove_notice(conn(), me().id, notice_id, utc_now())
    return jsonify({"ok": True})
