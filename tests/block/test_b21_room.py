"""B21 room 블록 시험: 교실 상품 사기·넣어 두기·놓인 것 (실제 DB, projects·shop·coins 그대로)."""

from datetime import date, datetime, timezone

import pytest

from src import coins, shop
from src import room as room_block
from src.errors import Conflict, PermissionDenied, ValidationError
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
        {"item_id": "sofa", "slot": "furniture", "variant": None}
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


def test_ninth_furniture_arrives_stored_and_cannot_be_taken_out(conn, rich, room):
    furniture = [e.id for e in shop.on_shelf(SUMMER_DAY) if e.slot == "furniture"]
    results = [_buy(conn, rich["member"], room, item_id) for item_id in furniture[:9]]
    assert [result["placed"] for result in results] == [True] * 8 + [False]
    with pytest.raises(ValidationError, match="넣어 두고"):
        room_block.set_item(
            conn, rich["member"].id, room["id"], furniture[8], RoomChange(True, None)
        )
    room_block.set_item(conn, rich["member"].id, room["id"], furniture[0], RoomChange(False, None))
    room_block.set_item(conn, rich["member"].id, room["id"], furniture[8], RoomChange(True, None))
    placed = [entry["item_id"] for entry in room_block.decor_of(conn, room["id"])]
    assert len(placed) == 8 and furniture[0] not in placed and furniture[8] in placed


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
