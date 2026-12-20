"""B22 ideas: 화이트보드 뒷면 아이디어판 (9차 F99). 교실마다 하나, 스프린트와 상관없다.

선과 글 상자를 하나씩 따로 저장한다. 그림 한 장으로 저장하면 두 사람이 동시에 그릴 때 나중에 올린
그림이 앞 그림을 덮지만, 하나씩 더하면 겹쳐 써도 잃지 않는다 (DESIGN 8). 지운 것은 지우지 않고
지운 사람·시각만 남긴다(메모·쓰레기통처럼). 작성자 이름은 응답에 넣지 않는다(함께 쓰는 낙서장).
"""

import json
import sqlite3
from dataclasses import dataclass

from src.db import row_dict, transaction, utc_now_iso
from src.errors import NotFound, PermissionDenied, ValidationError
from src.projects import (
    bump_version,
    can_manage,
    is_participant,
    require_member,
    require_owner,
)

BOARD_W, BOARD_H = 1600, 900  # 판 좌표 (16:9). 화면은 너비에 맞춰 줄인다 (미정 69)
PEN_COLORS = ("ink", "red", "blue", "green", "orange", "purple")
PEN_SIZES = (4, 10)  # 가늘게·굵게 (판 좌표)
MIN_POINTS = 2
MAX_POINTS = 500  # 선 하나의 점 수 (화면이 넘으면 나눠 보낸다)
MAX_TEXT_LEN = 100
MAX_ITEMS = 2000  # 교실마다 살아 있는 것
MAX_ERASE = 200  # 한 번에 지우는 것
KIND_STROKE = "stroke"
KIND_TEXT = "text"
VIEW_ONLY_MSG = "이 교실 참여자만 아이디어판에 쓸 수 있어요. 지금은 보기만 할 수 있어요."
FULL_MSG = "아이디어판이 꽉 찼어요. 조금 지운 뒤 써 주세요."
GONE_MSG = "이미 지운 것이에요."
ITEM_SELECT = (
    "SELECT id, project_id, kind, author_id, color, size, points, text, pos_x, pos_y, removed_at"
    " FROM idea_items"
)


@dataclass(frozen=True)
class StrokeDraft:
    points: object
    color: object
    size: object


@dataclass(frozen=True)
class TextDraft:
    text: object
    x: object
    y: object
    color: object


def _is_int(value: object) -> bool:
    # bool 은 int 의 하위형이라 따로 막는다
    return isinstance(value, int) and not isinstance(value, bool)


def _check_coordinate(x: object, y: object) -> tuple[int, int]:
    if not (_is_int(x) and _is_int(y)) or not (0 <= x <= BOARD_W and 0 <= y <= BOARD_H):
        raise ValidationError(f"자리는 0~{BOARD_W} × 0~{BOARD_H} 의 정수여야 해요.")
    return x, y


def _check_color(color: object) -> str:
    if color not in PEN_COLORS:
        raise ValidationError("고를 수 있는 색이 아니에요.")
    return color


def check_stroke(points: object, color: object, size: object) -> list[list[int]]:
    """선 검사: 점 2~MAX_POINTS 개, 판 안의 정수 좌표, 정해진 색·굵기."""
    _check_color(color)
    if size not in PEN_SIZES or not _is_int(size):
        raise ValidationError("고를 수 있는 굵기가 아니에요.")
    if not isinstance(points, list) or not MIN_POINTS <= len(points) <= MAX_POINTS:
        raise ValidationError(f"선은 점 {MIN_POINTS}~{MAX_POINTS}개로 보내 주세요.")
    checked = []
    for point in points:
        if not isinstance(point, list) or len(point) != len(("x", "y")):
            raise ValidationError("선의 점은 [x, y] 로 보내 주세요.")
        checked.append(list(_check_coordinate(*point)))
    return checked


def check_text(text: object) -> str:
    """글 상자 검사: 앞뒤 공백을 뺀 1~MAX_TEXT_LEN 자."""
    if not isinstance(text, str) or not text.strip():
        raise ValidationError("글을 적어 주세요.")
    cleaned = text.strip()
    if len(cleaned) > MAX_TEXT_LEN:
        raise ValidationError(f"글 상자는 {MAX_TEXT_LEN}자까지예요.")
    return cleaned


def _require_writer(conn: sqlite3.Connection, actor_id: int, project_id: int) -> None:
    """쓰기는 승인된 참여자만. 참여하지 않은 교실을 보는 관리자는 보기만 한다."""
    require_member(conn, actor_id, project_id)
    if not is_participant(conn, actor_id, project_id):
        raise PermissionDenied(VIEW_ONLY_MSG)


def _view(row: dict, actor_id: int) -> dict:
    view = {
        "id": row["id"],
        "kind": row["kind"],
        "color": row["color"],
        "mine": row["author_id"] == actor_id,
    }
    if row["kind"] == KIND_STROKE:
        view.update(size=row["size"], points=json.loads(row["points"]))
    else:
        view.update(text=row["text"], x=row["pos_x"], y=row["pos_y"])
    return view


def _load(conn: sqlite3.Connection, item_id: int) -> dict:
    row = row_dict(conn.execute(f"{ITEM_SELECT} WHERE id = ?", (item_id,)).fetchone())  # noqa: S608
    if row is None:
        raise NotFound("아이디어판에 없는 것이에요.")
    return row


def list_items(conn: sqlite3.Connection, actor_id: int, project_id: int) -> list[dict]:
    """살아 있는 선·글 상자, 쓴 순서대로(뒤에 오는 것이 위)."""
    require_member(conn, actor_id, project_id)
    rows = conn.execute(
        f"{ITEM_SELECT} WHERE project_id = ? AND removed_at IS NULL ORDER BY id",  # noqa: S608
        (project_id,),
    ).fetchall()
    return [_view(dict(row), actor_id) for row in rows]


