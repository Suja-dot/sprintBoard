"""B21 room 의 쉼터 바닥 자리 계산 (2026-12-13 8차 2단계, F87). DB 를 모르는 순수 함수만 둔다.

쉼터 바닥은 가로 LOUNGE_COLS × 세로 LOUNGE_ROWS 칸(한 칸 = 1rem = 가구 그림 4픽셀)이다.
가구는 왼쪽 위 칸(x, y)부터 너비 w × 깊이 d 칸을 차지한다.
"""

from dataclasses import dataclass

from src.errors import ValidationError

LOUNGE_COLS = 64
LOUNGE_ROWS = 12
AUTO_GAP = 1  # 빈자리를 저절로 고를 때 다른 가구와 띄우는 칸 (사이로 사람이 지나가게)
FRONT = "front"
FACINGS = (FRONT, "right", "left")  # 8차 F92: 앞모습, 옆모습(오른쪽 보기), 옆모습 거울(왼쪽 보기)
OUTSIDE_MSG = "{name}이(가) 쉼터 바닥 밖으로 나가요."
OVERLAP_MSG = "{first}와(과) {second}이(가) 겹쳐요."


@dataclass(frozen=True)
class Box:
    """가구 하나가 차지한 칸: 왼쪽 위 (x, y), 너비 w, 깊이 d."""

    x: int
    y: int
    w: int
    d: int


def overlaps(first: Box, second: Box, gap: int = 0) -> bool:
    """두 칸 묶음이 겹치는지.

    gap 이 있으면 그만큼 띄우지 않은 것도 겹침으로 본다(맞닿음은 gap 0 에서 괜찮다).
    """
    return (
        first.x < second.x + second.w + gap
        and second.x < first.x + first.w + gap
        and first.y < second.y + second.d + gap
        and second.y < first.y + first.d + gap
    )


def turned(size: tuple[int, int], facing: str) -> tuple[int, int]:
    """방향에 따른 (너비, 깊이). 옆으로 돌리면 가로·세로가 바뀐다 (소파 7×3 → 3×7)."""
    width, depth = size
    return size if facing == FRONT else (depth, width)


def inside(box: Box) -> bool:
    """쉼터 바닥 안에 다 들어가는지."""
    return (
        box.x >= 0 and box.x + box.w <= LOUNGE_COLS and box.y >= 0 and box.y + box.d <= LOUNGE_ROWS
    )


def free_spot(taken: list[Box], size: tuple[int, int]) -> tuple[int, int] | None:
    """위 줄부터, 같은 줄이면 왼쪽부터 첫 빈자리. 다른 가구와 AUTO_GAP 칸 띄운다. 없으면 None."""
    width, depth = size
    for y in range(LOUNGE_ROWS - depth + 1):
        for x in range(LOUNGE_COLS - width + 1):
            box = Box(x, y, width, depth)
            if not any(overlaps(box, other, AUTO_GAP) for other in taken):
                return x, y
    return None


def check_layout(boxes: dict[str, Box]) -> None:
    """이름 → 칸 묶음. 바닥 밖이거나 서로 겹치면 어느 것인지 이름을 넣어 ValidationError."""
    names = list(boxes)
    for name in names:
        if not inside(boxes[name]):
            raise ValidationError(OUTSIDE_MSG.format(name=name))
    for index, first in enumerate(names):
        for second in names[index + 1 :]:
            if overlaps(boxes[first], boxes[second]):
                raise ValidationError(OVERLAP_MSG.format(first=first, second=second))
