"""B21 room 의 쉼터 가구 자리·방향 (8차 2단계 F87 → 3단계 F92, room.py 가 300줄을 넘지 않게 나눔).

교실 물건 줄을 읽고 쓰는 도우미(room.py 도 쓴다), 가구 자리 정하기·옮기기·돌리기, 보드에 싣는 decor.
칸 계산 자체는 DB 를 모르는 room_layout.py 에 있다.
"""

import sqlite3
from dataclasses import dataclass

from src import shop
from src.db import transaction
from src.errors import Conflict, NotFound, ValidationError
from src.projects import bump_version, require_participant
from src.room_layout import FACINGS, FRONT, Box, check_layout, free_spot, overlaps, turned
from src.shop import Item

NOT_IN_ROOM_MSG = "이 교실에 없는 물건이에요."
NO_SPOT_MSG = "쉼터에 빈자리가 없어요. 다른 가구를 옮기거나 넣어 두세요."
MOVED_MEANWHILE_MSG = "그사이 다른 사람이 가구를 옮겼어요. 다시 불러올게요."
NOT_PLACED_FURNITURE_MSG = "놓여 있는 가구만 옮길 수 있어요."
BAD_FACING_MSG = "방향은 앞·오른쪽·왼쪽 중 하나예요."
CANNOT_TURN_MSG = "이 가구는 돌릴 수 없어요."
ORDER = {entry.id: index for index, entry in enumerate(shop.catalog())}  # 데이터 파일 순서

_ALL_ROWS_SQL = "SELECT * FROM room_items WHERE project_id = ?"
_PLACED_ROWS_SQL = "SELECT * FROM room_items WHERE project_id = ? AND placed = 1"


@dataclass(frozen=True)
class Move:
    """옮기기 한 줄. facing 이 None 이면 지금 방향 그대로 (8차 F92)."""

    item_id: str
    x: int
    y: int
    facing: str | None = None


def rows_of(conn: sqlite3.Connection, project_id: int, *, placed_only: bool) -> list[sqlite3.Row]:
    """그 교실 물건 줄, 데이터 파일 순서. 데이터 파일에서 빠진 상품은 화면에 그릴 수 없어 뺀다."""
    sql = _PLACED_ROWS_SQL if placed_only else _ALL_ROWS_SQL
    rows = [row for row in conn.execute(sql, (project_id,)) if row["item_id"] in ORDER]
    return sorted(rows, key=lambda row: ORDER[row["item_id"]])


def row_of(conn: sqlite3.Connection, project_id: int, item_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM room_items WHERE project_id = ? AND item_id = ?", (project_id, item_id)
    ).fetchone()


def set_placed(
    conn: sqlite3.Connection, project_id: int, item_ids: list[str], placed: bool
) -> None:
    conn.executemany(
        "UPDATE room_items SET placed = ? WHERE project_id = ? AND item_id = ?",
        [(int(placed), project_id, item_id) for item_id in item_ids],
    )


def _box(row: sqlite3.Row) -> Box:
    width, depth = turned(shop.item(row["item_id"]).size, row["facing"])
    return Box(row["pos_x"], row["pos_y"], width, depth)


def _furniture_boxes(conn: sqlite3.Connection, project_id: int) -> dict[str, Box]:
    """놓인 가구 중 자리가 있는 것: 상품 id → 칸 묶음 (돌린 크기)."""
    return {
        row["item_id"]: _box(row)
        for row in rows_of(conn, project_id, placed_only=True)
        if row["pos_x"] is not None and shop.item(row["item_id"]).size
    }


def spot_for(conn: sqlite3.Connection, project_id: int, entry: Item) -> tuple[int, int] | None:
    """가구를 앞모습으로 놓을 빈자리. 가구가 아니거나 빈자리가 없으면 None."""
    if entry.size is None:
        return None
    boxes = _furniture_boxes(conn, project_id)
    taken = [box for item_id, box in boxes.items() if item_id != entry.id]
    return free_spot(taken, entry.size)


def set_spot(
    conn: sqlite3.Connection,
    project_id: int,
    item_id: str,
    spot: tuple[int, int] | None,
    facing: str = FRONT,
) -> None:
    """자리와 방향을 적는다. 자리가 None(넣어 둠)이면 방향도 앞으로."""
    conn.execute(
        "UPDATE room_items SET pos_x = ?, pos_y = ?, facing = ?"
        " WHERE project_id = ? AND item_id = ?",
        (*(spot or (None, None)), facing if spot else FRONT, project_id, item_id),
    )


