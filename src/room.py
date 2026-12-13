"""B21 room: 교실 공용 치장 (2026-12-10 3단계, F40~F44).

교실 상품은 산 사람의 코인으로 사지만 그 교실 것이다. 같은 교실에 같은 상품은 하나, 넣어 둔 것도
지우지 않는다. 바닥재·벽지·러그는 하나만 놓이고, 가구는 화면이 붐비지 않게 수를 막는다.
애완동물은 4차(F54)부터 사람 것이라, 여기서는 그 교실 참여자들의 동물을 골라 보드에 싣기만 한다.
"""

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime

from src import coins, shop
from src.db import iso, transaction
from src.errors import Conflict, NotFound, PermissionDenied, ValidationError
from src.projects import (
    bump_version,
    can_manage,
    is_participant,
    require_member,
    require_participant,
)
from src.room_layout import Box, check_layout, free_spot, overlaps
from src.shop import Item

ONLY_ONE = ("floor", "wall", "rug")  # 교실마다 하나만 놓인다
MAX_PLACED = {"furniture": 12}  # 8차(F87): 쉼터 바닥이 64×12칸으로 넓어져 8 → 12
MAX_ROOM_PETS = 8  # 한 화면에 그리는 동물 수 (교실·복도·매점 모두)
FULL_MSG = "하나를 넣어 두고 놓아 주세요."
NOT_ROOM_ITEM_MSG = "교실 상품이 아니에요."
CANNOT_CHANGE_MSG = "산 사람이나 담당자만 바꿀 수 있어요."
NOT_IN_ROOM_MSG = "이 교실에 없는 물건이에요."
NO_SPOT_MSG = "쉼터에 빈자리가 없어요. 다른 가구를 옮기거나 넣어 두세요."
MOVED_MEANWHILE_MSG = "그사이 다른 사람이 가구를 옮겼어요. 다시 불러올게요."
NOT_PLACED_FURNITURE_MSG = "놓여 있는 가구만 옮길 수 있어요."
_ORDER = {entry.id: index for index, entry in enumerate(shop.catalog())}  # 데이터 파일 순서


@dataclass(frozen=True)
class RoomOrder:
    project_id: int
    item_id: str
    variant: str | None


@dataclass(frozen=True)
class RoomChange:
    placed: bool | None
    variant: str | None


def to_put_away(placed: list[Item], entry: Item) -> list[str]:
    """entry 를 놓을 때 함께 넣어 둘 상품 id. 가구 수가 넘으면 ValidationError."""
    others = [other for other in placed if other.slot == entry.slot and other.id != entry.id]
    if entry.slot in ONLY_ONE:
        return [other.id for other in others]
    limit = MAX_PLACED.get(entry.slot)
    if limit is not None and len(others) >= limit:
        raise ValidationError(FULL_MSG)
    return []


def _room_entry(item_id: str) -> Item:
    entry = shop.item(item_id)
    if entry.slot not in shop.ROOM_SLOTS:
        raise ValidationError(NOT_ROOM_ITEM_MSG)
    return entry


_ALL_ROWS_SQL = "SELECT * FROM room_items WHERE project_id = ?"
_PLACED_ROWS_SQL = "SELECT * FROM room_items WHERE project_id = ? AND placed = 1"


def _rows(conn: sqlite3.Connection, project_id: int, *, placed_only: bool) -> list[sqlite3.Row]:
    """그 교실 물건 줄, 데이터 파일 순서. 데이터 파일에서 빠진 상품은 화면에 그릴 수 없어 뺀다."""
    sql = _PLACED_ROWS_SQL if placed_only else _ALL_ROWS_SQL
    rows = [row for row in conn.execute(sql, (project_id,)) if row["item_id"] in _ORDER]
    return sorted(rows, key=lambda row: _ORDER[row["item_id"]])


def _row(conn: sqlite3.Connection, project_id: int, item_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM room_items WHERE project_id = ? AND item_id = ?", (project_id, item_id)
    ).fetchone()


def _set_placed(
    conn: sqlite3.Connection, project_id: int, item_ids: list[str], placed: bool
) -> None:
    conn.executemany(
        "UPDATE room_items SET placed = ? WHERE project_id = ? AND item_id = ?",
        [(int(placed), project_id, item_id) for item_id in item_ids],
    )


