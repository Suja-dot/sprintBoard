"""계정·내 캐릭터·내 AI 키·비밀번호 찾기 API (F1, F2, F26)."""

import threading
from collections.abc import Callable

from flask import Blueprint, Response, jsonify, request, session

from src import accounts, ai_keys, characters, coins, mailer, rewards, shop
from src.db import utc_now
from src.errors import PermissionDenied, ValidationError
from src.projects import bump_rooms_of, can_see_photo
from src.routes.common import (
    conn,
    current_user,
    get_str,
    json_body,
    login_api,
    me,
    require_reset_open,
    settings,
    start_session,
)

bp = Blueprint("account_api", __name__)
AVATAR_CACHE_SECONDS = 300


def character_json(user_id: int) -> dict:
    """보드·내 정보에 싣는 캐릭터. 사진이 있으면 바뀔 때마다 주소가 달라지게 시각을 붙인다."""
    return characters.with_photo_url(characters.get_character(conn(), user_id), user_id)


@bp.post("/api/signup")
def signup():
    body = json_body()
    user = accounts.signup(
        conn(),
        get_str(body, "login_id"),
        get_str(body, "password"),
        get_str(body, "name"),
        get_str(body, "email", required=False),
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
            "email": accounts.email_of(conn(), user.id),
            "character": character_json(user.id),
            "look_catalog": characters.look_catalog(),
            "owned": sorted(shop.owned_items(conn(), user.id)),
            "pets": shop.my_pets(conn(), user.id),  # 4차(F54): 나를 따라다니는 동물
            "coins": coins.coins_of(conn(), user.id),
        }
    )


@bp.get("/api/me/coins")
@login_api
def get_coins():
    """위 막대의 코인 칸. 할 일을 완료하면 1개씩 는다."""
    return jsonify({"coins": coins.coins_of(conn(), me().id)})


@bp.post("/api/me/check-in")
@login_api
def check_in():
    """화면을 열 때 한 번 (F93·F94): 출석·끝난 스프린트 성적 코인. 새로 받은 것만 gains 에."""
    user_id = me().id
    gains = rewards.check_in(conn(), user_id, settings().today(), utc_now())
    return jsonify({"coins": coins.coins_of(conn(), user_id), "gains": gains})


@bp.put("/api/me/character")
@login_api
def put_character():
    """바탕·옷장 모습 {"look": {...}} (F34·F37). 가진 상품만 입을 수 있다."""
    user_id = me().id
    characters.save_look(conn(), user_id, json_body().get("look"))
    bump_rooms_of(conn(), user_id)  # 함께하는 교실 보드에 새 모습이 바로 보이게
    return jsonify({"character": character_json(user_id)})


@bp.put("/api/me/desk")
@login_api
def put_desk():
    """내 책상 {"desk": {...}} (F38). 내가 참여한 모든 교실의 내 책상에 보인다."""
    user_id = me().id
    desk = characters.save_desk(conn(), user_id, json_body().get("desk"))
    bump_rooms_of(conn(), user_id)
    return jsonify({"desk": desk})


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


@bp.put("/api/me/email")
@login_api
def put_email():
    """비밀번호 찾기에 쓸 이메일 바꾸기 {"password", "email"} (F26)."""
    body = json_body()
    accounts.set_email(conn(), me().id, get_str(body, "password"), get_str(body, "email"))
    return jsonify({"email": accounts.email_of(conn(), me().id)})


def run_in_background(task: Callable[[], object]) -> None:
    """메일은 응답 뒤에 보낸다: 보내는 시간으로 주소 등록 여부를 짐작하지 못하게.

    시험은 이 함수를 바꿔 끼워 바로 실행한다."""
    threading.Thread(target=task, daemon=True).start()


@bp.post("/api/password/forgot")
def forgot_password():
    """{"email"} → 등록 여부와 상관없이 늘 같은 답.

    메일 설정이 없으면 mail: false (화면은 '관리자에게 부탁하세요'). 기능이 닫혀 있으면 404."""
    require_reset_open()
    email = get_str(json_body(), "email")
    current = settings()
    if not mailer.mail_ready(current):
        return jsonify({"ok": True, "mail": False})
    reset = accounts.request_password_reset(conn(), email, utc_now())
    if reset is not None:
        run_in_background(
            lambda: mailer.send_reset_mail(current, reset.email, reset.token, reset.display_name)
        )
    return jsonify({"ok": True, "mail": True})


@bp.post("/api/password/reset")
def reset_password():
    """{"token", "password"} — 메일 링크로 비밀번호 다시 정하기. 성공하면 로그인 화면으로 간다."""
    require_reset_open()
    body = json_body()
    accounts.reset_password(conn(), get_str(body, "token"), get_str(body, "password"), utc_now())
    session.clear()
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
    allowed = can_see_photo(conn(), viewer.id, user_id)
    data = characters.avatar_png(conn(), user_id) if allowed else None
    if data is None:
        raise PermissionDenied("볼 수 없는 그림이에요.")
    response = Response(data, mimetype="image/png")
    response.headers["Cache-Control"] = f"private, max-age={AVATAR_CACHE_SECONDS}"
    return response
