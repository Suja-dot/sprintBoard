"""라우트 공용: DB 연결, 로그인 사용자, 요청 본문 읽기."""

import math
import sqlite3
from collections.abc import Callable
from datetime import date
from functools import wraps
from typing import Any

from flask import current_app, g, jsonify, redirect, request, session, url_for

from src import ai_keys, mailer
from src.accounts import User, get_user, session_token
from src.config import Settings
from src.errors import NotFound, ValidationError

SESSION_USER_KEY = "uid"
SESSION_TOKEN_KEY = "tok"  # noqa: S105 - 비밀값이 아니라 세션 안의 키 이름


def settings() -> Settings:
    return current_app.extensions["sprintboard_settings"]


def conn() -> sqlite3.Connection:
    if "conn" not in g:
        g.conn = current_app.extensions["sprintboard_conn_factory"]()
    return g.conn


def current_user() -> User | None:
    """세션의 사용자. 중지됐거나 지워진 계정이면 세션을 비운다."""
    if "user" in g:
        return g.user
    user = None
    user_id = session.get(SESSION_USER_KEY)
    if user_id is not None:
        try:
            user = get_user(conn(), user_id)
        except NotFound:
            user = None
        if user is None or not user.is_active or not _token_matches(user.id):
            session.clear()
            user = None
    g.user = user
    return user


def _token_matches(user_id: int) -> bool:
    return session.get(SESSION_TOKEN_KEY) == session_token(conn(), user_id)


def start_session(user_id: int) -> None:
    """로그인 전 세션을 이어 쓰지 않고(세션 고정 방지) 비밀번호 표시값과 함께 새로 연다."""
    session.clear()
    session.permanent = True
    session[SESSION_USER_KEY] = user_id
    session[SESSION_TOKEN_KEY] = session_token(conn(), user_id)


def login_api(view: Callable) -> Callable:
    @wraps(view)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if current_user() is None:
            return jsonify({"error": "로그인이 필요해요."}), 401
        return view(*args, **kwargs)

    return wrapper


def login_page(view: Callable) -> Callable:
    @wraps(view)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if current_user() is None:
            return redirect(url_for("pages.login"))
        return view(*args, **kwargs)

    return wrapper


def me() -> User:
    user = current_user()
    if user is None:  # login_api 뒤에서만 부르므로 여기 오면 코드 실수다
        raise RuntimeError("로그인 사용자 없음")
    return user


def json_body() -> dict:
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ValidationError("요청 본문은 JSON 객체여야 해요.")
    return body


RESET_CLOSED_MESSAGE = (
    "비밀번호 찾기는 지금 닫혀 있어요. 관리자에게 비밀번호 초기화를 부탁해 주세요."
)


def require_reset_open() -> None:
    """메일로 비밀번호 찾기가 닫혀 있으면(B19 RESET_BY_MAIL_OPEN) 화면·API 모두 404."""
    if not mailer.RESET_BY_MAIL_OPEN:
        raise NotFound(RESET_CLOSED_MESSAGE)


def get_str(body: dict, key: str, *, required: bool = True) -> str | None:
    value = body.get(key)
    if value is None and not required:
        return None
    if not isinstance(value, str):
        raise ValidationError(f"'{key}' 값이 필요해요.")
    return value


def get_int(body: dict, key: str, *, required: bool = True) -> int | None:
    value = body.get(key)
    if value is None and not required:
        return None
    # bool 은 int 의 하위형이라 따로 막는다.
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValidationError(f"'{key}' 는 숫자여야 해요.")
    return value


def get_bool(body: dict, key: str, default: bool) -> bool:
    value = body.get(key, default)
    if not isinstance(value, bool):
        raise ValidationError(f"'{key}' 는 true 또는 false 여야 해요.")
    return value


def get_float(body: dict, key: str) -> float | None:
    value = body.get(key)
    if value is None:
        return None
    # JSON 파서는 Infinity·NaN·1e400 을 float 로 받아들이므로 유한한 값만 통과시킨다.
    if not isinstance(value, int | float) or isinstance(value, bool) or not math.isfinite(value):
        raise ValidationError(f"'{key}' 는 숫자여야 해요.")
    return float(value)


def get_date(body: dict, key: str, *, required: bool = True) -> date | None:
    value = get_str(body, key, required=required)
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as err:
        raise ValidationError(f"'{key}' 날짜는 YYYY-MM-DD 형식이어야 해요.") from err


def my_ai_key() -> str | None:
    """AI 기능에 쓸 키: 내 정보에 등록한 내 키, 없으면 서버 키(ANTHROPIC_API_KEY), 둘 다 없으면
    None.
    """
    return (
        ai_keys.user_key(conn(), me().id, settings().secret_key)
        or settings().anthropic_api_key
        or None
    )
