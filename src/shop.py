"""B20 shop: 상품·시즌 목록, 그날 진열·할인, 사기, 가진 것 (2026-12-10 2단계, F35·F36·F39).

상품과 시즌은 데이터 파일(`src/data/*.json`)에 있고 그림은 화면(B10)이 상품 id 로 찾는다.
할인은 날짜를 씨앗으로 한 순수 계산이라 따로 저장하지 않아도 그날은 모두에게 같다.
"""

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from src import coins
from src.db import iso, transaction
from src.errors import Conflict, NotFound, ValidationError

DATA_DIR = Path(__file__).with_name("data")
ITEMS_FILE = DATA_DIR / "shop_items.json"
SEASONS_FILE = DATA_DIR / "seasons.json"
WEAR_SLOTS = ("outfit", "hat", "effect", "trail")
DESK_SLOTS = ("desk_color", "monitor", "figure", "drink", "food", "deco", "lamp", "topper", "side")
# 4차(F54): 애완동물은 내 것 — 캐릭터 치장처럼 사고, 내가 가는 교실·복도·매점에 따라온다
PET_SLOTS = ("pet",)
# 3단계(F40): 교실 공용 치장. 사는 법·가짐은 B21 room 이 맡는다
ROOM_SLOTS = ("furniture", "floor", "wall", "rug")
VARIANT_SLOTS = ("pet",)  # 털색(variants)을 고르는 칸
FURNITURE_SLOT = "furniture"  # 쉼터 바닥에 자리를 차지하는 칸 (8차 F87)
SIZE_PARTS = 2
SLOTS = WEAR_SLOTS + DESK_SLOTS + PET_SLOTS + ROOM_SLOTS
ROOM_ONLY_MSG = "교실 상품은 교실을 골라 사요."
NOT_OWNED_MSG = "아직 가지고 있지 않아요."
SALE_PERCENTS = (20, 30, 40)
MIN_SALES = 2  # 하루 할인 상품 수는 진열대 칸마다 MIN_SALES~MAX_SALES (9차 F95)
MAX_SALES = 3
# 할인을 고르는 묶음 = 매점 진열대 칸 (shop.js SHELF_TABS 와 같은 묶음, 9차 F95)
SALE_GROUPS = (
    ("outfit", ("outfit",)),
    ("hat", ("hat",)),
    ("effect", ("effect",)),
    ("trail", ("trail",)),
    ("desk", DESK_SLOTS),
    ("pet", PET_SLOTS),
    ("room", ROOM_SLOTS),
)
if sorted(slot for _, slots in SALE_GROUPS for slot in slots) != sorted(SLOTS):
    raise SystemExit("SALE_GROUPS 가 모든 상품 칸을 한 번씩 덮지 않아요.")
PERCENT_WHOLE = 100
LEAP_YEAR = 2000  # 월일만 검사할 때 2월 29일도 받으려고 윤년으로


@dataclass(frozen=True)
class Item:
    id: str
    slot: str
    label: str
    price: int
    season: str | None
    variants: tuple[tuple[str, str], ...] = ()  # (id, 이름) — 고양이·강아지 털색
    size: tuple[int, int] | None = None  # 8차 F87: 가구가 쉼터 바닥에서 차지하는 칸 (너비, 깊이)
    sides: bool = False  # 8차 F92: 옆모습 그림이 있어 돌릴 수 있는 가구


@dataclass(frozen=True)
class Order:
    """사기 주문: 상품과 (동물이면) 털색."""

    item_id: str
    variant: str | None = None


@dataclass(frozen=True)
class Season:
    id: str
    label: str
    start: tuple[int, int]  # (월, 일)
    end: tuple[int, int]


def _month_day(text: object, where: str) -> tuple[int, int]:
    parts = str(text).split("-")
    try:
        month, day = (int(part) for part in parts)  # 두 조각이 아니면 ValueError
        date(LEAP_YEAR, month, day)
    except ValueError as err:
        raise SystemExit(f"{where}: 날짜는 MM-DD 여야 해요 ({text!r})") from err
    return month, day


