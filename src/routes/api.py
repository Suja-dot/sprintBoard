"""로비·복도·보드·포스트잇·댓글·회의록·메모판·담당자 관리(초대 코드) API."""

from flask import Blueprint, jsonify, request

from src import board, coins, comments, memos, presence, projects, room, sprints, task_ai
from src.db import utc_now
from src.errors import ValidationError
from src.minutes import service as minutes
from src.models import (
    Candidate,
    MemoDraft,
    MinutesUpload,
    MoveRequest,
    SprintPlan,
    TaskDraft,
    TaskEdit,
)
from src.routes.account_api import character_json
from src.routes.common import (
    conn,
    get_bool,
    get_date,
    get_float,
    get_int,
    get_str,
    json_body,
    login_api,
    me,
    my_ai_key,
    settings,
)

bp = Blueprint("board_api", __name__)


# --- 로비 ---------------------------------------------------------------------------------
@bp.get("/api/lobby")
@login_api
def lobby():
    """내 교실 목록(관리자는 모든 교실)과, 복도에 서 있을 내 캐릭터."""
    user = me()
    return jsonify(
        {
            "rooms": projects.list_lobby(conn(), user.id),
            "me": {"name": user.display_name, "character": character_json(user.id)},
        }
    )


@bp.post("/api/projects")
@login_api
def create_project():
    """가입한 누구나 새 방(교실)을 만든다. 만든 사람이 그 방 담당자가 된다."""
    project = projects.create_project(conn(), me().id, get_str(json_body(), "name"))
    return jsonify({"project": {"id": project["id"], "name": project["name"]}}), 201


@bp.delete("/api/projects/<int:project_id>")
@login_api
def delete_project(project_id: int):
    """관리자나 그 방 담당자만. 본문의 confirm_name 이 방 이름과 같아야 한다."""
    body = json_body()
    projects.delete_project(conn(), me().id, project_id, get_str(body, "confirm_name"))
    return jsonify({"ok": True})


@bp.post("/api/join")
@login_api
def join():
    """초대 코드 {"code"} 로 참여한다. 맞으면 그 교실 id (이미 참여 중이어도 같은 id)."""
    code = get_str(json_body(), "code")
    return jsonify({"project_id": projects.join_by_code(conn(), me().id, code, utc_now())})


# --- 복도에 함께 있기 (F25) ------------------------------------------------------------------
@bp.post("/api/hall/here")
@login_api
def hall_here():
    """복도·매점 화면이 3초마다 보내는 신호 {place?, browsing?}. 같은 곳의 다른 사람들을 돌려준다.

    본문이 없으면 지금처럼 복도 (4차 F56 전 화면과 같은 계약).
    """
    user_id = me().id
    body = request.get_json(silent=True) or {}
    if not isinstance(body, dict):
        raise ValidationError("요청 본문은 JSON 객체여야 해요.")
    here = presence.Here(
        place=get_str(body, "place", required=False) or presence.PLACE_HALL,
        browsing=get_bool(body, "browsing", False),
    )
    presence.hall_here(conn(), user_id, utc_now(), here)
    return jsonify({"people": presence.hall_people(conn(), user_id, utc_now(), here.place)})


@bp.post("/api/hall/leave")
@login_api
def hall_leave():
    """교실 문·계단으로 떠날 때 (화면은 fetch keepalive 로 보내고 답을 기다리지 않는다)."""
    presence.hall_leave(conn(), me().id)
    return jsonify({"ok": True})


# --- 보드 ---------------------------------------------------------------------------------
def _board_json(project_id: int, sprint_id: int | None) -> dict:
    user_id = me().id
    if sprint_id is None:
        current = sprints.current_sprint(conn(), project_id)
        sprint_id = current["id"] if current else None
    elif sprints.get_sprint(conn(), sprint_id)["project_id"] != project_id:
        raise ValidationError("이 방의 스프린트가 아니에요.")
    data = (
        board.get_board(conn(), user_id, sprint_id, settings().today())
        if sprint_id
        else board.empty_board(conn(), user_id, project_id)
    )
    spots = presence.writer_spots(conn(), project_id)
    for member in data["members"]:
        member["character"] = character_json(member["id"])
        member["writing"] = spots.get(member["id"])  # "memo"(메모판 앞)·"task"(화이트보드 앞)·None
    data["me"]["character"] = character_json(user_id)
    data["memos"] = memos.list_memos(conn(), user_id, project_id)
    data["decor"] = room.decor_of(conn(), project_id)  # 교실에 놓인 가구·바닥과 벽 (F40~F44)
    data["pets"] = room.pets_in_room(conn(), project_id)  # 참여자들이 데려온 동물 (F54)
    data["can_manage"] = projects.can_manage(conn(), user_id, project_id)
    data["llm_available"] = bool(my_ai_key())  # 내 키나 서버 키가 있으면 AI 기능을 쓸 수 있다
    return data


