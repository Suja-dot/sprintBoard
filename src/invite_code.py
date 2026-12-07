"""초대 코드 (F4): 만들기·정규화·보여 주기와, 틀린 코드 잠금 계산. DB 를 모르는 순수 함수만 둔다.

코드는 말로 불러 주거나 손으로 옮겨 적기도 하므로 헷갈리는 글자(0·O·1·I·L)를 뺀 대문자·숫자
31자에서 고른다. 31^8 ≈ 8.5×10^11 이라 사용자마다 10분에 5번만 틀릴 수 있으면 맞히기는 사실상
불가능하다.
"""

import secrets
from datetime import datetime, timedelta

from src.accounts import next_failure_state
from src.errors import ValidationError

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CODE_LENGTH = 8
GROUP_SIZE = 4  # 화면에는 네 글자씩 하이픈으로 나눠 ABCD-EFGH
SEPARATORS = ("-", " ", "\t")
FAILURE_WINDOW = timedelta(
    minutes=10
)  # 처음 틀린 때부터 이 안에 한도(로그인과 같은 5번)만큼 틀리면 잠근다
LOCK_MINUTES = 10
BAD_FORMAT_MSG = f"초대 코드는 {CODE_LENGTH}자예요. 받은 코드를 그대로 넣어 주세요."


def new_code() -> str:
    """정규화한 새 코드(하이픈 없는 8자). 맞히기 어렵게 secrets 로 고른다."""
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))


def normalize(text: str | None) -> str:
    """사람이 넣은 코드를 비교할 모양으로: 대문자로 바꾸고 하이픈·공백을 지운다.

    8자가 아니거나 코드에 없는 글자가 있으면 ValidationError. 형식이 틀린 입력은 어떤 코드와도
    맞을 수 없으므로 틀린 횟수로 세지 않는다(부르는 쪽).
    """
    cleaned = (text or "").upper()
    for separator in SEPARATORS:
        cleaned = cleaned.replace(separator, "")
    if len(cleaned) != CODE_LENGTH or any(letter not in ALPHABET for letter in cleaned):
        raise ValidationError(BAD_FORMAT_MSG)
    return cleaned


def display(code: str) -> str:
    """정규화한 코드를 화면에 보이는 모양(ABCD-EFGH)으로."""
    return f"{code[:GROUP_SIZE]}-{code[GROUP_SIZE:]}"


def next_failure(
    count: int, window_start: str | None, now: datetime
) -> tuple[int, str | None, str | None]:
    """틀린 코드 한 번을 더한 (count, window_start, locked_until).

    여기서는 10분 창만 맡는다: 처음 틀린 때부터 10분이 지나면 새로 센다. 몇 번에 잠글지와 잠금
    시각은 로그인과 같은 규칙(accounts.next_failure_state)으로 정하고, 잠그면 창도 비운다.
    맞는 코드를 넣어도 횟수를 지우지 않는다 — 지우면 맞는 코드 하나로 횟수를 되돌려 가며 남의 코드를
    계속 맞혀 볼 수 있다.
    """
    started = datetime.fromisoformat(window_start) if window_start else None
    if started is None or now - started >= FAILURE_WINDOW:
        count, started = 0, now
    new_count, locked_until = next_failure_state(count, now, LOCK_MINUTES)
    if locked_until:
        return new_count, None, locked_until
    return new_count, started.isoformat(timespec="seconds"), None
