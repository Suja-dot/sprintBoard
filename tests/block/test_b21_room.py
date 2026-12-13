"""B21 room 블록 시험: 교실 상품 사기·넣어 두기·놓인 것 (실제 DB, projects·shop·coins 그대로)."""

from datetime import date, datetime, timezone

import pytest

from src import coins, room_spots, shop
from src import room as room_block
from src.errors import Conflict, NotFound, PermissionDenied, ValidationError
from src.projects import create_project, delete_project, get_project, remove_member
from src.room import RoomChange, RoomOrder
from tests.conftest import add_member, give_coins, make_user

SUMMER_DAY = date(2026, 6, 1)
CHRISTMAS_DAY = date(2026, 12, 24)
NOW = datetime(2026, 6, 1, 3, tzinfo=timezone.utc)
PLENTY = 2000


def _buy(conn, user, project, item_id, variant=None):
    return _buy_on(conn, user, RoomOrder(project["id"], item_id, variant), SUMMER_DAY)


def _buy_on(conn, user, order, day):
    return room_block.buy_for_room(conn, user.id, order, day, NOW)


def _version(conn, project):
    return get_project(conn, project["id"])["board_version"]


@pytest.fixture
def rich(conn, people):
    for user in people.values():
        give_coins(conn, user.id, PLENTY)
    return people


def test_participant_buys_once_and_it_is_placed(conn, rich, room):
    before = _version(conn, room)
    result = _buy(conn, rich["member"], room, "sofa")
    assert result["placed"] is True and result["project_id"] == room["id"]
    assert result["coins"] == PLENTY - result["paid"] == coins.coins_of(conn, rich["member"].id)
    spent = conn.execute("SELECT amount, item_id FROM coin_ledger WHERE reason = 'purchase'")
    assert [tuple(row) for row in spent] == [(-result["paid"], "sofa")]
    assert room_block.decor_of(conn, room["id"]) == [
        {"item_id": "sofa", "slot": "furniture", "variant": None, "x": 0, "y": 0, "w": 7, "d": 3}
        | {"facing": "front"}
    ]
    assert _version(conn, room) == before + 1
    assert shop.owned_items(conn, rich["member"].id) == set()  # 내 것이 아니라 교실 것


def test_outsider_and_non_participant_admin_cannot_buy(conn, rich, room):
    for user in (rich["outsider"], rich["admin"]):
        with pytest.raises(PermissionDenied):
            _buy(conn, user, room, "sofa")
        assert coins.coins_of(conn, user.id) == PLENTY


def test_same_room_twice_is_conflict_other_room_is_fine(conn, rich, room):
    _buy(conn, rich["member"], room, "sofa")
    with pytest.raises(Conflict):
        _buy(conn, rich["owner"], room, "sofa")
    assert coins.coins_of(conn, rich["owner"].id) == PLENTY
    other = create_project(conn, rich["admin"].id, "옆반", (rich["owner"].id,))
    assert _buy(conn, rich["owner"], other, "sofa")["placed"] is True


def test_variant_is_checked_before_paying(conn, rich, room):
    with pytest.raises(ValidationError, match="털색"):
        _buy(conn, rich["member"], room, "sofa", "cheese")
    for not_room in ("hoodie", "cat"):  # 애완동물은 4차(F54)부터 사람 것
        with pytest.raises(ValidationError, match="교실 상품이 아니"):
            _buy(conn, rich["member"], room, not_room, "black" if not_room == "cat" else None)
    assert coins.coins_of(conn, rich["member"].id) == PLENTY


def test_not_enough_coins_buys_nothing(conn, people, room):
    give_coins(conn, people["member"].id, 1)
    with pytest.raises(ValidationError, match="더 필요"):
        _buy(conn, people["member"], room, "pantry")
    assert room_block.room_items(conn, people["member"].id, room["id"])["items"] == []


