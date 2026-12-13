"""B8 characters: 바탕·옷장 모습(look), 내 책상(desk), 업로드 얼굴 이미지 처리.

2026-12-10 2단계(F34·F37·F38): 모습은 look 하나로 저장한다. 예전 프리셋 8개는 빠른 시작과,
판 12 로 올릴 때 예전 캐릭터(프리셋·색·소품)를 look 으로 바꾸는 데 쓴다.
"""

import io
import json
import re
import sqlite3

from PIL import Image, ImageOps, UnidentifiedImageError

from src import shop
from src.db import transaction, utc_now_iso
from src.errors import NotFound, ValidationError

MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_PIXELS = 16_000_000
# 얼굴은 256px 이면 되므로 먼저 이 크기로 줄여 큰 그림을 다룰 때의 메모리를 줄인다.
WORKING_SIZE = (1024, 1024)
AVATAR_SIZE = 256
ALLOWED_FORMATS = ("PNG", "JPEG", "WEBP")
COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")
COLOR_KEYS = ("skin", "hair", "outfit")
HUMAN = "human"
ANIMALS = ("cat", "dog", "bear", "rabbit", "hamster", "penguin", "fox", "panda")
HAIR_STYLES = (
    "short",
    "bob",
    "long",
    "ponytail",
    "pigtails",
    "bun",
    "curly",
    "spiky",
    "buzz",
    "bowl",
)
EYES = ("round", "smile", "sleepy", "sparkle")
GLASSES = ("none", "round", "square", "horn", "half")
PATTERNS = ("none", "spots", "stripes", "socks")
NO_HAIR = "none"
NO_PATTERN = "none"
# 바탕 값 목록 (칸마다 첫 값이 기본)
LOOK_OPTIONS: dict[str, tuple[str, ...]] = {
    "base": (HUMAN, *ANIMALS),
    "hair": HAIR_STYLES,
    "eyes": EYES,
    "glasses": GLASSES,
    "pattern": PATTERNS,
}
# 상점 없이 처음부터 가진 값 (칸마다 첫 값이 기본)
FREE_WEAR = {
    "outfit": ("tshirt",),
    "hat": ("none", "ribbon", "hat", "headset"),
    "effect": ("none",),
    "trail": ("none",),
}
FREE_DESK = {
    "desk_color": ("wood",),
    "monitor": ("laptop",),
    "figure": ("none",),
    "drink": ("none",),
    "food": ("none",),
    "deco": ("none",),
    "lamp": ("none",),  # 4차(F55): 스탠드·탁상 화분
    "topper": ("none",),  # 5차(F62): 모니터 위에 얹는 작은 장식
    "side": ("none",),  # 8차(F85): 책상 오른쪽 바닥에 놓는 서브 책상·수납장
}
DESK_KEYS = {
    "color": "desk_color",
    "monitor": "monitor",
    "figure": "figure",
    "drink": "drink",
    "food": "food",
    "deco": "deco",
    "lamp": "lamp",
    "topper": "topper",
    "side": "side",
}
if (tuple(FREE_WEAR), tuple(FREE_DESK), tuple(DESK_KEYS.values())) != (
    shop.WEAR_SLOTS,
    shop.DESK_SLOTS,
    shop.DESK_SLOTS,
):
    # 상품 칸 목록은 shop 이 정한다. 칸을 더하면 무료 값도 함께 적어야 해서 시작할 때 알린다.
    raise SystemExit("characters 의 무료 값 칸이 shop 의 상품 칸과 달라요.")
LEGACY_GLASSES = "round"  # 예전 소품 '안경'은 동그란 안경으로

