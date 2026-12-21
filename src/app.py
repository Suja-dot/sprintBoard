"""B9 web: Flask 앱 조립. 보안 설정·CSRF 헤더 검사·도메인 예외를 HTTP 로 바꾼다."""

import logging
import sqlite3
from collections.abc import Callable
from datetime import timedelta

from flask import Flask, current_app, g, jsonify, render_template, request
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge
from werkzeug.middleware.proxy_fix import ProxyFix

from src import sprints
from src.assets import register_assets
from src.config import Settings
from src.db import connect, init_schema
from src.errors import DomainError
from src.method_override import MethodOverride
from src.routes.account_api import bp as account_api
from src.routes.admin_api import bp as admin_api
from src.routes.api import bp as board_api
from src.routes.ideas_api import bp as ideas_api
from src.routes.notes_api import bp as notes_api
from src.routes.pages import bp as pages
from src.routes.room_api import bp as room_api
from src.routes.shop_api import bp as shop_api

# 업로드 상한(그림 2MB, 회의록 200KB)보다 조금 크게 둬서 블록이 더 구체적인 메시지를 내게 한다.
MAX_REQUEST_BYTES = 3 * 1024 * 1024
SESSION_DAYS = 14
HSTS_VALUE = "max-age=31536000"
CSRF_HEADER = "X-Requested-With"
CSRF_VALUE = "sprintboard"
SAFE_METHODS = ("GET", "HEAD", "OPTIONS")
ALLOWED_BODY_TYPES = ("application/json", "multipart/form-data")
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    # 보고서는 교실의 복사기 창 안(같은 사이트 iframe)에 뜬다. 다른 사이트는 여전히 못 넣는다.
    "X-Frame-Options": "SAMEORIGIN",
    "Referrer-Policy": "same-origin",
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data: blob:; style-src 'self'; "
        "script-src 'self'; font-src 'self'; frame-ancestors 'self'"
    ),
}
log = logging.getLogger(__name__)
API_PREFIX = "/api/"
FAILED_STATUS = 400


def _wants_json() -> bool:
    return request.path.startswith("/api/")


def _error_response(message: str, status: int):
    if _wants_json():
        return jsonify({"error": message}), status
    return render_template("error.html", message=message, status=status), status


def _check_csrf():
    """상태를 바꾸는 API 는 우리 화면만 보내는 헤더와 본문 형식을 요구한다.

    다른 사이트가 몰래 보내는 폼 전송을 막는다 (CSRF).
    """
    if request.method in SAFE_METHODS or not _wants_json():
        return None
    if request.headers.get(CSRF_HEADER) != CSRF_VALUE:
        return jsonify({"error": "허용되지 않은 요청이에요."}), 403
    body_type = (request.mimetype or "").lower()
    if request.content_length and body_type not in ALLOWED_BODY_TYPES:
        return jsonify({"error": "JSON 또는 파일 업로드만 받아요."}), 415
    return None


def _log_failed_api(response):
    """실패한 API 요청을 한 줄 남긴다 (9차 고침 4): 사용자가 본 오류가 서버까지 왔는지 가리려고.
    방법·경로·상태만 — 본문(비밀번호·회의록)이나 사용자는 남기지 않는다."""
    if request.path.startswith(API_PREFIX) and response.status_code >= FAILED_STATUS:
        log.warning("API 실패 %s %s → %d", request.method, request.path, response.status_code)
    return response


def _add_security_headers(response):
    if current_app.config["SESSION_COOKIE_SECURE"]:
        # HTTPS(터널)로만 열 때는 브라우저가 http 로 내려가지 않게 한다.
        response.headers.setdefault("Strict-Transport-Security", HSTS_VALUE)
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    return response


def _close_conn(_error: BaseException | None) -> None:
    conn = g.pop("conn", None)
    if conn is not None:
        conn.close()


def _register_errors(app: Flask) -> None:
    @app.errorhandler(DomainError)
    def domain_error(err: DomainError):
        return _error_response(err.message, err.status)

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_err: RequestEntityTooLarge):
        return _error_response("파일이 너무 커요.", 413)

    @app.errorhandler(HTTPException)
    def http_error(err: HTTPException):
        return _error_response(err.description or "요청을 처리할 수 없어요.", err.code or 500)

    @app.errorhandler(Exception)
    def unexpected(err: Exception):
        # 요청 본문(비밀번호·회의록)은 남기지 않고 경로와 스택만 남긴다.
        log.exception("처리 중 오류: %s %s", request.method, request.path, exc_info=err)
        return _error_response("잠시 문제가 생겼어요. 조금 뒤에 다시 해 주세요.", 500)


def create_app(
    settings: Settings, conn_factory: Callable[[], sqlite3.Connection] | None = None
) -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=settings.secret_key,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=settings.cookie_secure,
        PERMANENT_SESSION_LIFETIME=timedelta(days=SESSION_DAYS),
        MAX_CONTENT_LENGTH=MAX_REQUEST_BYTES,
    )
    factory = conn_factory or (lambda: connect(settings.db_path))
    setup_conn = factory()
    init_schema(setup_conn)
    setup_conn.close()
    app.extensions["sprintboard_settings"] = settings
    sprints.set_clock(settings.today)  # 지난 스프린트인지는 설정 시간대의 오늘로 정한다
    app.extensions["sprintboard_conn_factory"] = factory
    # Cloudflare Tunnel 뒤에서 https·원래 호스트를 알아보게 한다 (프록시 한 단계).
    # 안쪽 MethodOverride: PATCH 를 막는 네트워크용, POST 의 원래 방식을 되돌린다 (9차 고침 5).
    app.wsgi_app = ProxyFix(MethodOverride(app.wsgi_app), x_for=1, x_proto=1, x_host=1)
    app.before_request(_check_csrf)
    app.after_request(_add_security_headers)
    app.after_request(_log_failed_api)
    register_assets(app)  # 정적 파일 판 주소 (9차 고침)
    app.teardown_appcontext(_close_conn)
    _register_errors(app)
    for blueprint in (
        pages,
        account_api,
        board_api,
        admin_api,
        notes_api,
        shop_api,
        room_api,
        ideas_api,
    ):
        app.register_blueprint(blueprint)
    return app
