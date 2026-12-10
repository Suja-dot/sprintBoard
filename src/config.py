"""B1 config: 환경변수와 ports.json 을 읽는 유일한 모듈."""

import json
import os
from dataclasses import dataclass, field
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
DEFAULT_SMTP_PORT = 587
URL_SCHEMES = ("http://", "https://")


@dataclass(frozen=True)
class SmtpSettings:
    """비밀번호 찾기 메일을 보내는 계정 (B19 mailer). 하나라도 빠지면 메일 기능은 꺼진다."""

    host: str
    port: int
    user: str
    password: str = field(repr=False)
    sender: str


@dataclass(frozen=True)
class Settings:
    secret_key: str
    db_path: Path
    tz: ZoneInfo
    cookie_secure: bool
    anthropic_api_key: str | None
    llm_model: str
    port: int
    public_url: str | None = None  # 메일 속 링크의 주소 (F26). 요청 주소를 믿지 않으려고 따로 둔다
    smtp: SmtpSettings | None = None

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


def parse_public_url(raw: str | None) -> str | None:
    value = (raw or "").strip().rstrip("/")
    if not value:
        return None
    if not value.startswith(URL_SCHEMES) or any(ch.isspace() for ch in value):
        raise SystemExit(
            "환경변수 SPRINTBOARD_PUBLIC_URL 은 http:// 또는 https:// 주소여야 합니다"
            f" (현재: {raw!r})"
        )
    return value


def read_smtp() -> SmtpSettings | None:
    values = {
        "host": os.getenv("SPRINTBOARD_SMTP_HOST", "").strip(),
        "user": os.getenv("SPRINTBOARD_SMTP_USER", "").strip(),
        "password": os.getenv("SPRINTBOARD_SMTP_PASSWORD", ""),
        "sender": os.getenv("SPRINTBOARD_MAIL_FROM", "").strip(),
    }
    if not all(values.values()):
        return None
    raw_port = os.getenv("SPRINTBOARD_SMTP_PORT", "").strip() or str(DEFAULT_SMTP_PORT)
    if not raw_port.isdigit():
        raise SystemExit(f"환경변수 SPRINTBOARD_SMTP_PORT 는 숫자여야 합니다 (현재: {raw_port!r})")
    return SmtpSettings(port=int(raw_port), **values)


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
        public_url=parse_public_url(os.getenv("SPRINTBOARD_PUBLIC_URL")),
        smtp=read_smtp(),
    )
