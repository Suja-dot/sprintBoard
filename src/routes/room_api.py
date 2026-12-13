"""B9: 교실 꾸미기 창 API (2026-12-10 3단계, F40)와 내가 산 교실 물건(6차 F71).

사기는 매점 API(`/api/shop/buy`)가 한다.
"""

from flask import Blueprint, jsonify

from src import room
from src.routes.common import conn, get_bool, get_str, json_body, login_api, me

bp = Blueprint("room_api", __name__)


@bp.get("/api/projects/<int:project_id>/room")
@login_api
def get_room(project_id: int):
    """{can_buy, items: [...]} — 넣어 둔 것까지 그 교실 물건 모두."""
    return jsonify(room.room_items(conn(), me().id, project_id))


@bp.patch("/api/projects/<int:project_id>/room/<item_id>")
@login_api
def change_room_item(project_id: int, item_id: str):
    """{"placed"?, "variant"?} → 바뀐 한 줄. 산 사람·담당자·관리자만(403), 수가 넘으면 400."""
    body = json_body()
    placed = get_bool(body, "placed", False) if "placed" in body else None
    change = room.RoomChange(placed, get_str(body, "variant", required=False))
    return jsonify(room.set_item(conn(), me().id, project_id, item_id, change))


@bp.get("/api/me/room-items")
@login_api
def get_my_room_items():
    """{rooms: [{project_id, project_name, items}]} — 내가 참여한 교실의 내가 산 물건."""
    return jsonify({"rooms": room.my_room_items(conn(), me().id)})