def can_write(conn: sqlite3.Connection, actor_id: int, project_id: int) -> bool:
    return is_participant(conn, actor_id, project_id)


def can_clear(conn: sqlite3.Connection, actor_id: int, project_id: int) -> bool:
    return can_manage(conn, actor_id, project_id)


def _insert(conn: sqlite3.Connection, project_id: int, values: dict) -> int:
    with transaction(conn):
        live = conn.execute(
            "SELECT COUNT(*) FROM idea_items WHERE project_id = ? AND removed_at IS NULL",
            (project_id,),
        ).fetchone()[0]
        if live >= MAX_ITEMS:
            raise ValidationError(FULL_MSG)
        now = utc_now_iso()
        cursor = conn.execute(
            "INSERT INTO idea_items (project_id, kind, author_id, color, size, points, text,"
            " pos_x, pos_y, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                project_id,
                values["kind"],
                values["author_id"],
                values["color"],
                values.get("size"),
                values.get("points"),
                values.get("text"),
                values.get("x"),
                values.get("y"),
                now,
                now,
            ),
        )
        bump_version(conn, project_id)
    return cursor.lastrowid


def add_stroke(
    conn: sqlite3.Connection, actor_id: int, project_id: int, stroke: StrokeDraft
) -> dict:
    _require_writer(conn, actor_id, project_id)
    points = check_stroke(stroke.points, stroke.color, stroke.size)
    item_id = _insert(
        conn,
        project_id,
        {
            "kind": KIND_STROKE,
            "author_id": actor_id,
            "color": stroke.color,
            "size": stroke.size,
            "points": json.dumps(points, separators=(",", ":")),
        },
    )
    return _view(_load(conn, item_id), actor_id)


def add_text(conn: sqlite3.Connection, actor_id: int, project_id: int, note: TextDraft) -> dict:
    _require_writer(conn, actor_id, project_id)
    text = check_text(note.text)
    x, y = _check_coordinate(note.x, note.y)
    item_id = _insert(
        conn,
        project_id,
        {
            "kind": KIND_TEXT,
            "author_id": actor_id,
            "color": _check_color(note.color),
            "text": text,
            "x": x,
            "y": y,
        },
    )
    return _view(_load(conn, item_id), actor_id)


def edit_text(
    conn: sqlite3.Connection,
    actor_id: int,
    item_id: int,
    text: object = None,
    place: tuple[object, object] | None = None,
) -> dict:
    """글 상자 글·자리 고치기(누구 것이든, 참여자). place = (x, y)."""
    item = _load(conn, item_id)
    _require_writer(conn, actor_id, item["project_id"])
    if item["kind"] != KIND_TEXT:
        raise ValidationError("선은 고칠 수 없어요. 지우고 다시 그려 주세요.")
    new_text = check_text(text) if text is not None else item["text"]
    x, y = _check_coordinate(*place) if place is not None else (item["pos_x"], item["pos_y"])
    with transaction(conn):
        # 지워졌는지는 UPDATE 와 같은 문장에서 본다 (읽은 뒤 누가 지웠을 수 있다)
        updated = conn.execute(
            "UPDATE idea_items SET text = ?, pos_x = ?, pos_y = ?, updated_at = ? "
            "WHERE id = ? AND removed_at IS NULL",
            (new_text, x, y, utc_now_iso(), item_id),
        ).rowcount
        if not updated:
            raise NotFound(GONE_MSG)
        bump_version(conn, item["project_id"])
    return _view(_load(conn, item_id), actor_id)


def erase(conn: sqlite3.Connection, actor_id: int, item_ids: object) -> int:
    """누구 것이든 지운다(참여자). 이미 지운 것은 건너뛰고 지운 수를 돌려준다.

    한 번에 한 교실 것만 지운다.
    """
    if (
        not isinstance(item_ids, list)
        or not 1 <= len(item_ids) <= MAX_ERASE
        or not all(_is_int(item_id) for item_id in item_ids)
    ):
        raise ValidationError(f"지울 것을 1~{MAX_ERASE}개 골라 주세요.")
    marks = ", ".join("?" for _ in item_ids)
    # marks 는 '?' 자리표뿐이라(값은 바인딩) 글자로 붙인다
    rooms = {
        row["project_id"]
        for row in conn.execute(
            f"SELECT project_id FROM idea_items WHERE id IN ({marks})",  # noqa: S608
            item_ids,
        )
    }
    if len(rooms) != 1:
        raise NotFound("아이디어판에 없는 것이에요.")
    project_id = rooms.pop()
    _require_writer(conn, actor_id, project_id)
    with transaction(conn):
        erased = conn.execute(
            f"UPDATE idea_items SET removed_by = ?, removed_at = ? WHERE id IN ({marks})"  # noqa: S608
            " AND removed_at IS NULL",
            (actor_id, utc_now_iso(), *item_ids),
        ).rowcount
        if erased:
            bump_version(conn, project_id)
    return erased


def clear_board(conn: sqlite3.Connection, actor_id: int, project_id: int) -> int:
    """모두 지우기: 담당자·관리자만."""
    require_owner(conn, actor_id, project_id)
    with transaction(conn):
        erased = conn.execute(
            "UPDATE idea_items SET removed_by = ?, removed_at = ?"
            " WHERE project_id = ? AND removed_at IS NULL",
            (actor_id, utc_now_iso(), project_id),
        ).rowcount
        if erased:
            bump_version(conn, project_id)
    return erased
