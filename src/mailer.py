"""B19 mailer: 비밀번호 재설정 메일 만들기·보내기 (F26).

보내는 계정은 B1 설정(SPRINTBOARD_SMTP_*)에서만 받는다. 실패는 로그에 종류만 남기고
(주소·링크·비밀번호는 남기지 않음) 부른 쪽에 알리지 않는다 — 화면은 주소 등록 여부와 상관없이
늘 같은 안내를 하기 때문이다.
"""

import logging
import smtplib
import ssl
from email.message import EmailMessage

from src.config import Settings, SmtpSettings

log = logging.getLogger(__name__)

SMTP_SSL_PORT = 465
SMTP_TIMEOUT_S = 15
RESET_SUBJECT = "[TeamSchool] 비밀번호 다시 정하기"
# 2026-12-10 사용자 결정: 메일로 비밀번호 찾기는 임시로 닫는다. 메일 설정을 넣어도 실수로 열리지
# 않게 환경변수가 아닌 코드 상수로 둔다. 다시 열 때는 True 로 (설계 재승인).
RESET_BY_MAIL_OPEN = False


def mail_ready(settings: Settings) -> bool:
    """기능이 열려 있고 메일 계정·링크에 쓸 공개 주소가 모두 있어야 찾기 메일을 보낸다."""
    return RESET_BY_MAIL_OPEN and settings.smtp is not None and settings.public_url is not None


def reset_link(public_url: str, token: str) -> str:
    return f"{public_url}/reset?token={token}"


def reset_mail(to: str, link: str, display_name: str) -> EmailMessage:
    """글 본문만 있는 메일 (HTML 아님). 보내는 주소는 send 가 설정에서 붙인다."""
    message = EmailMessage()
    message["Subject"] = RESET_SUBJECT
    message["To"] = to
    message.set_content(
        f"{display_name} 님, 안녕하세요.\n\n"
        "TeamSchool 비밀번호를 다시 정하려면 아래 링크를 30분 안에 열어 주세요.\n"
        "링크는 한 번만 쓸 수 있어요.\n\n"
        f"{link}\n\n"
        "비밀번호 찾기를 하지 않았다면 이 메일은 지워도 돼요. 비밀번호는 그대로예요.\n"
    )
    return message


def _open(smtp: SmtpSettings) -> smtplib.SMTP:
    context = ssl.create_default_context()
    if smtp.port == SMTP_SSL_PORT:
        return smtplib.SMTP_SSL(smtp.host, smtp.port, timeout=SMTP_TIMEOUT_S, context=context)
    client = smtplib.SMTP(smtp.host, smtp.port, timeout=SMTP_TIMEOUT_S)
    try:
        client.starttls(context=context)
    except (smtplib.SMTPException, OSError):
        client.close()  # with 밖이라 여기서 닫지 않으면 연결이 남는다
        raise
    return client


def send(settings: Settings, message: EmailMessage) -> None:
    """보낸다. 설정이 없거나 실패하면 로그에 종류만 남긴다(부른 쪽 화면은 늘 같은 안내)."""
    if settings.smtp is None:
        log.warning("비밀번호 찾기 메일 설정이 없어 보내지 않음")
        return
    del message["From"]
    message["From"] = settings.smtp.sender
    try:
        with _open(settings.smtp) as client:
            client.login(settings.smtp.user, settings.smtp.password)
            client.send_message(message)
    except (smtplib.SMTPException, OSError) as err:
        log.warning("비밀번호 찾기 메일 보내기 실패: %s", type(err).__name__)


def send_reset_mail(settings: Settings, to: str, token: str, display_name: str) -> None:
    """재설정 링크(공개 주소 + 토큰)를 담은 메일을 보낸다. 라우트가 백그라운드 스레드에서 부른다."""
    if settings.public_url is None:
        log.warning("공개 주소(SPRINTBOARD_PUBLIC_URL)가 없어 비밀번호 찾기 메일을 보내지 않음")
        return
    send(settings, reset_mail(to, reset_link(settings.public_url, token), display_name))
