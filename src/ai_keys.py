"""내 AI(Anthropic) API 키: 내 정보에서 등록·바꾸기·지우기.

등록해 두면 AI 를 쓰는 기능(회의록에서 할 일 뽑기, 막 적은 글을 할 일로 정리하기, 보고서 AI
총평)에 내 키를 쓴다.
내 키가 없으면 서버 키(ANTHROPIC_API_KEY)를, 그것도 없으면 AI 기능은 '키를 등록해 주세요'라고
알린다.

키는 DB 에 그대로 두지 않는다. 서버 비밀값(FLASK_SECRET_KEY)에서 용도별로 나눈 두 열쇠로
HMAC-SHA256 키 흐름(무작위 nonce + 카운터)과 XOR 해 감추고, HMAC-SHA256 꼬리표로 바뀌지 않았는지
확인한다
(표준 라이브러리만 쓰는 encrypt-then-MAC). 서버 비밀값이 바뀌면 예전 키는 풀 수 없어 다시
등록해야 한다.
화면·API 에는 끝 네 글자만 보이고, 키는 로그에 남기지 않는다.
"""

import base64
import binascii
import hashlib
import hmac
import secrets
import sqlite3

from src.db import transaction
from src.errors import ValidationError

KEY_PREFIX = "sk-ant-"
MAX_KEY_LEN = 300
SEAL_VERSION = b"k1"
NONCE_LEN = 16
TAG_LEN = 32
HINT_LEN = 4


def clean_key(key: str | None) -> str:
    cleaned = (key or "").strip()
    if not cleaned:
        raise ValidationError("API 키를 붙여 넣어 주세요.")
    if (
        len(cleaned) > MAX_KEY_LEN
        or not cleaned.isascii()
        or any(ch.isspace() for ch in cleaned)
        or not cleaned.startswith(KEY_PREFIX)
    ):
        raise ValidationError(
            f"Anthropic API 키는 '{KEY_PREFIX}' 로 시작해요. 키를 다시 확인해 주세요."
        )
    return cleaned


# --- 감추기·풀기 --------------------------------------------------------------------------
def _subkey(secret: str, purpose: bytes) -> bytes:
    return hmac.new(
        secret.encode("utf-8"), b"sprintboard-ai-key:" + purpose, hashlib.sha256
    ).digest()


def _keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    blocks = bytearray()
    counter = 0
    while len(blocks) < length:
        blocks += hmac.new(key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest()
        counter += 1
    return bytes(blocks[:length])


def _xor(data: bytes, stream: bytes) -> bytes:
    return bytes(left ^ right for left, right in zip(data, stream, strict=True))


def _tag(secret: str, nonce: bytes, body: bytes) -> bytes:
    return hmac.new(_subkey(secret, b"mac"), SEAL_VERSION + nonce + body, hashlib.sha256).digest()


def seal(plain: str, secret: str) -> str:
    data = plain.encode("utf-8")
    nonce = secrets.token_bytes(NONCE_LEN)
    body = _xor(data, _keystream(_subkey(secret, b"enc"), nonce, len(data)))
    return base64.urlsafe_b64encode(SEAL_VERSION + nonce + body + _tag(secret, nonce, body)).decode(
        "ascii"
    )


def unseal(token: str, secret: str) -> str | None:
    """풀 수 없으면(서버 비밀값이 바뀜·값이 망가짐) None."""
    try:
        raw = base64.urlsafe_b64decode(token.encode("ascii"))
    except (ValueError, binascii.Error):
        return None
    head = len(SEAL_VERSION) + NONCE_LEN
    if len(raw) <= head + TAG_LEN or not raw.startswith(SEAL_VERSION):
        return None
    nonce, body, tag = raw[len(SEAL_VERSION) : head], raw[head:-TAG_LEN], raw[-TAG_LEN:]
    if not hmac.compare_digest(tag, _tag(secret, nonce, body)):
        return None
    try:
        return _xor(body, _keystream(_subkey(secret, b"enc"), nonce, len(body))).decode("utf-8")
    except UnicodeDecodeError:
        return None


# --- 내 키 ---------------------------------------------------------------------------------
def save_key(conn: sqlite3.Connection, user_id: int, key: str | None, secret: str) -> dict:
    cleaned = clean_key(key)
    with transaction(conn):
        conn.execute("UPDATE users SET ai_key = ? WHERE id = ?", (seal(cleaned, secret), user_id))
    return key_status(conn, user_id, secret)


def remove_key(conn: sqlite3.Connection, user_id: int) -> None:
    with transaction(conn):
        conn.execute("UPDATE users SET ai_key = NULL WHERE id = ?", (user_id,))


def user_key(conn: sqlite3.Connection, user_id: int, secret: str) -> str | None:
    row = conn.execute("SELECT ai_key FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None or not row["ai_key"]:
        return None
    return unseal(row["ai_key"], secret)


def key_status(conn: sqlite3.Connection, user_id: int, secret: str) -> dict:
    """{registered, hint: 끝 네 글자, broken: 저장은 됐는데 풀 수 없음(서버 비밀값이 바뀜)}"""
    row = conn.execute("SELECT ai_key FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None or not row["ai_key"]:
        return {"registered": False, "hint": None, "broken": False}
    key = unseal(row["ai_key"], secret)
    if key is None:
        return {"registered": True, "hint": None, "broken": True}
    return {"registered": True, "hint": key[-HINT_LEN:], "broken": False}