def place_spot(conn: sqlite3.Connection, project_id: int, entry: Item) -> None:
    """꺼내 놓는 가구에 앞모습 빈자리를 정한다(없으면 400). 가구가 아니면 아무것도 안 한다."""
    if entry.size is None:
        return
    spot = spot_for(conn, project_id, entry)
    if spot is None:
        raise ValidationError(NO_SPOT_MSG)
    set_spot(conn, project_id, entry.id, spot)


def fill_positions(conn: sqlite3.Connection) -> None:
    """판 15(8차 F87): 자리 없이 놓인 가구에 데이터 파일 순서로 빈자리를 준다.

    자리가 없으면 넣어 둔다.
    """
    projects = conn.execute("SELECT DISTINCT project_id FROM room_items").fetchall()
    for project in projects:
        project_id = project["project_id"]
        for row in rows_of(conn, project_id, placed_only=True):
            entry = shop.item(row["item_id"])
            if entry.size is None or row["pos_x"] is not None:
                continue
            spot = spot_for(conn, project_id, entry)
            set_spot(conn, project_id, entry.id, spot)
            if spot is None:
                set_placed(conn, project_id, [entry.id], placed=False)


def _decor_json(row: sqlite3.Row) -> dict:
    entry = shop.item(row["item_id"])
    piece = {"item_id": entry.id, "slot": entry.slot, "variant": row["variant"]}
    if entry.size and row["pos_x"] is not None:
        box = _box(row)
        piece.update(x=box.x, y=box.y, w=box.w, d=box.d, facing=row["facing"])
    return piece


def decor_of(conn: sqlite3.Connection, project_id: int) -> list[dict]:
    """보드 응답의 놓인 것, 데이터 파일 순서.

    [{item_id, slot, variant, (가구면) x, y, w, d, facing}] — w·d 는 돌린 크기.
    """
    return [_decor_json(row) for row in rows_of(conn, project_id, placed_only=True)]


def _check_moves(moves: list[Move]) -> None:
    if not moves:
        raise ValidationError("옮긴 가구가 없어요.")
    if len({move.item_id for move in moves}) != len(moves):
        raise ValidationError("같은 가구를 두 번 옮겼어요.")
    if any(move.facing is not None and move.facing not in FACINGS for move in moves):
        raise ValidationError(BAD_FACING_MSG)


def _moved_box(conn: sqlite3.Connection, project_id: int, move: Move, placed: set[str]) -> Box:
    """옮긴 뒤 칸 묶음 (돌렸으면 돌린 크기). 그 교실에 놓인 가구가 아니면 404·400."""
    row = row_of(conn, project_id, move.item_id)
    if row is None or move.item_id not in ORDER:
        raise NotFound(NOT_IN_ROOM_MSG)
    if move.item_id not in placed:
        raise ValidationError(NOT_PLACED_FURNITURE_MSG)
    entry = shop.item(move.item_id)
    facing = move.facing or row["facing"]
    if facing != FRONT and not entry.sides:
        raise ValidationError(CANNOT_TURN_MSG)
    width, depth = turned(entry.size, facing)
    return Box(move.x, move.y, width, depth)


def move_furniture(
    conn: sqlite3.Connection, actor_id: int, project_id: int, moves: list[Move]
) -> list[dict]:
    """쉼터 가구 옮기기·돌리기(8차 F87·F92): 교실 참여자 누구나, 한 번에. 바뀐 decor 를 돌려준다."""
    _check_moves(moves)
    with transaction(conn):
        require_participant(conn, actor_id, project_id)
        boxes = _furniture_boxes(conn, project_id)
        moved = {move.item_id: _moved_box(conn, project_id, move, set(boxes)) for move in moves}
        check_layout({shop.item(item_id).label: box for item_id, box in moved.items()})
        staying = [box for item_id, box in boxes.items() if item_id not in moved]
        if any(overlaps(box, other) for box in moved.values() for other in staying):
            raise Conflict(MOVED_MEANWHILE_MSG)
        for move in moves:
            facing = move.facing or row_of(conn, project_id, move.item_id)["facing"]
            set_spot(conn, project_id, move.item_id, (move.x, move.y), facing)
        bump_version(conn, project_id)
        return decor_of(conn, project_id)
