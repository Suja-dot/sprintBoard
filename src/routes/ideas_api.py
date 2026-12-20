"""아이디어판 API (9차 F99, B22). 모두 로그인·CSRF(상태를 바꾸는 것)."""

from flask import Blueprint, jsonify

from src import ideas
from src.errors import ValidationError
from src.projects import get_project
from src.routes.common import conn, get_int, json_body, login_api, me

bp = Blueprint("ideas_api", __name__)
CREATED = 201


@bp.get("/api/projects/<int:project_id>/ideas")
@login_api
def list_ideas(project_id: int):
    user_id = me().id
    items = ideas.list_items(conn(), user_id, project_id)
    return jsonify(
        {
            "items": items,
            "can_write": ideas.can_write(conn(), user_id, project_id),
            "can_clear": ideas.can_clear(conn(), user_id, project_id),
        }
    )


@bp.post("/api/projects/<int:project_id>/ideas")
@login_api
def add_idea(project_id: int):
    """{kind: "stroke", points, color, size} 또는 {kind: "text", text, x, y, color}."""
    body = json_body()
    kind = body.get("kind")
    if kind == ideas.KIND_STROKE:
        draft = ideas.StrokeDraft(body.get("points"), body.get("color"), body.get("size"))
        item = ideas.add_stroke(conn(), me().id, project_id, draft)
    elif kind == ideas.KIND_TEXT:
        note = ideas.TextDraft(body.get("text"), body.get("x"), body.get("y"), body.get("color"))
        item = ideas.add_text(conn(), me().id, project_id, note)
    else:
        raise ValidationError("kind 는 stroke 또는 text 여야 해요.")
    return jsonify({"item": item}), CREATED


@bp.patch("/api/ideas/<int:item_id>")
@login_api
def edit_idea(item_id: int):
    """글 상자 {text?, x?, y?} — x·y 는 함께."""
    body = json_body()
    x = get_int(body, "x", required=False)
    y = get_int(body, "y", required=False)
    if (x is None) != (y is None):
        raise ValidationError("자리는 x·y 를 함께 보내 주세요.")
    place = (x, y) if x is not None else None
    item = ideas.edit_text(conn(), me().id, item_id, body.get("text"), place)
    return jsonify({"item": item})


@bp.post("/api/projects/<int:project_id>/ideas/erase")
@login_api
def erase_ideas(project_id: int):
    """{ids: [..]} 지우개·되돌리기. 교실이 없으면 404."""
    get_project(conn(), project_id)
    erased = ideas.erase(conn(), me().id, json_body().get("ids"))
    return jsonify({"erased": erased})


@bp.post("/api/projects/<int:project_id>/ideas/clear")
@login_api
def clear_ideas(project_id: int):
    """모두 지우기 (담당자·관리자)."""
    return jsonify({"erased": ideas.clear_board(conn(), me().id, project_id)})