def _make_room_for(conn: sqlite3.Connection, project_id: int, entry: Item) -> None:
    """entry 를 놓을 자리를 만든다: 같은 바닥재·벽지·러그 칸은 넣어 두고, 수가 넘으면 400."""
    placed = [shop.item(row["item_id"]) for row in _rows(conn, project_id, placed_only=True)]
    _set_placed(conn, project_id, to_put_away(placed, entry), placed=False)


def _box(row: sqlite3.Row) -> Box:
    width, depth = shop.item(row["item_id"]).size
    return Box(row["pos_x"], row["pos_y"], width, depth)


def _furniture_boxes(conn: sqlite3.Connection, project_id: int) -> dict[str, Box]:
    """놓인 가구 중 자리가 있는 것: 상품 id → 칸 묶음."""
    return {
        row["item_id"]: _box(row)
        for row in _rows(conn, project_id, placed_only=True)
        if row["pos_x"] is not None and shop.item(row["item_id"]).size
    }


def _spot_for(conn: sqlite3.Connection, project_id: int, entry: Item) -> tuple[int, int] | None:
    """가구를 놓을 빈자리 (8차 F87). 가구가 아니면 None."""
    if entry.size is None:
        return None
    boxes = _furniture_boxes(conn, project_id)
    taken = [box for item_id, box in boxes.items() if item_id != entry.id]
    return free_spot(taken, entry.size)


def _set_spot(
    conn: sqlite3.Connection, project_id: int, item_id: str, spot: tuple[int, int] | None
) -> None:
    conn.execute(
        "UPDATE room_items SET pos_x = ?, pos_y = ? WHERE project_id = ? AND item_id = ?",
        (*(spot or (None, None)), project_id, item_id),
    )


def fill_positions(conn: sqlite3.Connection) -> None:
    """판 15(8차 F87): 자리 없이 놓인 가구에 데이터 파일 순서로 빈자리를 준다.

    자리가 없으면 넣어 둔다.
    """
    projects = conn.execute("SELECT DISTINCT project_id FROM room_items").fetchall()
    for project in projects:
        project_id = project["project_id"]
        for row in _rows(conn, project_id, placed_only=True):
            entry = shop.item(row["item_id"])
            if entry.size is None or row["pos_x"] is not None:
                continue
            spot = _spot_for(conn, project_id, entry)
            _set_spot(conn, project_id, entry.id, spot)
            if spot is None:
                _set_placed(conn, project_id, [entry.id], placed=False)


def buy_for_room(
    conn: sqlite3.Connection, user_id: int, order: RoomOrder, day: date, now: datetime
) -> dict:
    """교실 하나를 골라 교실 상품을 산다. 사면 바로 놓이고, 가구 수가 넘으면 넣어 둔 채로."""
    with transaction(conn):
        require_participant(conn, user_id, order.project_id)
        entry = _room_entry(order.item_id)
        variant = shop.check_variant(entry, order.variant)
        if _row(conn, order.project_id, entry.id):
            raise Conflict("이 교실에 이미 있어요.")
        paid = shop.charge(conn, user_id, entry, day, now)
        try:
            _make_room_for(conn, order.project_id, entry)
            spot = _spot_for(conn, order.project_id, entry)
            placed = entry.size is None or spot is not None  # 가구는 빈자리가 있어야 놓인다
        except ValidationError:
            spot, placed = None, False
        spot = spot if placed else None
        conn.execute(
            "INSERT INTO room_items (project_id, item_id, variant, bought_by, price_paid,"
            " bought_at, placed, pos_x, pos_y) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                order.project_id,
                entry.id,
                variant,
                user_id,
                paid,
                iso(now),
                int(placed),
                *(spot or (None, None)),
            ),
        )
        bump_version(conn, order.project_id)
    return {
        "coins": coins.coins_of(conn, user_id),
        "item_id": entry.id,
        "paid": paid,
        "project_id": order.project_id,
        "placed": placed,
    }


