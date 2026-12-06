"""계정·내 캐릭터·내 AI 키 API (F1, F2)."""

from flask import Blueprint, Response, jsonify, request, session

from src import accounts, ai_keys, characters, coins
from src.db import utc_now
from src.errors import PermissionDenied, ValidationError
from src.projects import bump_rooms_of, shares_project
from src.routes.common import (
    conn,
    current_user,
    get_str,
    json_body,
    login_api,
    me,
    settings,
    start_session,
)

bp = Blueprint("account_api", __name__)
AVATAR_CACHE_SECONDS = 300


def character_json(user_id: int) -> dict:
    """보드·내 정보에 싣는 캐릭터. 사진이 있으면 바뀔 때마다 주소가 달라지게 시각을 붙인다."""
    character = characters.get_character(conn(), user_id)
    if character["has_photo"]:
        character["photo_url"] = f"/avatars/{user_id}.png?v={character['updated_at']}"
    return character


@bp.post("/api/signup")
def signup():
    body = json_body()
    user = accounts.signup(
        conn(), get_str(body, "login_id"), get_str(body, "password"), get_str(body, "name")
    )
    start_session(user.id)
    return jsonify({"user": user.public()}), 201


@bp.post("/api/login")
def login():
    body = json_body()
    user = accounts.authenticate(
        conn(), get_str(body, "login_id"), get_str(body, "password"), utc_now()
    )
    start_session(user.id)
    return jsonify({"user": user.public()})


@bp.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})


@bp.get("/api/me")
@login_api
def get_me():
    user = me()
    return jsonify(
        {
            "user": user.public(),
            "character": character_json(user.id),
            "catalog": characters.preset_catalog(),
            "coins": coins.coins_of(conn(), user.id),
        }
    )


@bp.get("/api/me/coins")
@login_api
def get_coins():
    """위 막대의 코인 칸. 할 일을 완료하면 1개씩 는다."""
    return jsonify({"coins": coins.coins_of(conn(), me().id)})


@bp.put("/api/me/character")
@login_api
def put_character():
    body = json_body()
    characters.save_preset(
        conn(),
        me().id,
        get_str(body, "preset_key"),
        body.get("colors"),
        get_str(body, "accessory", required=False),
    )
    return jsonify({"character": character_json(me().id)})


@bp.post("/api/me/character/image")
@login_api
def post_character_image():
    upload = request.files.get("image")
    if upload is None:
        raise ValidationError("그림 파일을 골라 주세요.")
    characters.save_upload(conn(), me().id, upload.read(characters.MAX_UPLOAD_BYTES + 1))
    return jsonify({"character": character_json(me().id)})


@bp.delete("/api/me/character/image")
@login_api
def delete_character_image():
    characters.clear_upload(conn(), me().id)
    return jsonify({"character": character_json(me().id)})


@bp.put("/api/me/name")
@login_api
def put_name():
    """내 정보에서 이름 바꾸기 {"name": "..."}. 함께하는 교실 보드에도 바로 새 이름이 보인다."""
    user = accounts.change_display_name(conn(), me().id, get_str(json_body(), "name"))
    bump_rooms_of(conn(), user.id)
    return jsonify({"user": user.public()})


@bp.put("/api/me/password")
@login_api
def put_password():
    body = json_body()
    accounts.change_password(conn(), me().id, get_str(body, "old"), get_str(body, "new"))
    start_session(me().id)  # 다른 기기의 세션은 끊기고 지금 세션만 이어진다
    return jsonify({"ok": True})


@bp.get("/api/me/ai-key")
@login_api
def get_ai_key():
    """내 AI 키 상태 {registered, hint: 끝 네 글자, broken, server_key}.

    키 자체는 돌려주지 않는다."""
    status = ai_keys.key_status(conn(), me().id, settings().secret_key)
    status["server_key"] = bool(settings().anthropic_api_key)
    return jsonify(status)


@bp.put("/api/me/ai-key")
@login_api
def put_ai_key():
    """{"key": "sk-ant-..."} 를 감춰서 저장한다(있던 키는 바꾼다)."""
    status = ai_keys.save_key(conn(), me().id, get_str(json_body(), "key"), settings().secret_key)
    status["server_key"] = bool(settings().anthropic_api_key)
    return jsonify(status)


@bp.delete("/api/me/ai-key")
@login_api
def delete_ai_key():
    ai_keys.remove_key(conn(), me().id)
    return jsonify(
        {
            "registered": False,
            "hint": None,
            "broken": False,
            "server_key": bool(settings().anthropic_api_key),
        }
    )


@bp.get("/avatars/<int:user_id>.png")
def avatar(user_id: int):
    viewer = current_user()
    if viewer is None:
        raise PermissionDenied("로그인이 필요해요.")
    allowed = viewer.id == user_id or viewer.is_admin or shares_project(conn(), viewer.id, user_id)
    data = characters.avatar_png(conn(), user_id) if allowed else None
    if data is None:
        raise PermissionDenied("볼 수 없는 그림이에요.")
    response = Response(data, mimetype="image/png")
    response.headers["Cache-Control"] = f"private, max-age={AVATAR_CACHE_SECONDS}"
    return response