@bp.get("/api/projects/<int:project_id>/board")
@login_api
def get_board(project_id: int):
    return jsonify(_board_json(project_id, request.args.get("sprint", type=int)))


@bp.get("/api/projects/<int:project_id>/board/version")
@login_api
def get_version(project_id: int):
    version = board.board_version(conn(), me().id, project_id)
    # 창을 닫아 소식이 끊긴 '쓰는 중'(메모·할 일)은 여기서 거두고, 거뒀으면 올라간 버전을 알린다.
    if presence.expire_writers(conn(), project_id):
        version = board.board_version(conn(), me().id, project_id)
    return jsonify({"version": version})


# --- 포스트잇 ------------------------------------------------------------------------------
@bp.post("/api/sprints/<int:sprint_id>/tasks")
@login_api
def create_task(sprint_id: int):
    body = json_body()
    draft = TaskDraft(
        title=get_str(body, "title"),
        description=get_str(body, "description", required=False) or "",
        priority=get_int(body, "priority"),
    )
    return jsonify({"task": board.create_task(conn(), me().id, sprint_id, draft)}), 201


@bp.post("/api/sprints/<int:sprint_id>/tasks/organize")
@login_api
def organize_tasks(sprint_id: int):
    """막 적은 글 {"text"} 를 할 일 후보로 정리한다. 붙이지는 않는다(사람이 고르고 고친 뒤
    /tasks/bulk).

    내 키(없으면 서버 키)로 AI 를 부르고, 키가 없거나 AI 가 안 되면 한 줄을 할 일 하나로 나눈다.
    """
    board.require_editable_sprint(conn(), me().id, sprint_id)
    text = (get_str(json_body(), "text") or "").strip()
    if not text:
        raise ValidationError("정리할 글을 적어 주세요.")
    if len(text) > task_ai.MAX_TEXT:
        raise ValidationError(f"한 번에 {task_ai.MAX_TEXT}자까지 정리할 수 있어요.")
    model = settings().llm_model
    ideas, reason = minutes.run_llm(
        settings(),
        lambda client: task_ai.organize_llm(text, client, model),
        "할 일 정리",
        my_ai_key(),
    )
    used = "llm" if ideas is not None else "lines"
    if ideas is None:
        ideas = task_ai.organize_lines(text)
    return jsonify(
        {
            "candidates": [idea.as_dict() for idea in ideas],
            "used": used,
            "reason": f"{reason}. 한 줄을 할 일 하나로 나눴어요." if reason else None,
        }
    )


@bp.post("/api/sprints/<int:sprint_id>/tasks/bulk")
@login_api
def create_tasks(sprint_id: int):
    """정리한 후보 {"items": [{title, description, priority}]} 를 한꺼번에 붙인다."""
    items = json_body().get("items")
    if not isinstance(items, list):
        raise ValidationError("'items' 목록이 필요해요.")
    drafts = []
    for item in items:
        if not isinstance(item, dict):
            raise ValidationError("할 일 항목 형식이 올바르지 않아요.")
        drafts.append(
            TaskDraft(
                title=get_str(item, "title"),
                description=get_str(item, "description", required=False) or "",
                priority=get_int(item, "priority"),
            )
        )
    return jsonify({"tasks": board.create_tasks(conn(), me().id, sprint_id, drafts)}), 201


@bp.patch("/api/tasks/<int:task_id>")
@login_api
def edit_task(task_id: int):
    body = json_body()
    edit = TaskEdit(
        version=get_int(body, "version"),
        title=get_str(body, "title", required=False),
        description=get_str(body, "description", required=False),
    )
    return jsonify({"task": board.edit_task(conn(), me().id, task_id, edit)})