def _parse_seasons(raw: object) -> tuple[Season, ...]:
    """seasons.json 내용을 검사해 Season 목록으로. 틀리면 SystemExit(시작할 때 알린다)."""
    if not isinstance(raw, list):
        raise SystemExit("seasons.json 은 목록이어야 해요.")
    seasons = []
    for index, entry in enumerate(raw):
        where = f"seasons.json {index + 1}번째"
        if not isinstance(entry, dict) or not entry.get("id") or not entry.get("label"):
            raise SystemExit(f"{where}: id·label 이 필요해요.")
        start = _month_day(entry.get("start"), where)
        end = _month_day(entry.get("end"), where)
        seasons.append(Season(str(entry["id"]), str(entry["label"]), start, end))
    if len({season.id for season in seasons}) != len(seasons):
        raise SystemExit("seasons.json: 겹치는 id 가 있어요.")
    return tuple(seasons)


def _parse_variants(entry: dict, where: str) -> tuple[tuple[str, str], ...]:
    raw = entry.get("variants")
    if raw is None:
        return ()
    if entry.get("slot") not in VARIANT_SLOTS:
        raise SystemExit(f"{where}: 털색(variants)은 {', '.join(VARIANT_SLOTS)} 칸에만 둬요.")
    if not isinstance(raw, list) or not raw:
        raise SystemExit(f"{where}: variants 는 비어 있지 않은 목록이어야 해요.")
    pairs = []
    for choice in raw:
        if not isinstance(choice, dict) or not choice.get("id") or not choice.get("label"):
            raise SystemExit(f"{where}: variants 마다 id·label 이 필요해요.")
        pairs.append((str(choice["id"]), str(choice["label"])))
    if len({choice_id for choice_id, _ in pairs}) != len(pairs):
        raise SystemExit(f"{where}: 겹치는 털색 id 가 있어요.")
    return tuple(pairs)


def _parse_size(entry: dict, where: str) -> tuple[int, int] | None:
    """가구는 size [너비, 깊이] (1 이상 정수 둘)가 꼭 있고, 다른 칸에는 두지 않는다."""
    raw = entry.get("size")
    if entry.get("slot") != FURNITURE_SLOT:
        if raw is not None:
            raise SystemExit(f"{where}: size 는 가구에만 둬요.")
        return None
    valid = (
        isinstance(raw, list)
        and len(raw) == SIZE_PARTS
        and all(isinstance(part, int) and not isinstance(part, bool) and part >= 1 for part in raw)
    )
    if not valid:
        raise SystemExit(f"{where}: 가구에는 size [너비, 깊이] (1 이상 정수 둘)가 필요해요.")
    return raw[0], raw[1]


def _parse_sides(entry: dict, where: str) -> bool:
    """sides: true 는 옆모습 그림이 있는 가구에만 둔다."""
    sides = entry.get("sides", False)
    if not isinstance(sides, bool):
        raise SystemExit(f"{where}: sides 는 true·false 여야 해요.")
    if sides and entry.get("slot") != FURNITURE_SLOT:
        raise SystemExit(f"{where}: sides 는 가구에만 둬요.")
    return sides


def _parse_item(entry: object, where: str, season_ids: set[str]) -> Item:
    if not isinstance(entry, dict) or not entry.get("id") or not entry.get("label"):
        raise SystemExit(f"{where}: id·label 이 필요해요.")
    if entry.get("slot") not in SLOTS:
        raise SystemExit(f"{where}: 없는 칸이에요 ({entry.get('slot')!r}).")
    price = entry.get("price")
    if not isinstance(price, int) or isinstance(price, bool) or price < 0:
        raise SystemExit(f"{where}: 가격은 0 이상 정수여야 해요.")
    season = entry.get("season")
    if season is not None and season not in season_ids:
        raise SystemExit(f"{where}: seasons.json 에 없는 시즌이에요 ({season!r}).")
    variants = _parse_variants(entry, where)
    size = _parse_size(entry, where)
    sides = _parse_sides(entry, where)
    return Item(
        str(entry["id"]), entry["slot"], str(entry["label"]), price, season, variants, size, sides
    )


def _parse_items(raw: object, seasons: tuple[Season, ...]) -> tuple[Item, ...]:
    """shop_items.json 내용을 검사해 Item 목록으로. 틀리면 SystemExit."""
    if not isinstance(raw, list):
        raise SystemExit("shop_items.json 은 목록이어야 해요.")
    season_ids = {season.id for season in seasons}
    items = tuple(
        _parse_item(entry, f"shop_items.json {index + 1}번째", season_ids)
        for index, entry in enumerate(raw)
    )
    if len({entry.id for entry in items}) != len(items):
        raise SystemExit("shop_items.json: 겹치는 id 가 있어요.")
    return items


