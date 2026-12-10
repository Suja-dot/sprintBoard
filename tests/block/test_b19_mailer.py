"""B19 mailer 블록 시험: 공개 인터페이스(send, send_reset_mail)로 SMTP 까지 가는 길.

SMTP 서버만 가짜로 바꾸고, 메일 만들기·링크·보내는 사람 설정은 실제 코드를 쓴다.
"""

import smtplib
from dataclasses import replace

import pytest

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
SSL_PORT = 465
TOKEN = "t0k-abc"  # noqa: S105 - 시험용 값


class FakeSmtp:
    """smtplib.SMTP 대신. 보낸 메일과 닫힘 여부를 클래스에 모은다."""

    sent: list = []
    closed: list = []
    fail_login = False
    fail_tls = False

    def __init__(self, host, port, **_kwargs):
        self.address = (host, port)

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        FakeSmtp.closed.append(self.address)
        return False

    def close(self):
        FakeSmtp.closed.append(self.address)

    def starttls(self, **_kwargs):
        if FakeSmtp.fail_tls:
            raise smtplib.SMTPNotSupportedError("no tls")

    def login(self, _user, _password):
        if FakeSmtp.fail_login:
            raise smtplib.SMTPAuthenticationError(535, b"no")

    def send_message(self, message):
        FakeSmtp.sent.append(message)


@pytest.fixture
def fake_smtp(monkeypatch):
    monkeypatch.setattr(smtplib, "SMTP", FakeSmtp)
    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeSmtp)
    FakeSmtp.sent, FakeSmtp.closed = [], []
    FakeSmtp.fail_login = FakeSmtp.fail_tls = False
    return FakeSmtp


def ready(tmp_path, **changes):
    values = {"smtp": SMTP, "public_url": "https://school.example", **changes}
    return replace(make_settings(tmp_path), **values)


def test_send_reset_mail_sends_link_from_sender(tmp_path, fake_smtp):
    mailer.send_reset_mail(ready(tmp_path), "kim@example.com", TOKEN, "김씨")
    [message] = fake_smtp.sent
    assert message["From"] == SMTP.sender and message["To"] == "kim@example.com"
    assert f"https://school.example/reset?token={TOKEN}" in message.get_content()
    assert fake_smtp.closed == [(SMTP.host, SMTP.port)]


def test_ssl_port_uses_smtp_ssl(tmp_path, fake_smtp, monkeypatch):
    used = []
    def fake_ssl(*args, **_kwargs):
        used.append(args)
        return FakeSmtp(*args)

    monkeypatch.setattr(smtplib, "SMTP_SSL", fake_ssl)
    settings = ready(tmp_path, smtp=replace(SMTP, port=SSL_PORT))
    mailer.send_reset_mail(settings, "k@example.com", TOKEN, "김")
    assert used == [(SMTP.host, SSL_PORT)] and len(fake_smtp.sent) == 1


def test_login_failure_logs_kind_only(tmp_path, fake_smtp, caplog):
    fake_smtp.fail_login = True
    mailer.send_reset_mail(ready(tmp_path), "k@example.com", TOKEN, "김")
    assert fake_smtp.sent == []
    assert "SMTPAuthenticationError" in caplog.text
    assert "k@example.com" not in caplog.text and TOKEN not in caplog.text


def test_starttls_failure_closes_connection(tmp_path, fake_smtp, caplog):
    fake_smtp.fail_tls = True
    mailer.send_reset_mail(ready(tmp_path), "k@example.com", TOKEN, "김")
    assert fake_smtp.sent == [] and fake_smtp.closed == [(SMTP.host, SMTP.port)]
    assert "SMTPNotSupportedError" in caplog.text


def test_without_settings_nothing_is_sent(tmp_path, fake_smtp, caplog):
    mailer.send_reset_mail(make_settings(tmp_path), "k@example.com", TOKEN, "김")
    mailer.send_reset_mail(ready(tmp_path, public_url=None), "k@example.com", TOKEN, "김")
    assert fake_smtp.sent == []
    assert "보내지 않음" in caplog.text
