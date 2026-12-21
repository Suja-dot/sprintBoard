"""B9 정적 파일 판 주소 (9차 고침): 예전 CSS·JS 가 캐시에 남아 새 화면과 섞이지 않게."""

import re
from pathlib import Path

from src.assets import IMMUTABLE, REVALIDATE
from tests.block.conftest import ids, login

TEMPLATES = Path(__file__).resolve().parents[2] / "src" / "templates"
VERSIONED = re.compile(r'(?:href|src)="(/static/v/([0-9a-f]{12})/[^"]+)"')
ANY_STATIC = re.compile(r'(?:href|src)="(/static/[^"]+)"')


def _versioned_urls(html: str) -> list[str]:
    plain = [url for url in ANY_STATIC.findall(html) if not url.startswith("/static/v/")]
    assert plain == []
    found = VERSIONED.findall(html)
    assert found
    assert len({version for _, version in found}) == 1
    return [url for url, _ in found]


def test_pages_link_css_and_js_by_version(app):
    client = app.test_client()
    urls = _versioned_urls(client.get("/login").get_data(as_text=True))
    assert any(url.endswith("/css/board.css") for url in urls)
    office = login(client, "member").get(f"/p/{ids(app)['project']}").get_data(as_text=True)
    office_urls = _versioned_urls(office)
    assert any(url.endswith("/js/office.js") for url in office_urls)


def test_versioned_file_is_immutable_and_any_version_serves_current(app):
    client = app.test_client()
    url = next(
        url for url in _versioned_urls(client.get("/login").get_data(as_text=True)) if "css" in url
    )
    response = client.get(url)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == IMMUTABLE
    other = re.sub(r"/v/[0-9a-f]{12}/", "/v/000000000000/", url)
    assert client.get(other).get_data() == response.get_data()
    assert client.get("/static/v/000000000000/css/nope.css").status_code == 404
    assert client.get("/static/v/not-a-version/css/board.css").status_code == 404


def test_plain_static_url_revalidates(app):
    """JS 안의 절대 그림 주소처럼 판 없는 주소는 Flask 기본값 no-cache (설계가 기대하는 성질)."""
    response = app.test_client().get("/static/css/board.css")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == REVALIDATE


def test_templates_use_asset_url_only():
    for template in TEMPLATES.glob("*.html"):
        assert "url_for('static'" not in template.read_text(encoding="utf-8"), template.name