def _read_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise SystemExit(f"{path.name} 을 읽을 수 없어요: {err}") from err


SEASONS = _parse_seasons(_read_json(SEASONS_FILE))
ITEMS = _parse_items(_read_json(ITEMS_FILE), SEASONS)
_BY_ID = {entry.id: entry for entry in ITEMS}


def catalog() -> tuple[Item, ...]:
    return ITEMS


def item(item_id: str) -> Item:
    found = _BY_ID.get(item_id)
    if found is None:
        raise NotFound("없는 상품이에요.")
    return found


def _in_season(season: Season, day: date) -> bool:
    today = (day.month, day.day)
    if season.start <= season.end:
        return season.start <= today <= season.end
    return today >= season.start or today <= season.end  # 해를 넘는 기간 (예: 12-20~01-05)


def seasons_on(day: date, seasons: tuple[Season, ...] = SEASONS) -> tuple[Season, ...]:
    """그날 걸린 시즌 모두 (10차: 12-26~12-31 은 크리스마스와 신년맞이가 겹친다)."""
    return tuple(season for season in seasons if _in_season(season, day))


def season_on(day: date, seasons: tuple[Season, ...] = SEASONS) -> Season | None:
    """장식에 쓰는 그날의 한 시즌 (겹치면 seasons.json 의 앞 시즌)."""
    return next(iter(seasons_on(day, seasons)), None)


def on_shelf(day: date, items: tuple[Item, ...] = ITEMS) -> tuple[Item, ...]:
    """그날 진열된 상품: 시즌이 없는 것 + 그날 걸린 시즌 중 하나의 것."""
    current = {season.id for season in seasons_on(day)}
    return tuple(entry for entry in items if entry.season is None or entry.season in current)


def _digest(*parts: str) -> bytes:
    return hashlib.sha256("|".join(parts).encode("utf-8")).digest()


def daily_sales(day: date, items: tuple[Item, ...] = ITEMS) -> dict[str, int]:
    """그날 할인: {상품 id: %}. 진열대 칸마다 유료 진열 상품 중 2~3개(그보다 적으면 있는 만큼),
    날짜를 씨앗으로 해 모두에게 같다."""
    seed = day.isoformat()
    paid = [entry for entry in on_shelf(day, items) if entry.price > 0]
    sales = {}
    for group, slots in SALE_GROUPS:
        members = [entry for entry in paid if entry.slot in slots]
        ranked = sorted(members, key=lambda entry: _digest(seed, group, entry.id))
        count = MIN_SALES + _digest(seed, group)[0] % (MAX_SALES - MIN_SALES + 1)
        for entry in ranked[:count]:
            percent_byte = _digest(seed, entry.id, "percent")[0]
            sales[entry.id] = SALE_PERCENTS[percent_byte % len(SALE_PERCENTS)]
    return sales


