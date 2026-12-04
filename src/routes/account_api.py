"""계정·내 캐릭터 API (F1, F2)."""

from flask import Blueprint, Response, jsonify, request, session

from src import accounts, characters
from src.db import utc_now
from src.errors import PermissionDenied, ValidationError
from src.projects import shares_project
from src.routes.common import (
    conn,
    current_user,
    get_str,
    json_body,
    login_api,
    me,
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
        }
    )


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


@bp.put("/api/me/password")
@login_api
def put_password():
    body = json_body()
    accounts.change_password(conn(), me().id, get_str(body, "old"), get_str(body, "new"))
    start_session(me().id)  # 다른 기기의 세션은 끊기고 지금 세션만 이어진다
    return jsonify({"ok": True})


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