def test_new_floor_puts_the_old_one_away(conn, rich, room):
    _buy(conn, rich["member"], room, "floor_wood")
    _buy(conn, rich["member"], room, "wall_brick")
    _buy(conn, rich["owner"], room, "floor_marble")
    placed = {entry["item_id"] for entry in room_block.decor_of(conn, room["id"])}
    assert placed == {"floor_marble", "wall_brick"}


def test_thirteenth_furniture_arrives_stored_and_cannot_be_taken_out(conn, rich, room):
    # 8차(F87): 쉼터 바닥이 넓어져 12개까지
    furniture = [e.id for e in shop.on_shelf(SUMMER_DAY) if e.slot == "furniture"]
    results = [_buy(conn, rich["member"], room, item_id) for item_id in furniture[:13]]
    assert [result["placed"] for result in results] == [True] * 12 + [False]
    with pytest.raises(ValidationError, match="넣어 두고"):
        room_block.set_item(
            conn, rich["member"].id, room["id"], furniture[12], RoomChange(True, None)
        )
    room_block.set_item(conn, rich["member"].id, room["id"], furniture[0], RoomChange(False, None))
    room_block.set_item(conn, rich["member"].id, room["id"], furniture[12], RoomChange(True, None))
    placed = [entry["item_id"] for entry in room_block.decor_of(conn, room["id"])]
    assert len(placed) == 12 and furniture[0] not in placed and furniture[12] in placed


def test_only_buyer_owner_and_admin_change_items(conn, rich, room):
    other = make_user(conn, "member2", "참여2")
    add_member(conn, rich["owner"].id, room["id"], other.id)
    _buy(conn, rich["member"], room, "sofa")
    with pytest.raises(PermissionDenied, match="산 사람이나 담당자"):
        room_block.set_item(conn, other.id, room["id"], "sofa", RoomChange(False, None))
    with pytest.raises(PermissionDenied):
        room_block.set_item(conn, rich["outsider"].id, room["id"], "sofa", RoomChange(False, None))
    before = _version(conn, room)
    changed = room_block.set_item(
        conn, rich["member"].id, room["id"], "sofa", RoomChange(False, None)
    )
    assert changed["placed"] is False
    room_block.set_item(conn, rich["owner"].id, room["id"], "sofa", RoomChange(True, None))
    room_block.set_item(conn, rich["owner"].id, room["id"], "sofa", RoomChange(False, None))
    assert _version(conn, room) == before + 3
    assert room_block.decor_of(conn, room["id"]) == []
    room_block.set_item(conn, rich["admin"].id, room["id"], "sofa", RoomChange(True, None))
    view = room_block.room_items(conn, other.id, room["id"])
    assert view["can_buy"] is True
    assert [
        (item["item_id"], item["can_manage"], item["bought_by"]["name"]) for item in view["items"]
    ] == [("sofa", False, "참여")]
    with pytest.raises(ValidationError, match="털색"):
        room_block.set_item(conn, rich["member"].id, room["id"], "sofa", RoomChange(None, "pink"))


def test_room_pets_are_its_members_pets(conn, rich, room):
    other = make_user(conn, "member2", "참여2")
    add_member(conn, rich["owner"].id, room["id"], other.id)
    give_coins(conn, other.id, PLENTY)
    for user, item_id, variant in (
        (rich["member"], "cat", "black"),
        (rich["member"], "dog", "white"),
        (other, "hamster", None),
        (rich["outsider"], "goldfish", None),  # 이 교실 사람이 아니다
    ):
        shop.buy(conn, user.id, shop.Order(item_id, variant), SUMMER_DAY, NOW)
    pets = room_block.pets_in_room(conn, room["id"])
    owners = {pet["owner_id"] for pet in pets}
    assert rich["outsider"].id not in owners
    assert sorted((pet["item_id"], pet["variant"]) for pet in pets) == [
        ("cat", "black"),
        ("dog", "white"),
        ("hamster", None),
    ]
    assert room_block.decor_of(conn, room["id"]) == []  # 교실 꾸미기에는 동물이 없다