def sale_price(price: int, percent: int) -> int:
    return max(1, price * (PERCENT_WHOLE - percent) // PERCENT_WHOLE)


def _price_on(entry: Item, day: date) -> int:
    percent = daily_sales(day).get(entry.id)
    return sale_price(entry.price, percent) if percent else entry.price


def owned_items(conn: sqlite3.Connection, user_id: int) -> set[str]:
    rows = conn.execute("SELECT item_id FROM inventory WHERE user_id = ?", (user_id,))
    return {row["item_id"] for row in rows}


def _item_view(entry: Item, sales: dict[str, int], owned: set[str]) -> dict:
    percent = sales.get(entry.id)
    return {
        "id": entry.id,
        "slot": entry.slot,
        "label": entry.label,
        "price": entry.price,
        "sale_percent": percent,
        "sale_price": sale_price(entry.price, percent) if percent else None,
        "season": entry.season,
        "owned": entry.id in owned,
        "variants": variants_json(entry),
    }


def variants_json(entry: Item) -> list[dict]:
    """털색 고르기 목록 (진열대·교실 물건 응답이 같이 쓴다)."""
    return [{"id": choice_id, "label": label} for choice_id, label in entry.variants]


def _season_view(day: date) -> dict | None:
    season = season_on(day)
    return {"id": season.id, "label": season.label} if season else None


def shelf(conn: sqlite3.Connection, user_id: int, day: date) -> dict:
    """매점 진열대: 내 코인, 그날 시즌·할인, 진열 상품(가짐 표시)."""
    sales = daily_sales(day)
    owned = owned_items(conn, user_id)
    return {
        "coins": coins.coins_of(conn, user_id),
        "season": _season_view(day),
        "sales": sales,
        "items": [_item_view(entry, sales, owned) for entry in on_shelf(day)],
    }


def _require_on_shelf(entry: Item, day: date) -> None:
    if entry not in on_shelf(day):
        raise ValidationError("지금은 살 수 없는 상품이에요.")


def charge(conn: sqlite3.Connection, user_id: int, entry: Item, day: date, now: datetime) -> int:
    """그날 값만큼 코인을 뺀다. 부르는 쪽 트랜잭션 안에서 진열·잔액을 확인하고 낸 값을 돌려준다."""
    _require_on_shelf(entry, day)
    price = _price_on(entry, day)
    balance = coins.coins_of(conn, user_id)
    if balance < price:
        raise ValidationError(f"코인이 {price - balance}개 더 필요해요.")
    coins.spend_for_item(conn, user_id, entry.id, price, iso(now))
    return price


def check_variant(entry: Item, variant: object) -> str | None:
    """털색이 있는 상품은 그중 하나여야 하고, 없는 상품에는 값이 오면 안 된다."""
    choices = [choice_id for choice_id, _ in entry.variants]
    if not choices:
        if variant is not None:
            raise ValidationError("털색을 고를 수 없는 상품이에요.")
        return None
    if variant not in choices:
        raise ValidationError("털색을 골라 주세요.")
    return str(variant)


def _bump_my_rooms(conn: sqlite3.Connection, user_id: int) -> None:
    """내 동물은 내 교실마다 그려지므로 바뀌면 그 교실 보드들을 새로 받게 한다.

    projects 가 accounts·characters 를 거쳐 shop 을 다시 부르지 않게 함수 안에서 불러온다.
    """
    from src.projects import bump_rooms_of

    bump_rooms_of(conn, user_id)


def buy(conn: sqlite3.Connection, user_id: int, order: Order, day: date, now: datetime) -> dict:
    """내 상품(옷·책상·애완동물)을 산다. 한 트랜잭션에서 확인해 두 번 눌러도 한 번만 빠진다."""
    entry = item(order.item_id)
    if entry.slot in ROOM_SLOTS:
        raise ValidationError(ROOM_ONLY_MSG)
    with transaction(conn):
        _require_on_shelf(entry, day)  # 시즌이 끝난 상품은 이미 가졌어도 '살 수 없음'이 먼저
        if entry.id in owned_items(conn, user_id):
            raise Conflict("이미 가지고 있어요.")
        variant = check_variant(entry, order.variant)
        price = charge(conn, user_id, entry, day, now)
        conn.execute(
            "INSERT INTO inventory (user_id, item_id, variant, price_paid, bought_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (user_id, entry.id, variant, price, iso(now)),
        )
        if entry.slot in PET_SLOTS:
            _bump_my_rooms(conn, user_id)
    return {"coins": coins.coins_of(conn, user_id), "item_id": entry.id, "paid": price}


def my_pets(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    """내 애완동물 [{item_id, variant}], 산 순서 (교실·복도·매점에서 나를 따라온다)."""
    rows = conn.execute(
        "SELECT item_id, variant FROM inventory WHERE user_id = ? ORDER BY bought_at, item_id",
        (user_id,),
    ).fetchall()
    return [
        {"item_id": row["item_id"], "variant": row["variant"]}
        for row in rows
        if row["item_id"] in _BY_ID and _BY_ID[row["item_id"]].slot in PET_SLOTS
    ]


def set_pet_variant(conn: sqlite3.Connection, user_id: int, item_id: str, variant: object) -> dict:
    """내 동물의 털색을 바꾼다. 안 가진 동물이면 404."""
    entry = item(item_id)
    if entry.slot not in PET_SLOTS:
        raise ValidationError("애완동물이 아니에요.")
    chosen = check_variant(entry, variant)
    with transaction(conn):
        if entry.id not in owned_items(conn, user_id):
            raise NotFound(NOT_OWNED_MSG)
        conn.execute(
            "UPDATE inventory SET variant = ? WHERE user_id = ? AND item_id = ?",
            (chosen, user_id, entry.id),
        )
        _bump_my_rooms(conn, user_id)
    return {"item_id": entry.id, "variant": chosen}
