"""B19 mailer 단위 시험: 재설정 메일 모양, 링크, 메일 기능이 켜지는 조건."""

from dataclasses import replace

from src import mailer
from src.config import SmtpSettings
from tests.conftest import make_settings

SMTP = SmtpSettings(
    host="smtp.example.com",
    port=587,
    user="bot@example.com",
    password="pw",  # noqa: S106 - 시험용 값
    sender="TeamSchool <bot@example.com>",
)
LINK = "https://school.example.com/reset?token=abc"


def ready_settings(tmp_path):
    return replace(make_settings(tmp_path), smtp=SMTP, public_url="https://school.example.com")


def test_reset_mail_is_plain_text_with_link():
    message = mailer.reset_mail("kim@example.com", LINK, "김씨")
    assert message["Subject"] == mailer.RESET_SUBJECT
    assert message["To"] == "kim@example.com"
    assert message.get_content_type() == "text/plain"
    body = message.get_content()
    assert LINK in body and "김씨" in body and "30분" in body


def test_reset_link():
    assert mailer.reset_link("https://a.example", "t0k") == "https://a.example/reset?token=t0k"


def test_mail_ready_needs_smtp_and_public_url(tmp_path, monkeypatch):
    monkeypatch.setattr(mailer, "RESET_BY_MAIL_OPEN", True)
    base = make_settings(tmp_path)
    assert mailer.mail_ready(base) is False
    assert mailer.mail_ready(replace(base, smtp=SMTP)) is False
    assert mailer.mail_ready(replace(base, public_url="https://a.example")) is False
    assert mailer.mail_ready(ready_settings(tmp_path)) is True


def test_mail_ready_false_while_closed(tmp_path):
    """2026-12-10 사용자 결정으로 닫혀 있는 동안은 설정이 다 있어도 보내지 않는다.

    다시 열 때(설계 재승인 뒤) 이 시험을 지운다."""
    assert mailer.RESET_BY_MAIL_OPEN is False
    assert mailer.mail_ready(ready_settings(tmp_path)) is False