def test_admin_sees_room_but_cannot_buy_there(conn, rich, room):
    _buy(conn, rich["member"], room, "tv")
    view = room_block.room_items(conn, rich["admin"].id, room["id"])
    assert view["can_buy"] is False and view["items"][0]["can_manage"] is True
    with pytest.raises(PermissionDenied):
        room_block.room_items(conn, rich["outsider"].id, room["id"])


def test_season_item_only_in_season_but_stays_usable_after(conn, rich, room):
    with pytest.raises(ValidationError, match="지금은"):
        _buy(conn, rich["member"], room, "xmas_tree")
    _buy_on(conn, rich["member"], RoomOrder(room["id"], "xmas_tree", None), CHRISTMAS_DAY)
    room_block.set_item(conn, rich["member"].id, room["id"], "xmas_tree", RoomChange(False, None))
    room_block.set_item(conn, rich["member"].id, room["id"], "xmas_tree", RoomChange(True, None))
    assert [entry["item_id"] for entry in room_block.decor_of(conn, room["id"])] == ["xmas_tree"]


def test_deleting_room_removes_its_items(conn, rich, room):
    _buy(conn, rich["member"], room, "sofa")
    delete_project(conn, rich["owner"].id, room["id"], room["name"])
    assert conn.execute("SELECT COUNT(*) FROM room_items").fetchone()[0] == 0
    assert coins.coins_of(conn, rich["member"].id) < PLENTY  # 코인은 돌려주지 않는다


def test_shelf_rooms_lists_only_my_rooms(conn, rich, room):
    other = create_project(conn, rich["admin"].id, "옆반", (rich["owner"].id,))
    _buy(conn, rich["owner"], other, "sofa")
    _buy(conn, rich["member"], room, "sofa")
    mine = room_block.shelf_rooms(conn, rich["member"].id)
    assert mine == {
        "rooms": [{"id": room["id"], "name": room["name"]}],
        "in_rooms": {"sofa": [room["id"]]},
    }
    owners = room_block.shelf_rooms(conn, rich["owner"].id)
    assert owners["in_rooms"] == {"sofa": [room["id"], other["id"]]}
    assert room_block.shelf_rooms(conn, rich["outsider"].id) == {"rooms": [], "in_rooms": {}}


def test_change_needs_something(conn, rich, room):
    _buy(conn, rich["member"], room, "sofa")
    with pytest.raises(ValidationError):
        room_block.set_item(conn, rich["member"].id, room["id"], "sofa", RoomChange(None, None))


def test_my_room_items_lists_only_what_i_bought_in_my_rooms(conn, rich, room):
    """6차 F71: 내가 산 것만(넣어 둔 것 포함), 교실별 묶음.

    남이 산 것·물건 없는 교실·나간 교실은 빠진다.
    """
    other = create_project(conn, rich["admin"].id, "옆반", (rich["owner"].id,))
    add_member(conn, rich["owner"].id, other["id"], rich["member"].id)
    _buy(conn, rich["member"], room, "sofa")
    _buy(conn, rich["member"], room, "tv")
    _buy(conn, rich["owner"], room, "bookshelf")
    room_block.set_item(conn, rich["member"].id, room["id"], "tv", RoomChange(False, None))
    mine = room_block.my_room_items(conn, rich["member"].id)
    assert [entry["project_id"] for entry in mine] == [room["id"]]  # 옆반엔 산 것 없음
    items = {item["item_id"]: item for item in mine[0]["items"]}
    assert set(items) == {"sofa", "tv"} and items["tv"]["placed"] is False
    assert all(item["bought_by"]["id"] == rich["member"].id for item in items.values())
    assert mine[0]["project_name"] == room["name"]
    remove_member(conn, rich["owner"].id, room["id"], rich["member"].id)
    assert room_block.my_room_items(conn, rich["member"].id) == []
    assert room_block.my_room_items(conn, rich["outsider"].id) == []


