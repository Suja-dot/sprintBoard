"""B1 config 단위 시험: 환경변수 해석."""

import json
from zoneinfo import ZoneInfo

import pytest

from src import config


def test_missing_required_exits(monkeypatch):
    monkeypatch.delenv("FLASK_SECRET_KEY", raising=False)
    with pytest.raises(SystemExit, match="FLASK_SECRET_KEY"):
        config.load_settings(use_dotenv=False)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("true", True), ("TRUE", True), ("1", True), ("false", False), ("", False), ("no", False)],
)
def test_parse_bool(raw, expected):
    assert config.parse_bool("X", raw) is expected


def test_parse_bool_rejects_other_words():
    with pytest.raises(SystemExit, match="true 또는 false"):
        config.parse_bool("X", "maybe")


def test_parse_tz_invalid_exits():
    with pytest.raises(SystemExit, match="시간대"):
        config.parse_tz("Mars/Base")


def test_parse_tz_valid():
    assert config.parse_tz("Asia/Seoul") == ZoneInfo("Asia/Seoul")


def test_read_port_from_file(tmp_path, monkeypatch):
    monkeypatch.delenv("FRONTEND_PORT", raising=False)
    ports = tmp_path / "ports.json"
    ports.write_text(json.dumps({"frontend": 5123}), encoding="utf-8")
    assert config.read_port(ports) == 5123


def test_frontend_port_env_wins(tmp_path, monkeypatch):
    monkeypatch.setenv("FRONTEND_PORT", "5999")
    assert config.read_port(tmp_path / "없는파일.json") == 5999


def test_frontend_port_env_must_be_number(monkeypatch):
    monkeypatch.setenv("FRONTEND_PORT", "abc")
    with pytest.raises(SystemExit, match="FRONTEND_PORT"):
        config.read_port()


def test_relative_db_path_is_under_request_dir():
    assert config.resolve_db_path("instance/x.db") == config.REQUEST_DIR / "instance/x.db"


def test_absolute_db_path_kept(tmp_path):
    assert config.resolve_db_path(str(tmp_path / "a.db")) == tmp_path / "a.db"
