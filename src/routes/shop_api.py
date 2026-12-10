"""B9: 매점 API (2026-12-10 2단계, F35·F36·F39). 날짜는 설정 시간대의 오늘."""

from flask import Blueprint, jsonify

from src import shop
from src.db import utc_now
from src.routes.common import conn, get_str, json_body, login_api, me, settings

bp = Blueprint("shop_api", __name__)


@bp.get("/api/shop")
@login_api
def get_shelf():
    return jsonify(shop.shelf(conn(), me().id, settings().today()))


@bp.post("/api/shop/buy")
@login_api
def buy_item():
    """{"item_id"} → {coins, item_id, paid}. 이미 가짐 409, 코인 모자람·진열 안 됨 400."""
    item_id = get_str(json_body(), "item_id")
    return jsonify(shop.buy(conn(), me().id, item_id, settings().today(), utc_now()))
