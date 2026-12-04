"""B1 config 블록 시험: 환경변수만으로 Settings 를 만든다(실제 환경변수 파일에 의존하지 않음)."""

from zoneinfo import ZoneInfo

from src.config import load_settings


def test_settings_from_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("FLASK_SECRET_KEY", "s3cret")
    monkeypatch.setenv("SPRINTBOARD_DB_PATH", str(tmp_path / "x.db"))
    monkeypatch.setenv("SPRINTBOARD_TZ", "UTC")
    monkeypatch.setenv("SPRINTBOARD_COOKIE_SECURE", "true")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    monkeypatch.delenv("SPRINTBOARD_LLM_MODEL", raising=False)
    monkeypatch.setenv("FRONTEND_PORT", "5106")
    settings = load_settings(use_dotenv=False)
    assert settings.secret_key == "s3cret"  # noqa: S105 - 시험용 값
    assert settings.db_path == tmp_path / "x.db"
    assert settings.tz == ZoneInfo("UTC")
    assert settings.cookie_secure is True
    assert settings.anthropic_api_key is None
    assert settings.llm_model == "claude-haiku-5-5"
    assert settings.port == 5106


def test_defaults(monkeypatch):
    monkeypatch.setenv("FLASK_SECRET_KEY", "k")
    for name in (
        "SPRINTBOARD_DB_PATH",
        "SPRINTBOARD_TZ",
        "SPRINTBOARD_COOKIE_SECURE",
        "ANTHROPIC_API_KEY",
        "FRONTEND_PORT",
    ):
        monkeypatch.delenv(name, raising=False)
    settings = load_settings(use_dotenv=False)
    assert settings.db_path.name == "sprintboard.db"
    assert settings.tz == ZoneInfo("Asia/Seoul")
    assert settings.cookie_secure is False
    assert settings.port == 5006