@bp.post("/api/tasks/<int:task_id>/move")
@login_api
def move_task(task_id: int):
    body = json_body()
    req = MoveRequest(
        to_status=get_str(body, "to_status"),
        priority=get_int(body, "priority", required=False),
        assignee_id=get_int(body, "assignee_id", required=False),
        result=get_str(body, "result", required=False),
        position=get_float(body, "position"),
    )
    task = board.move_task(conn(), me().id, task_id, req, get_int(body, "version"))
    # 완료하면 코인이 늘 수 있어 내 코인 수를 함께 돌려준다 (위 막대의 코인 칸)
    return jsonify({"task": task, "coins": coins.coins_of(conn(), me().id)})


@bp.post("/api/tasks/<int:task_id>/discard")
@login_api
def discard_task(task_id: int):
    body = json_body()
    task = board.discard_task(
        conn(), me().id, task_id, get_str(body, "reason", required=False), get_int(body, "version")
    )
    return jsonify({"task": task})


@bp.post("/api/tasks/<int:task_id>/restore")
@login_api
def restore_task(task_id: int):
    return jsonify({"task": board.restore_task(conn(), me().id, task_id)})


@bp.get("/api/tasks/<int:task_id>/history")
@login_api
def task_history(task_id: int):
    return jsonify({"history": board.task_history(conn(), me().id, task_id)})


@bp.get("/api/tasks/<int:task_id>/comments")
@login_api
def list_comments(task_id: int):
    return jsonify({"comments": comments.list_comments(conn(), me().id, task_id)})


@bp.post("/api/tasks/<int:task_id>/comments")
@login_api
def add_comment(task_id: int):
    body = get_str(json_body(), "body")
    return jsonify({"comment": comments.add_comment(conn(), me().id, task_id, body)}), 201


@bp.delete("/api/comments/<int:comment_id>")
@login_api
def remove_comment(comment_id: int):
    comments.remove_comment(conn(), me().id, comment_id)
    return jsonify({"ok": True})


@bp.get("/api/sprints/<int:sprint_id>/trash")
@login_api
def trash(sprint_id: int):
    return jsonify({"tasks": board.list_trash(conn(), me().id, sprint_id)})


@bp.post("/api/sprints/<int:sprint_id>/trash/empty")
@login_api
def empty_trash(sprint_id: int):
    """쓰레기통 비우기. 교실 담당자·관리자만."""
    return jsonify({"emptied": board.empty_trash(conn(), me().id, sprint_id)})


# --- 회의록 --------------------------------------------------------------------------------
def _minutes_input() -> tuple[str, str, bool]:
    """(글, 파일 이름, AI 사용 여부). 파일 업로드와 붙여넣기 둘 다 받는다.

    AI 키는 요청에 싣지 않는다: 내 정보에 등록한 내 키(없으면 서버 키)를 쓴다.
    """
    upload = request.files.get("file")
    if upload is not None:
        data = upload.read(minutes.MAX_MINUTES_BYTES + 1)
        use_llm = request.form.get("use_llm") == "true"
        text = minutes.readable_minutes(minutes.decode_minutes(data))
        return text, upload.filename or "회의록", use_llm
    body = json_body()
    return (
        minutes.readable_minutes(get_str(body, "text")),
        "붙여넣은 회의록",
        get_bool(body, "use_llm", False),
    )


@bp.post("/api/sprints/<int:sprint_id>/minutes/parse")
@login_api
def parse_minutes(sprint_id: int):
    sprint = sprints.get_sprint(conn(), sprint_id)
    projects.require_participant(conn(), me().id, sprint["project_id"])
    text, filename, use_llm = _minutes_input()
    result = minutes.extract_candidates(text, settings(), use_llm, my_ai_key() if use_llm else None)
    return jsonify(
        {
            "text": text,
            "filename": filename,
            "parser_used": result.parser_used,
            "fallback_reason": result.fallback_reason,
            "candidates": [
                {"title": c.title, "priority": c.priority, "source_line": c.source_line}
                for c in result.candidates
            ],
        }
    )


def _candidates(items: object) -> tuple[Candidate, ...]:
    if not isinstance(items, list):
        raise ValidationError("'items' 목록이 필요해요.")
    parsed = []
    for item in items:
        if not isinstance(item, dict):
            raise ValidationError("할 일 항목 형식이 올바르지 않아요.")
        parsed.append(
            Candidate(
                title=(get_str(item, "title") or "").strip(), priority=get_int(item, "priority")
            )
        )
    return tuple(parsed)


