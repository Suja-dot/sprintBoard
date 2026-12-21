"""요청 방식 바꿔 보내기 (9차 고침 5).

회사·학교 네트워크 가운데 PATCH·PUT·DELETE 를 막는 곳이 있어(종료일 저장이 서버에 닿기 전에 403),
화면은 이런 요청을 POST 로 보내고 원래 방식을 헤더에 적는다. 이 미들웨어가 라우팅 전에 되돌린다.
"""

from collections.abc import Callable, Iterable
from typing import Any

OVERRIDE_HEADER = "HTTP_X_HTTP_METHOD_OVERRIDE"  # WSGI 환경 이름 (X-HTTP-Method-Override)
API_PREFIX = "/api/"
CARRIER_METHOD = "POST"
# GET·HEAD 로는 바꾸지 못하게 한다: 안전한 방식은 CSRF 검사를 건너뛰기 때문
OVERRIDABLE = frozenset({"PATCH", "PUT", "DELETE"})

WsgiApp = Callable[[dict[str, Any], Callable[..., Any]], Iterable[bytes]]


def overridden_method(wsgi_env: dict[str, Any]) -> str:
    """이 요청을 처리할 방식. 조건이 맞지 않으면 원래 방식 그대로."""
    method = wsgi_env.get("REQUEST_METHOD", "")
    wanted = wsgi_env.get(OVERRIDE_HEADER, "").strip().upper()
    is_api = wsgi_env.get("PATH_INFO", "").startswith(API_PREFIX)
    if method == CARRIER_METHOD and is_api and wanted in OVERRIDABLE:
        return wanted
    return method


class MethodOverride:
    """POST + `/api/` + X-HTTP-Method-Override(PATCH·PUT·DELETE) 를 그 방식으로 바꾼다."""

    def __init__(self, app: WsgiApp) -> None:
        self.app = app

    def __call__(
        self, wsgi_env: dict[str, Any], start_response: Callable[..., Any]
    ) -> Iterable[bytes]:
        wsgi_env["REQUEST_METHOD"] = overridden_method(wsgi_env)
        return self.app(wsgi_env, start_response)