# species 는 화면(character.js)이 머리·귀 모양을 고르는 데 쓴다.
PRESETS: dict[str, dict] = {
    "sunny": {
        "label": "햇살",
        "species": "human",
        "hair_style": "short",
        "colors": {"skin": "#ffe0c7", "hair": "#5b3a29", "outfit": "#ffb3c6"},
    },
    "bobby": {
        "label": "단발",
        "species": "human",
        "hair_style": "bob",
        "colors": {"skin": "#ffd9b8", "hair": "#2f2a3a", "outfit": "#a0d8ef"},
    },
    "curly": {
        "label": "곱슬",
        "species": "human",
        "hair_style": "curly",
        "colors": {"skin": "#f3c9a5", "hair": "#c26a3d", "outfit": "#b5e7a0"},
    },
    "bunny_bun": {
        "label": "똥머리",
        "species": "human",
        "hair_style": "bun",
        "colors": {"skin": "#ffe8d6", "hair": "#8a5a44", "outfit": "#d7c3f4"},
    },
    "kitty": {
        "label": "고양이",
        "species": "cat",
        "hair_style": "none",
        "colors": {"skin": "#fff1d6", "hair": "#f4a259", "outfit": "#ffd6a5"},
    },
    "bear": {
        "label": "곰",
        "species": "bear",
        "hair_style": "none",
        "colors": {"skin": "#e9c9a8", "hair": "#a47551", "outfit": "#9bd5c0"},
    },
    "rabbit": {
        "label": "토끼",
        "species": "rabbit",
        "hair_style": "none",
        "colors": {"skin": "#ffffff", "hair": "#f7cad0", "outfit": "#fde68a"},
    },
    "puppy": {
        "label": "강아지",
        "species": "dog",
        "hair_style": "none",
        "colors": {"skin": "#fff4e6", "hair": "#c8a27c", "outfit": "#bde0fe"},
    },
}
PRESET_KEYS = tuple(PRESETS)


def default_preset_key(user_id: int) -> str:
    """캐릭터를 아직 안 만든 사람도 서로 다르게 보이도록 id 로 프리셋을 나눠 준다."""
    return PRESET_KEYS[user_id % len(PRESET_KEYS)]


def check_colors(colors: dict | None) -> dict:
    if not isinstance(colors, dict) or set(colors) != set(COLOR_KEYS):
        raise ValidationError("색은 skin·hair·outfit 세 가지를 모두 정해 주세요.")
    for value in colors.values():
        if not isinstance(value, str) or not COLOR_PATTERN.match(value):
            raise ValidationError("색은 #rrggbb 형식이어야 해요.")
    return {key: colors[key].lower() for key in COLOR_KEYS}


def _choice(raw: dict, key: str) -> str:
    options = LOOK_OPTIONS[key]
    value = raw.get(key, options[0])
    if value not in options:
        raise ValidationError("없는 모양이에요.")
    return value


def _owned_value(slot: str, value: object, free: tuple[str, ...], owned: set[str]) -> str:
    """무료 값이거나, 그 칸의 상품이면서 가진 것만 받는다."""
    if value is None:
        return free[0]
    if value in free:
        return value
    unknown = ValidationError("없는 모양이에요.")
    if not isinstance(value, str):
        raise unknown
    try:
        found = shop.item(value)
    except NotFound as err:
        raise unknown from err
    if found.slot != slot:
        raise unknown
    if value not in owned:
        raise ValidationError("아직 가지고 있지 않아요. 매점에서 먼저 사 주세요.")
    return value


def check_look(raw: object, owned: set[str]) -> dict:
    """바탕·옷장 모습을 검사한다. 사람에게는 무늬를, 동물에게는 머리 모양을 기본값으로 둔다."""
    if not isinstance(raw, dict):
        raise ValidationError("모습 값이 필요해요.")
    base = _choice(raw, "base")
    human = base == HUMAN
    look = {
        "base": base,
        "hair": _choice(raw, "hair") if human else NO_HAIR,
        "eyes": _choice(raw, "eyes"),
        "glasses": _choice(raw, "glasses"),
        "pattern": NO_PATTERN if human else _choice(raw, "pattern"),
        "colors": check_colors(raw.get("colors")),
    }
    for slot, free in FREE_WEAR.items():
        look[slot] = _owned_value(slot, raw.get(slot), free, owned)
    return look


def check_desk(raw: object, owned: set[str]) -> dict:
    """내 책상 검사: 칸마다 무료 값이거나 가진 상품."""
    if not isinstance(raw, dict):
        raise ValidationError("책상 값이 필요해요.")
    return {
        key: _owned_value(slot, raw.get(key), FREE_DESK[slot], owned)
        for key, slot in DESK_KEYS.items()
    }


def default_desk() -> dict:
    return {key: FREE_DESK[slot][0] for key, slot in DESK_KEYS.items()}


