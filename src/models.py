"""블록 사이에 주고받는 입력 묶음. 인자가 5개를 넘지 않게 선택 값을 여기로 모은다."""

from dataclasses import dataclass
from datetime import date

PRIORITY_HIGH = 1
PRIORITY_NORMAL = 2
PRIORITY_LOW = 3


@dataclass(frozen=True)
class UserChanges:
    is_active: bool | None = None
    is_admin: bool | None = None
    new_password: str | None = None


@dataclass(frozen=True)
class ProjectChanges:
    name: str | None = None
    room_theme: str | None = None
    owner_ids: tuple[int, ...] | None = None


@dataclass(frozen=True)
class SprintPlan:
    end_date: date
    start_date: date | None = None
    carry_over: bool = True


@dataclass(frozen=True)
class TaskDraft:
    title: str
    description: str = ""
    priority: int = PRIORITY_NORMAL
    requester: str = "user"  # "user" | "all"
    minutes_id: int | None = None


@dataclass(frozen=True)
class TaskEdit:
    version: int
    title: str | None = None
    description: str | None = None


@dataclass(frozen=True)
class MoveRequest:
    to_status: str
    priority: int | None = None
    assignee_id: int | None = None
    result: str | None = None
    position: float | None = None


@dataclass(frozen=True)
class Candidate:
    title: str
    priority: int = PRIORITY_NORMAL
    source_line: int | None = None


@dataclass(frozen=True)
class MinutesUpload:
    filename: str
    text: str
    candidates: tuple[Candidate, ...]
    parser: str = "rule"  # "rule" | "llm"


@dataclass(frozen=True)
class MemoDraft:
    text: str
    anonymous: bool = True
    color: str | None = None