# --- 8차 2단계 (F87): 쉼터 바닥 자리 ----------------------------------------------------------
def _spots(conn, project):
    return {
        piece["item_id"]: (piece["x"], piece["y"])
        for piece in room_block.decor_of(conn, project["id"])
        if "x" in piece
    }


def _move(conn, user, project, *moves):
    return room_block.move_furniture(
        conn, user.id, project["id"], [room_block.Move(*move) for move in moves]
    )


def test_bought_furniture_gets_free_spots_and_stored_loses_it(conn, rich, room):
    for item_id in ("sofa", "tv", "floor_wood"):
        _buy(conn, rich["member"], room, item_id)
    assert _spots(conn, room) == {"sofa": (0, 0), "tv": (8, 0)}  # 한 칸 띄움, 바닥재는 자리 없음
    room_block.set_item(conn, rich["member"].id, room["id"], "sofa", RoomChange(False, None))
    row = conn.execute("SELECT pos_x, pos_y FROM room_items WHERE item_id = 'sofa'").fetchone()
    assert tuple(row) == (None, None)
    room_block.set_item(conn, rich["member"].id, room["id"], "sofa", RoomChange(True, None))
    assert _spots(conn, room)["sofa"] == (0, 0)


def test_no_free_spot_buys_stored_and_taking_out_is_400(conn, rich, room, monkeypatch):
    # 옮기기로 가구를 흩어 놓으면 12개가 안 돼도 한 칸 띄운 빈자리가 없을 수 있다
    # — 바닥이 꽉 찬 셈으로
    _buy(conn, rich["member"], room, "sofa")
    monkeypatch.setattr(room_spots, "free_spot", lambda taken, size: None)
    assert _buy(conn, rich["member"], room, "tv")["placed"] is False
    row = conn.execute("SELECT pos_x, pos_y FROM room_items WHERE item_id = 'tv'").fetchone()
    assert tuple(row) == (None, None)
    with pytest.raises(ValidationError, match="빈자리"):
        room_block.set_item(conn, rich["member"].id, room["id"], "tv", RoomChange(True, None))
    assert set(_spots(conn, room)) == {"sofa"}


def test_any_participant_moves_furniture_and_version_rises(conn, rich, room):
    other = make_user(conn, "member2", "참여2")
    add_member(conn, rich["owner"].id, room["id"], other.id)
    _buy(conn, rich["member"], room, "sofa")
    _buy(conn, rich["member"], room, "tv")
    before = _version(conn, room)
    decor = _move(conn, other, room, ("sofa", 20, 5), ("tv", 0, 9))
    assert {p["item_id"]: (p["x"], p["y"]) for p in decor} == {"sofa": (20, 5), "tv": (0, 9)}
    assert _version(conn, room) == before + 1
    with pytest.raises(PermissionDenied):
        _move(conn, rich["outsider"], room, ("sofa", 30, 5))


def test_moves_that_overlap_each_other_or_leave_the_floor_are_400(conn, rich, room):
    _buy(conn, rich["member"], room, "sofa")
    _buy(conn, rich["member"], room, "tv")
    with pytest.raises(ValidationError, match="겹쳐요"):
        _move(conn, rich["member"], room, ("sofa", 10, 0), ("tv", 12, 1))
    with pytest.raises(ValidationError, match="바닥 밖"):
        _move(conn, rich["member"], room, ("tv", 60, 0))
    with pytest.raises(ValidationError):
        _move(conn, rich["member"], room)
    with pytest.raises(ValidationError, match="두 번"):
        _move(conn, rich["member"], room, ("tv", 20, 0), ("tv", 30, 0))
    assert _spots(conn, room) == {"sofa": (0, 0), "tv": (8, 0)}  # 하나도 바뀌지 않음


