"""관리자 API: 사용자 관리와 프로젝트(방) 만들기·담당자 지정 (F1, F3)."""

from flask import Blueprint, jsonify

from src import accounts, projects
from src.errors import ValidationError
from src.models import ProjectChanges, UserChanges
from src.routes.common import conn, get_int, get_str, json_body, login_api, me

bp = Blueprint("admin_api", __name__)


def _optional_bool(body: dict, key: str) -> bool | None:
    value = body.get(key)
    if value is not None and not isinstance(value, bool):
        raise ValidationError(f"'{key}' 는 true 또는 false 여야 해요.")
    return value


def _owner_ids(body: dict, *, required: bool) -> tuple[int, ...] | None:
    value = body.get("owner_ids")
    if value is None and not required:
        return None
    if not isinstance(value, list):
        raise ValidationError("'owner_ids' 목록이 필요해요.")
    return tuple(get_int({"id": item}, "id") for item in value)


@bp.get("/api/admin/users")
@login_api
def list_users():
    return jsonify({"users": [user.public() for user in accounts.list_users(conn(), me().id)]})


@bp.patch("/api/admin/users/<int:user_id>")
@login_api
def update_user(user_id: int):
    body = json_body()
    changes = UserChanges(
        is_active=_optional_bool(body, "is_active"),
        is_admin=_optional_bool(body, "is_admin"),
        new_password=get_str(body, "new_password", required=False),
    )
    user = accounts.admin_update_user(conn(), me().id, user_id, changes)
    return jsonify({"user": user.public()})


def _project_json(project: dict) -> dict:
    owners = [
        member
        for member in projects.list_members(conn(), me().id, project["id"])
        if member["role"] == projects.ROLE_OWNER
    ]
    return {
        "id": project["id"],
        "name": project["name"],
        "owners": [{"id": owner["id"], "name": owner["name"]} for owner in owners],
    }


@bp.get("/api/admin/projects")
@login_api
def list_projects():
    accounts.require_admin(conn(), me().id)
    # 복도는 참여한 교실이 먼저지만, 관리 화면 목록은 예전처럼 이름 순
    rooms = sorted(projects.list_lobby(conn(), me().id), key=lambda room: room["name"])
    return jsonify(
        {"projects": [_project_json(projects.get_project(conn(), room["id"])) for room in rooms]}
    )


@bp.post("/api/admin/projects")
@login_api
def create_project():
    """관리자가 담당자를 정해 방을 만든다 (담당자를 고르지 않으면 관리자가 담당자)."""
    accounts.require_admin(conn(), me().id)
    body = json_body()
    project = projects.create_project(
        conn(), me().id, get_str(body, "name"), _owner_ids(body, required=False) or ()
    )
    return jsonify({"project": _project_json(project)}), 201


@bp.patch("/api/admin/projects/<int:project_id>")
@login_api
def update_project(project_id: int):
    body = json_body()
    changes = ProjectChanges(
        name=get_str(body, "name", required=False),
        owner_ids=_owner_ids(body, required=False),
    )
    project = projects.update_project(conn(), me().id, project_id, changes)
    return jsonify({"project": _project_json(project)})
