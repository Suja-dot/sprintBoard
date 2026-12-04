"""B1 config: 환경변수와 ports.json 을 읽는 유일한 모듈."""

import json
import os
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

REQUEST_DIR = Path(__file__).resolve().parents[1]
PORTS_FILE = REQUEST_DIR / "ports.json"
REQUIRED = ("FLASK_SECRET_KEY",)
DEFAULT_DB_PATH = "instance/sprintboard.db"
DEFAULT_TZ = "Asia/Seoul"
DEFAULT_LLM_MODEL = "claude-haiku-5-5"
TRUE_WORDS = ("true", "1", "yes")
FALSE_WORDS = ("false", "0", "no", "")


@dataclass(frozen=True)
class Settings:
    secret_key: str
    db_path: Path
    tz: ZoneInfo
    cookie_secure: bool
    anthropic_api_key: str | None
    llm_model: str
    port: int

    def today(self) -> date:
        return datetime.now(self.tz).date()


def parse_bool(name: str, raw: str) -> bool:
    value = raw.strip().lower()
    if value in TRUE_WORDS:
        return True
    if value in FALSE_WORDS:
        return False
    raise SystemExit(f"환경변수 {name} 는 true 또는 false 여야 합니다 (현재: {raw!r})")


def parse_tz(raw: str) -> ZoneInfo:
    try:
        return ZoneInfo(raw)
    except (ZoneInfoNotFoundError, ValueError) as err:
        raise SystemExit(f"환경변수 SPRINTBOARD_TZ 시간대를 찾을 수 없습니다: {raw!r}") from err


def read_port(ports_file: Path = PORTS_FILE) -> int:
    override = os.getenv("FRONTEND_PORT")
    if override:
        if not override.isdigit():
            raise SystemExit(f"환경변수 FRONTEND_PORT 는 숫자여야 합니다 (현재: {override!r})")
        return int(override)
    return int(json.loads(ports_file.read_text(encoding="utf-8"))["frontend"])


def resolve_db_path(raw: str) -> Path:
    path = Path(raw)
    return path if path.is_absolute() else REQUEST_DIR / path


def load_settings(*, use_dotenv: bool = True) -> Settings:
    if use_dotenv:
        load_dotenv(REQUEST_DIR / ".env")
    missing = [name for name in REQUIRED if not os.getenv(name)]
    if missing:
        raise SystemExit(f"환경변수 누락: {', '.join(missing)} (.env.example 참고)")
    return Settings(
        secret_key=os.environ["FLASK_SECRET_KEY"],
        db_path=resolve_db_path(os.getenv("SPRINTBOARD_DB_PATH") or DEFAULT_DB_PATH),
        tz=parse_tz(os.getenv("SPRINTBOARD_TZ") or DEFAULT_TZ),
        cookie_secure=parse_bool(
            "SPRINTBOARD_COOKIE_SECURE", os.getenv("SPRINTBOARD_COOKIE_SECURE", "")
        ),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY") or None,
        llm_model=os.getenv("SPRINTBOARD_LLM_MODEL") or DEFAULT_LLM_MODEL,
        port=read_port(),
    )
