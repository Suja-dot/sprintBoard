"""B8 characters: 프리셋, 사용자 캐릭터 저장, 업로드 얼굴 이미지 처리."""

import io
import json
import re
import sqlite3

from PIL import Image, ImageOps, UnidentifiedImageError

from src.db import transaction, utc_now_iso
from src.errors import ValidationError

MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_PIXELS = 16_000_000
# 얼굴은 256px 이면 되므로 먼저 이 크기로 줄여 큰 그림을 다룰 때의 메모리를 줄인다.
WORKING_SIZE = (1024, 1024)
AVATAR_SIZE = 256
ALLOWED_FORMATS = ("PNG", "JPEG", "WEBP")
COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")
COLOR_KEYS = ("skin", "hair", "outfit")
ACCESSORIES = ("none", "glasses", "ribbon", "hat", "headset")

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


def check_preset(preset_key: str) -> str:
    if preset_key not in PRESETS:
        raise ValidationError("없는 프리셋이에요.")
    return preset_key


def check_colors(colors: dict | None) -> dict:
    if not isinstance(colors, dict) or set(colors) != set(COLOR_KEYS):
        raise ValidationError("색은 skin·hair·outfit 세 가지를 모두 정해 주세요.")
    for value in colors.values():
        if not isinstance(value, str) or not COLOR_PATTERN.match(value):
            raise ValidationError("색은 #rrggbb 형식이어야 해요.")
    return {key: colors[key].lower() for key in COLOR_KEYS}


def check_accessory(accessory: str | None) -> str:
    value = accessory or "none"
    if value not in ACCESSORIES:
        raise ValidationError("없는 소품이에요.")
    return value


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
            "preset_key": key,
            "species": PRESETS[key]["species"],
            "hair_style": PRESETS[key]["hair_style"],
            "colors": PRESETS[key]["colors"],
            "accessory": "none",
            "has_photo": False,
            "updated_at": None,
        }
    preset = PRESETS.get(row["preset_key"], PRESETS[default_preset_key(user_id)])
    return {
        "kind": row["kind"],
        "preset_key": row["preset_key"],
        "species": preset["species"],
        "hair_style": preset["hair_style"],
        "colors": json.loads(row["colors_json"]),
        "accessory": row["accessory"],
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


def _upsert(conn: sqlite3.Connection, user_id: int, fields: dict) -> None:
    current = get_character(conn, user_id)
    merged = {
        "kind": current["kind"],
        "preset_key": current["preset_key"],
        "colors_json": json.dumps(current["colors"]),
        "accessory": current["accessory"],
        "image_png": avatar_png(conn, user_id),
        **fields,
    }
    with transaction(conn):
        conn.execute(
            "INSERT INTO characters (user_id, kind, preset_key, colors_json, accessory,"
            " image_png, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(user_id) DO UPDATE SET kind = excluded.kind,"
            " preset_key = excluded.preset_key, colors_json = excluded.colors_json,"
            " accessory = excluded.accessory, image_png = excluded.image_png,"
            " updated_at = excluded.updated_at",
            (
                user_id,
                merged["kind"],
                merged["preset_key"],
                merged["colors_json"],
                merged["accessory"],
                merged["image_png"],
                utc_now_iso(),
            ),
        )


def save_preset(
    conn: sqlite3.Connection, user_id: int, preset_key: str, colors: dict, accessory: str | None
) -> dict:
    """몸·색·소품을 바꾼다. 올린 얼굴 사진이 있으면 그대로 둔다(clear_upload 로 뺀다)."""
    _upsert(
        conn,
        user_id,
        {
            "preset_key": check_preset(preset_key),
            "colors_json": json.dumps(check_colors(colors)),
            "accessory": check_accessory(accessory),
        },
    )
    return get_character(conn, user_id)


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


def preset_catalog() -> dict:
    return {
        "presets": {
            key: {
                "label": value["label"],
                "species": value["species"],
                "hair_style": value["hair_style"],
                "colors": value["colors"],
            }
            for key, value in PRESETS.items()
        },
        "accessories": list(ACCESSORIES),
    }