def _item_json(conn: sqlite3.Connection, row: sqlite3.Row, viewer_id: int, manager: bool) -> dict:
    entry = shop.item(row["item_id"])
    buyer = conn.execute(
        "SELECT display_name FROM users WHERE id = ?", (row["bought_by"],)
    ).fetchone()
    return {
        "item_id": entry.id,
        "slot": entry.slot,
        "label": entry.label,
        "season": entry.season,
        "variant": row["variant"],
        "variants": shop.variants_json(entry),
        "placed": bool(row["placed"]),
        "bought_by": {"id": row["bought_by"], "name": buyer["display_name"] if buyer else ""},
        "bought_at": row["bought_at"],
        "can_manage": manager or row["bought_by"] == viewer_id,
    }


def room_items(conn: sqlite3.Connection, viewer_id: int, project_id: int) -> dict:
    """교실 꾸미기 창: 그 교실 물건 모두(넣어 둔 것 포함)와 내가 바꿀 수 있는지."""
    require_member(conn, viewer_id, project_id)
    manager = can_manage(conn, viewer_id, project_id)
    rows = _rows(conn, project_id, placed_only=False)
    return {
        "can_buy": is_participant(conn, viewer_id, project_id),
        "items": [_item_json(conn, row, viewer_id, manager) for row in rows],
    }


def set_item(
    conn: sqlite3.Connection, actor_id: int, project_id: int, item_id: str, change: RoomChange
) -> dict:
    """넣어 두기·꺼내 놓기·털색 바꾸기. 산 사람이나 담당자·관리자만."""
    if change.placed is None and change.variant is None:
        raise ValidationError("바꿀 것이 없어요.")
    with transaction(conn):
        require_member(conn, actor_id, project_id)
        row = _row(conn, project_id, item_id)
        if row is None or item_id not in _ORDER:
            raise NotFound(NOT_IN_ROOM_MSG)
        manager = can_manage(conn, actor_id, project_id)
        if not manager and row["bought_by"] != actor_id:
            raise PermissionDenied(CANNOT_CHANGE_MSG)
        entry = shop.item(item_id)
        if change.variant is not None:
            conn.execute(
                "UPDATE room_items SET variant = ? WHERE project_id = ? AND item_id = ?",
                (shop.check_variant(entry, change.variant), project_id, item_id),
            )
        if change.placed and not row["placed"]:
            _place(conn, project_id, entry)
        if change.placed is False:
            _set_spot(conn, project_id, item_id, None)
        if change.placed is not None:
            _set_placed(conn, project_id, [item_id], placed=change.placed)
        bump_version(conn, project_id)
        return _item_json(conn, _row(conn, project_id, item_id), actor_id, manager)


def _place(conn: sqlite3.Connection, project_id: int, entry: Item) -> None:
    """꺼내 놓기: 같은 칸 바닥재 등은 넣어 두고, 가구면 빈자리를 정한다(없으면 400)."""
    _make_room_for(conn, project_id, entry)
    if entry.size is None:
        return
    spot = _spot_for(conn, project_id, entry)
    if spot is None:
        raise ValidationError(NO_SPOT_MSG)
    _set_spot(conn, project_id, entry.id, spot)


def _decor_json(row: sqlite3.Row) -> dict:
    entry = shop.item(row["item_id"])
    piece = {"item_id": entry.id, "slot": entry.slot, "variant": row["variant"]}
    if entry.size and row["pos_x"] is not None:
        box = _box(row)
        piece.update(x=box.x, y=box.y, w=box.w, d=box.d)
    return piece


def decor_of(conn: sqlite3.Connection, project_id: int) -> list[dict]:
    """보드 응답의 놓인 것: [{item_id, slot, variant, (가구면) x, y, w, d}], 데이터 파일 순서."""
    return [_decor_json(row) for row in _rows(conn, project_id, placed_only=True)]


def _check_moves(moves: list[tuple[str, int, int]]) -> None:
    if not moves:
        raise ValidationError("옮긴 가구가 없어요.")
    if len({item_id for item_id, _, _ in moves}) != len(moves):
        raise ValidationError("같은 가구를 두 번 옮겼어요.")


