"""B9: 매점 API (2026-12-10 2단계, F35·F36·F39 · 3단계 교실 상품 F40). 날짜는 설정 시간대의 오늘."""

from flask import Blueprint, jsonify

from src import room, shop
from src.db import utc_now
from src.errors import ValidationError
from src.routes.common import conn, get_int, get_str, json_body, login_api, me, settings

bp = Blueprint("shop_api", __name__)


@bp.get("/api/shop")
@login_api
def get_shelf():
    """진열대 + 내 교실(rooms)과 교실 상품이 이미 있는 교실(in_rooms)."""
    data = shop.shelf(conn(), me().id, settings().today())
    data.update(room.shelf_rooms(conn(), me().id))
    return jsonify(data)


@bp.post("/api/shop/buy")
@login_api
def buy_item():
    """{"item_id", "project_id"?, "variant"?} → {coins, item_id, paid[, project_id, placed]}.

    교실 칸 상품은 project_id 로 교실을 골라 산다(B21). 이미 가짐·이미 있음 409, 코인 모자람 400.
    """
    body = json_body()
    item_id = get_str(body, "item_id")
    if shop.item(item_id).slot not in shop.ROOM_SLOTS:
        return jsonify(shop.buy(conn(), me().id, item_id, settings().today(), utc_now()))
    project_id = get_int(body, "project_id", required=False)
    if project_id is None:
        raise ValidationError("교실을 골라 주세요.")
    order = room.RoomOrder(project_id, item_id, body.get("variant"))
    return jsonify(room.buy_for_room(conn(), me().id, order, settings().today(), utc_now()))