def look_from_preset(preset_key: str, colors: dict, accessory: str | None) -> dict:
    """예전 프리셋 캐릭터(종·머리 모양·색·소품)를 같은 모습의 look 으로 바꾼다."""
    preset = PRESETS.get(preset_key, PRESETS[PRESET_KEYS[0]])
    human = preset["species"] == HUMAN
    legacy = accessory or "none"
    return {
        "base": preset["species"],
        "hair": preset["hair_style"] if human else NO_HAIR,
        "eyes": EYES[0],
        "glasses": LEGACY_GLASSES if legacy == "glasses" else GLASSES[0],
        "pattern": NO_PATTERN,
        "colors": dict(colors),
        "outfit": FREE_WEAR["outfit"][0],
        "hat": legacy if legacy in FREE_WEAR["hat"] else FREE_WEAR["hat"][0],
        "effect": FREE_WEAR["effect"][0],
        "trail": FREE_WEAR["trail"][0],
    }


def process_image(data: bytes) -> bytes:
    """올린 그림을 검사하고 가운데를 정사각으로 잘라 256px PNG 로 다시 그린다(메타데이터 제거)."""
    if not data:
        raise ValidationError("그림 파일이 비어 있어요.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValidationError("그림은 2MB 이하로 올려 주세요.")
    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.format not in ALLOWED_FORMATS:
                raise ValidationError("PNG·JPG·WebP 그림만 올릴 수 있어요.")
            width, height = probe.size
            if width * height > MAX_PIXELS:
                raise ValidationError("그림이 너무 커요. 더 작은 그림으로 올려 주세요.")
            probe.verify()
        with Image.open(io.BytesIO(data)) as image:
            image.draft("RGB", WORKING_SIZE)  # JPEG 은 줄인 크기로 바로 풀린다
            image.thumbnail(WORKING_SIZE)
            upright = ImageOps.exif_transpose(image).convert("RGBA")
            square = ImageOps.fit(upright, (AVATAR_SIZE, AVATAR_SIZE))
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError) as err:
        raise ValidationError("그림 파일을 읽을 수 없어요.") from err
    output = io.BytesIO()
    square.save(output, format="PNG")
    return output.getvalue()


