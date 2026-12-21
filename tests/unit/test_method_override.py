"""B9 web 단위 시험: 요청 방식 바꿔 보내기 미들웨어 (9차 고침 5)."""

import pytest

from src.method_override import MethodOverride, overridden_method


def wsgi_request(method="POST", path="/api/sprints/1", header=None) -> dict:
    env = {"REQUEST_METHOD": method, "PATH_INFO": path}
    if header is not None:
        env["HTTP_X_HTTP_METHOD_OVERRIDE"] = header
    return env


@pytest.mark.parametrize("wanted", ["PATCH", "PUT", "DELETE", "patch", " delete "])
def test_post_to_api_takes_the_header_method(wanted):
    assert overridden_method(wsgi_request(header=wanted)) == wanted.strip().upper()


@pytest.mark.parametrize(
    "env",
    [
        wsgi_request(header="GET"),  # 안전한 방식으로 바꾸면 CSRF 검사를 건너뛴다
        wsgi_request(header="HEAD"),
        wsgi_request(header="OPTIONS"),
        wsgi_request(header="TRACE"),
        wsgi_request(header=""),
        wsgi_request(),
        wsgi_request(path="/p/1/manage", header="DELETE"),
        wsgi_request(path="/apix", header="DELETE"),
    ],
)
def test_other_posts_stay_post(env):
    assert overridden_method(env) == "POST"


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_only_post_carries_an_override(method):
    assert overridden_method(wsgi_request(method=method, header="PUT")) == method


def test_middleware_rewrites_before_the_app_sees_it():
    seen = {}

    def app(env, _start_response):
        seen["method"] = env["REQUEST_METHOD"]
        return [b""]

    MethodOverride(app)(wsgi_request(header="PATCH"), lambda *_: None)
    assert seen["method"] == "PATCH"
