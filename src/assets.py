"""정적 파일 판 주소 (9차 고침, DESIGN B9 '정적 파일 판 주소').

Cloudflare 가 `/static/*` 에 브라우저 캐시 4시간을 붙여, 서버를 고쳐도 새 HTML 에 예전 CSS·JS 가
섞였다. 정적 파일 내용으로 만든 판 번호를 경로에 넣어(`/static/v/<판>/…`) 파일이 바뀌면 주소도
바뀌게 한다. 경로에 넣었으므로 JS 모듈의 상대 import 와 CSS 의 상대 url() 도 같은 판을 따라간다.
"""

import hashlib
import re
from pathlib import Path

from flask import Flask, Response, abort, current_app, send_from_directory, url_for

VERSION_LENGTH = 12
VERSIONED_ENDPOINT = "versioned_static"
ONE_YEAR_SECONDS = 365 * 24 * 60 * 60
IMMUTABLE = f"public, max-age={ONE_YEAR_SECONDS}, immutable"
# 판 없는 예전 주소(JS 안의 절대 그림 주소 등)에 Flask 가 붙이는 값. 늘 ETag 로 다시 확인한다
REVALIDATE = "no-cache"
NOT_FOUND = 404
VERSION_PATTERN = re.compile(rf"[0-9a-f]{{{VERSION_LENGTH}}}")


def asset_version(static_dir: Path) -> str:
    """static 아래 모든 파일의 상대 경로와 내용으로 만든 판 번호 (16진수 12자)."""
    digest = hashlib.sha256()
    for path in sorted(item for item in static_dir.rglob("*") if item.is_file()):
        digest.update(path.relative_to(static_dir).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()[:VERSION_LENGTH]


def _serve_versioned(version: str, filename: str) -> Response:
    # 판 번호가 지금과 달라도 지금 파일을 준다 (예전 HTML 이 남아 있어도 깨지지 않게).
    # 판 꼴이 아닌 값은 막는다 (아무 글자마다 CDN 캐시 칸이 새로 생기지 않게)
    if not VERSION_PATTERN.fullmatch(version):
        abort(NOT_FOUND)
    response = send_from_directory(current_app.static_folder, filename)
    response.headers["Cache-Control"] = IMMUTABLE
    return response


def register_assets(app: Flask) -> None:
    """판 주소 라우트와 템플릿 전역 `asset_url(filename)` 을 붙인다."""
    version = asset_version(Path(app.static_folder))
    app.add_url_rule(
        f"{app.static_url_path}/v/<version>/<path:filename>",
        VERSIONED_ENDPOINT,
        _serve_versioned,
    )
    app.jinja_env.globals["asset_url"] = lambda filename: url_for(
        VERSIONED_ENDPOINT, version=version, filename=filename
    )