def test_moving_onto_furniture_that_stayed_is_conflict(conn, rich, room):
    _buy(conn, rich["member"], room, "sofa")
    _buy(conn, rich["member"], room, "tv")
    with pytest.raises(Conflict, match="그사이"):
        _move(conn, rich["member"], room, ("tv", 2, 1))


def test_only_placed_furniture_in_this_room_can_move(conn, rich, room):
    _buy(conn, rich["member"], room, "sofa")
    _buy(conn, rich["member"], room, "floor_wood")
    room_block.set_item(conn, rich["member"].id, room["id"], "sofa", RoomChange(False, None))
    for item_id in ("sofa", "floor_wood"):
        with pytest.raises(ValidationError, match="놓여 있는 가구"):
            _move(conn, rich["member"], room, (item_id, 20, 0))
    with pytest.raises(NotFound):
        _move(conn, rich["member"], room, ("piano", 20, 0))


def _facings(conn, project):
    return {
        piece["item_id"]: (piece["facing"], piece["w"], piece["d"])
        for piece in room_block.decor_of(conn, project["id"])
        if "facing" in piece
    }


def test_turning_a_sofa_sideways_swaps_its_cells_and_keeps_without_facing(conn, rich, room):
    # 8차 3단계(F92): 오른쪽 보기는 7×3 → 3×7, facing 없이 옮기면 방향 그대로
    _buy(conn, rich["member"], room, "sofa")
    _move(conn, rich["member"], room, ("sofa", 20, 2, "right"))
    assert _facings(conn, room) == {"sofa": ("right", 3, 7)}
    _move(conn, rich["member"], room, ("sofa", 30, 2))
    assert _facings(conn, room) == {"sofa": ("right", 3, 7)}
    assert _spots(conn, room) == {"sofa": (30, 2)}
    _move(conn, rich["member"], room, ("sofa", 30, 2, "left"))
    assert _facings(conn, room) == {"sofa": ("left", 3, 7)}


def test_only_side_furniture_turns_and_facing_must_be_known(conn, rich, room):
    _buy(conn, rich["member"], room, "sofa")
    _buy(conn, rich["member"], room, "bookshelf")
    with pytest.raises(ValidationError, match="돌릴 수 없어요"):
        _move(conn, rich["member"], room, ("bookshelf", 30, 0, "right"))
    with pytest.raises(ValidationError, match="앞·오른쪽·왼쪽"):
        _move(conn, rich["member"], room, ("sofa", 30, 0, "back"))
    assert set(_facings(conn, room).values()) == {("front", 7, 3), ("front", 5, 2)}


def test_turned_size_is_checked_against_floor_and_other_furniture(conn, rich, room):
    _buy(conn, rich["member"], room, "sofa")
    _buy(conn, rich["member"], room, "tv")  # (8, 0) 5×2
    with pytest.raises(ValidationError, match="바닥 밖"):
        _move(conn, rich["member"], room, ("sofa", 0, 6, "right"))  # 깊이 7 → 13줄째까지
    with pytest.raises(Conflict, match="그사이"):
        _move(conn, rich["member"], room, ("sofa", 6, 0, "right"))  # 6~8칸이 TV 와 겹침
    assert _facings(conn, room)["sofa"] == ("front", 7, 3)


def test_putting_away_faces_front_again(conn, rich, room):
    _buy(conn, rich["member"], room, "sofa")
    _move(conn, rich["member"], room, ("sofa", 20, 2, "right"))
    room_block.set_item(conn, rich["member"].id, room["id"], "sofa", RoomChange(False, None))
    assert conn.execute("SELECT facing FROM room_items WHERE item_id = 'sofa'").fetchone()[0] == (
        "front"
    )
    room_block.set_item(conn, rich["member"].id, room["id"], "sofa", RoomChange(True, None))
    assert _facings(conn, room) == {"sofa": ("front", 7, 3)}
    assert _spots(conn, room) == {"sofa": (0, 0)}