def move_furniture(
    conn: sqlite3.Connection, actor_id: int, project_id: int, moves: list[tuple[str, int, int]]
) -> list[dict]:
    """쉼터 가구 옮기기(8차 F87): 교실 참여자 누구나, 옮긴 것을 한 번에. 바뀐 decor 를 돌려준다."""
    _check_moves(moves)
    with transaction(conn):
        require_participant(conn, actor_id, project_id)
        boxes = _furniture_boxes(conn, project_id)
        moved: dict[str, Box] = {}
        for item_id, x, y in moves:
            if _row(conn, project_id, item_id) is None or item_id not in _ORDER:
                raise NotFound(NOT_IN_ROOM_MSG)
            if item_id not in boxes:
                raise ValidationError(NOT_PLACED_FURNITURE_MSG)
            moved[item_id] = Box(x, y, boxes[item_id].w, boxes[item_id].d)
        check_layout({shop.item(item_id).label: box for item_id, box in moved.items()})
        staying = [box for item_id, box in boxes.items() if item_id not in moved]
        if any(overlaps(box, other) for box in moved.values() for other in staying):
            raise Conflict(MOVED_MEANWHILE_MSG)
        for item_id, box in moved.items():
            _set_spot(conn, project_id, item_id, (box.x, box.y))
        bump_version(conn, project_id)
        return decor_of(conn, project_id)


def _my_rooms(conn: sqlite3.Connection, user_id: int) -> list[sqlite3.Row]:
    """내가 승인된 참여자인 교실 (id, name), id 순."""
    return conn.execute(
        "SELECT p.id, p.name FROM projects p JOIN memberships m ON m.project_id = p.id"
        " WHERE m.user_id = ? AND m.status = 'approved' ORDER BY p.id",
        (user_id,),
    ).fetchall()


def shelf_rooms(conn: sqlite3.Connection, user_id: int) -> dict:
    """매점용: 내가 참여한 교실과, 교실 상품마다 그것이 있는 내 교실 id."""
    rooms = _my_rooms(conn, user_id)
    in_rooms: dict[str, list[int]] = {}
    for row in conn.execute(
        "SELECT r.item_id, r.project_id FROM room_items r JOIN memberships m"
        " ON m.project_id = r.project_id WHERE m.user_id = ? AND m.status = 'approved'"
        " ORDER BY r.project_id",
        (user_id,),
    ):
        in_rooms.setdefault(row["item_id"], []).append(row["project_id"])
    return {
        "rooms": [{"id": row["id"], "name": row["name"]} for row in rooms],
        "in_rooms": in_rooms,
    }


def my_room_items(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    """내 캐릭터 '교실' 탭(6차 F71): 내가 참여한 교실마다 내가 산 물건(넣어 둔 것 포함).

    [{project_id, project_name, items: [room_items 의 한 줄 모양]}].
    교실은 id 순, 물건은 데이터 파일 순.
    물건이 없는 교실과 내가 나간 교실은 빠진다.
    """
    rooms = _my_rooms(conn, user_id)
    result = []
    for project in rooms:
        mine = [
            row
            for row in _rows(conn, project["id"], placed_only=False)
            if row["bought_by"] == user_id
        ]
        if mine:
            manager = can_manage(conn, user_id, project["id"])
            items = [_item_json(conn, row, user_id, manager) for row in mine]
            result.append(
                {"project_id": project["id"], "project_name": project["name"], "items": items}
            )
    return result


def round_robin(groups: list[list[dict]], limit: int = MAX_ROOM_PETS) -> list[dict]:
    """사람마다 줄 세운 동물에서 돌아가며 하나씩 골라 limit 마리까지.

    한 사람의 동물이 화면을 다 차지하지 않게 한다.
    """
    chosen: list[dict] = []
    depth = 0
    while len(chosen) < limit and any(depth < len(group) for group in groups):
        for group in groups:
            if depth < len(group) and len(chosen) < limit:
                chosen.append(group[depth])
        depth += 1
    return chosen


def pets_in_room(conn: sqlite3.Connection, project_id: int) -> list[dict]:
    """보드 응답의 동물: 승인된 참여자들이 데려온 동물 [{owner_id, item_id, variant}], 8마리까지."""
    members = conn.execute(
        "SELECT m.user_id FROM memberships m JOIN users u ON u.id = m.user_id"
        " WHERE m.project_id = ? AND m.status = 'approved' AND u.is_active = 1"
        " ORDER BY m.requested_at, m.user_id",
        (project_id,),
    ).fetchall()
    groups = [
        [{"owner_id": row["user_id"], **pet} for pet in shop.my_pets(conn, row["user_id"])]
        for row in members
    ]
    return round_robin(groups)