def _row(conn: sqlite3.Connection, user_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM characters WHERE user_id = ?", (user_id,)).fetchone()


def get_character(conn: sqlite3.Connection, user_id: int) -> dict:
    row = _row(conn, user_id)
    if row is None:
        key = default_preset_key(user_id)
        return {
            "kind": "preset",
            "look": look_from_preset(key, PRESETS[key]["colors"], None),
            "desk": default_desk(),
            "has_photo": False,
            "updated_at": None,
        }
    look = (
        json.loads(row["look_json"])
        if row["look_json"]
        else look_from_preset(row["preset_key"], json.loads(row["colors_json"]), row["accessory"])
    )
    return {
        "kind": row["kind"],
        "look": look,
        # 칸이 늘기 전에 저장한 책상(예: 4차 lamp 전)은 빠진 칸을 무료 값으로 채운다
        "desk": {**default_desk(), **json.loads(row["desk_json"])}
        if row["desk_json"]
        else default_desk(),
        "has_photo": row["kind"] == "upload",
        "updated_at": row["updated_at"],
    }


def with_photo_url(character: dict, user_id: int, *, visible: bool = True) -> dict:
    """사진 얼굴 주소를 붙인다(바뀔 때마다 주소가 달라지게 시각을 붙임).

    visible 이 아니면(같은 교실이 아닌 사람에게 보일 때) 사진은 빼고 프리셋 모습만 보이게 한다.
    """
    if not character["has_photo"]:
        return character
    if not visible:
        return {**character, "has_photo": False}
    return {**character, "photo_url": f"/avatars/{user_id}.png?v={character['updated_at']}"}


def _merged_row(conn: sqlite3.Connection, user_id: int, fields: dict) -> dict:
    current = get_character(conn, user_id)
    row = _row(conn, user_id)
    return {
        "kind": current["kind"],
        # 예전 칸은 NOT NULL 이라 남겨 두되 모습은 look_json 이 정한다
        "preset_key": row["preset_key"] if row else default_preset_key(user_id),
        "colors_json": json.dumps(current["look"]["colors"]),
        "image_png": avatar_png(conn, user_id),
        "look_json": json.dumps(current["look"]),
        "desk_json": json.dumps(current["desk"]),
        **fields,
    }


def _upsert(conn: sqlite3.Connection, user_id: int, fields: dict) -> None:
    # 읽기도 같은 트랜잭션 안에서 해야 모습·책상을 거의 동시에 저장할 때 한쪽이 지워지지 않는다
    with transaction(conn):
        merged = _merged_row(conn, user_id, fields)
        conn.execute(
            "INSERT INTO characters (user_id, kind, preset_key, colors_json, image_png,"
            " look_json, desk_json, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(user_id) DO UPDATE SET kind = excluded.kind,"
            " preset_key = excluded.preset_key, colors_json = excluded.colors_json,"
            " image_png = excluded.image_png, look_json = excluded.look_json,"
            " desk_json = excluded.desk_json, updated_at = excluded.updated_at",
            (
                user_id,
                merged["kind"],
                merged["preset_key"],
                merged["colors_json"],
                merged["image_png"],
                merged["look_json"],
                merged["desk_json"],
                utc_now_iso(),
            ),
        )


def save_look(conn: sqlite3.Connection, user_id: int, look: object) -> dict:
    """바탕·옷장 모습을 바꾼다. 가진 상품만 입을 수 있고, 올린 얼굴 사진은 그대로 둔다."""
    checked = check_look(look, shop.owned_items(conn, user_id))
    _upsert(
        conn,
        user_id,
        {"look_json": json.dumps(checked), "colors_json": json.dumps(checked["colors"])},
    )
    return get_character(conn, user_id)


def save_desk(conn: sqlite3.Connection, user_id: int, desk: object) -> dict:
    """내 책상을 바꾼다. 가진 상품만 놓을 수 있다."""
    checked = check_desk(desk, shop.owned_items(conn, user_id))
    _upsert(conn, user_id, {"desk_json": json.dumps(checked)})
    return get_character(conn, user_id)["desk"]


def save_upload(conn: sqlite3.Connection, user_id: int, data: bytes) -> dict:
    _upsert(conn, user_id, {"kind": "upload", "image_png": process_image(data)})
    return get_character(conn, user_id)


def clear_upload(conn: sqlite3.Connection, user_id: int) -> dict:
    _upsert(conn, user_id, {"kind": "preset", "image_png": None})
    return get_character(conn, user_id)


def avatar_png(conn: sqlite3.Connection, user_id: int) -> bytes | None:
    row = _row(conn, user_id)
    if row is None or row["kind"] != "upload":
        return None
    return row["image_png"]


def look_catalog() -> dict:
    """꾸미기 화면의 바탕 값 목록, 빠른 시작(예전 프리셋 8개를 look 으로 푼 것), 상품 이름표.

    상품 이름표(items)는 시즌이 지나 진열에서 빠진 것도 담는다 —
    이미 산 것은 옷장에 계속 보여야 해서.
    """
    return {
        "bases": list(LOOK_OPTIONS["base"]),
        "hair": list(LOOK_OPTIONS["hair"]),
        "eyes": list(LOOK_OPTIONS["eyes"]),
        "glasses": list(LOOK_OPTIONS["glasses"]),
        "patterns": list(LOOK_OPTIONS["pattern"]),
        "free_wear": {slot: list(values) for slot, values in FREE_WEAR.items()},
        "free_desk": {slot: list(values) for slot, values in FREE_DESK.items()},
        "desk_keys": DESK_KEYS,
        "quick": {
            key: {"label": value["label"], "look": look_from_preset(key, value["colors"], None)}
            for key, value in PRESETS.items()
        },
        # 털색(variants)은 꾸미기의 애완동물 탭이 쓴다 (4차 F54)
        "items": [
            {
                "id": entry.id,
                "slot": entry.slot,
                "label": entry.label,
                "variants": shop.variants_json(entry),
            }
            for entry in shop.catalog()
        ],
    }


def fill_legacy_looks(conn: sqlite3.Connection) -> None:
    """판 12: look 이 없는 예전 캐릭터 줄에 같은 모습의 look 을 채운다."""
    rows = conn.execute(
        "SELECT user_id, preset_key, colors_json, accessory FROM characters WHERE look_json IS NULL"
    ).fetchall()
    for row in rows:
        look = look_from_preset(row["preset_key"], json.loads(row["colors_json"]), row["accessory"])
        conn.execute(
            "UPDATE characters SET look_json = ? WHERE user_id = ?",
            (json.dumps(look), row["user_id"]),
        )