@bp.post("/api/sprints/<int:sprint_id>/minutes/commit")
@login_api
def commit_minutes(sprint_id: int):
    body = json_body()
    upload = MinutesUpload(
        filename=get_str(body, "filename", required=False) or "",
        text=get_str(body, "text"),
        candidates=_candidates(body.get("items")),
        parser=get_str(body, "parser", required=False) or "rule",
    )
    tasks = minutes.commit_minutes(conn(), me().id, sprint_id, upload)
    return jsonify({"tasks": tasks}), 201


# --- 메모판 --------------------------------------------------------------------------------
@bp.post("/api/projects/<int:project_id>/memos")
@login_api
def post_memo(project_id: int):
    body = json_body()
    draft = MemoDraft(
        text=get_str(body, "text"),
        pin=get_str(body, "pin", required=False),
        color=get_str(body, "color", required=False),
        pos_x=get_float(body, "x"),
        pos_y=get_float(body, "y"),
    )
    return jsonify({"memo": memos.post_memo(conn(), me().id, project_id, draft)}), 201


@bp.post("/api/projects/<int:project_id>/writing")
@login_api
def writing(project_id: int):
    """쓰기 창을 열고 닫을 때 {"spot": "memo"|"task", "writing": true|false}. 그 자리에서 쓰는
    모습으로 보인다.
    """
    body = json_body()
    presence.set_writing(
        conn(), me().id, project_id, get_str(body, "spot"), get_bool(body, "writing", True)
    )
    return jsonify({"ok": True})


@bp.patch("/api/memos/<int:memo_id>")
@login_api
def move_memo(memo_id: int):
    """메모판 위에서 끌어 옮긴 자리 {"x": 0~1, "y": 0~1}."""
    body = json_body()
    memo = memos.move_memo(conn(), me().id, memo_id, get_float(body, "x"), get_float(body, "y"))
    return jsonify({"memo": memo})


@bp.delete("/api/memos/<int:memo_id>")
@login_api
def delete_memo(memo_id: int):
    """담당자·관리자는 비밀번호 없이, 다른 사람은 본문 {"pin": "1234"} 로 뗀다."""
    body = request.get_json(silent=True)
    pin = get_str(body, "pin", required=False) if isinstance(body, dict) else None
    memos.remove_memo(conn(), me().id, memo_id, pin)
    return jsonify({"ok": True})


# --- 담당자 관리 ----------------------------------------------------------------------------
@bp.get("/api/projects/<int:project_id>/members")
@login_api
def list_members(project_id: int):
    status = request.args.get("status")
    return jsonify({"members": projects.list_members(conn(), me().id, project_id, status)})


@bp.post("/api/projects/<int:project_id>/members/<int:user_id>/remove")
@login_api
def remove_member(project_id: int, user_id: int):
    projects.remove_member(conn(), me().id, project_id, user_id)
    return jsonify({"ok": True})


@bp.get("/api/projects/<int:project_id>/invite")
@login_api
def get_invite(project_id: int):
    """지금 초대 코드 {"code": "ABCD-EFGH" | null}. 담당자·관리자만."""
    return jsonify({"code": projects.invite_of(conn(), me().id, project_id)})


@bp.post("/api/projects/<int:project_id>/invite")
@login_api
def make_invite(project_id: int):
    """새 초대 코드. 예전 코드는 더 안 된다."""
    return jsonify({"code": projects.make_invite(conn(), me().id, project_id)}), 201


@bp.delete("/api/projects/<int:project_id>/invite")
@login_api
def clear_invite(project_id: int):
    projects.clear_invite(conn(), me().id, project_id)
    return jsonify({"code": None})


@bp.post("/api/projects/<int:project_id>/sprints")
@login_api
def create_sprint(project_id: int):
    body = json_body()
    plan = SprintPlan(
        end_date=get_date(body, "end_date"),
        start_date=get_date(body, "start_date", required=False),
        carry_over=get_bool(body, "carry_over", True),
    )
    sprint = sprints.create_sprint(conn(), me().id, project_id, plan, settings().today())
    all_sprints = sprints.list_sprints(conn(), project_id)
    return jsonify({"sprint": sprints.sprint_json(sprint, all_sprints, settings().today())}), 201


@bp.patch("/api/sprints/<int:sprint_id>")
@login_api
def update_sprint(sprint_id: int):
    body = json_body()
    sprint = sprints.update_end_date(conn(), me().id, sprint_id, get_date(body, "end_date"))
    all_sprints = sprints.list_sprints(conn(), sprint["project_id"])
    return jsonify({"sprint": sprints.sprint_json(sprint, all_sprints, settings().today())})
