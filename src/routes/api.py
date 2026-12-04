"""로비·보드·포스트잇·회의록·메모판·담당자 관리 API."""

from flask import Blueprint, jsonify, request

from src import board, memos, projects, sprints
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
    settings,
)

bp = Blueprint("board_api", __name__)


# --- 로비 ---------------------------------------------------------------------------------
@bp.get("/api/lobby")
@login_api
def lobby():
    return jsonify({"rooms": projects.list_lobby(conn(), me().id)})


@bp.post("/api/projects/<int:project_id>/join")
@login_api
def join(project_id: int):
    projects.request_join(conn(), me().id, project_id)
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
    for member in data["members"]:
        member["character"] = character_json(member["id"])
    data["memos"] = memos.list_memos(conn(), user_id, project_id)
    data["can_manage"] = projects.can_manage(conn(), user_id, project_id)
    data["llm_available"] = bool(settings().anthropic_api_key)
    return data


@bp.get("/api/projects/<int:project_id>/board")
@login_api
def get_board(project_id: int):
    return jsonify(_board_json(project_id, request.args.get("sprint", type=int)))


@bp.get("/api/projects/<int:project_id>/board/version")
@login_api
def get_version(project_id: int):
    return jsonify({"version": board.board_version(conn(), me().id, project_id)})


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
    return jsonify({"task": task})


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


@bp.get("/api/sprints/<int:sprint_id>/trash")
@login_api
def trash(sprint_id: int):
    return jsonify({"tasks": board.list_trash(conn(), me().id, sprint_id)})


# --- 회의록 --------------------------------------------------------------------------------
def _minutes_input() -> tuple[str, str, bool]:
    """(글, 파일 이름, LLM 사용 여부). 파일 업로드와 붙여넣기 둘 다 받는다."""
    upload = request.files.get("file")
    if upload is not None:
        data = upload.read(minutes.MAX_MINUTES_BYTES + 1)
        use_llm = request.form.get("use_llm") == "true"
        return minutes.decode_minutes(data), upload.filename or "회의록", use_llm
    body = json_body()
    return get_str(body, "text"), "붙여넣은 회의록", get_bool(body, "use_llm", False)


@bp.post("/api/sprints/<int:sprint_id>/minutes/parse")
@login_api
def parse_minutes(sprint_id: int):
    sprint = sprints.get_sprint(conn(), sprint_id)
    projects.require_member(conn(), me().id, sprint["project_id"])
    text, filename, use_llm = _minutes_input()
    result = minutes.extract_candidates(text, settings(), use_llm)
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
        anonymous=get_bool(body, "anonymous", True),
        color=get_str(body, "color", required=False),
    )
    return jsonify({"memo": memos.post_memo(conn(), me().id, project_id, draft)}), 201


@bp.delete("/api/memos/<int:memo_id>")
@login_api
def delete_memo(memo_id: int):
    memos.remove_memo(conn(), me().id, memo_id)
    return jsonify({"ok": True})


# --- 담당자 관리 ----------------------------------------------------------------------------
@bp.get("/api/projects/<int:project_id>/members")
@login_api
def list_members(project_id: int):
    status = request.args.get("status")
    return jsonify({"members": projects.list_members(conn(), me().id, project_id, status)})


@bp.post("/api/projects/<int:project_id>/members")
@login_api
def decide_member(project_id: int):
    body = json_body()
    projects.decide_member(
        conn(), me().id, project_id, get_int(body, "user_id"), get_str(body, "decision")
    )
    return jsonify({"ok": True})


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
