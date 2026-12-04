"""HTML 페이지. 화면 데이터는 각 페이지의 JS 가 API 로 받는다."""

from flask import Blueprint, redirect, render_template, url_for

from src import accounts, projects
from src.errors import PermissionDenied
from src.routes.common import conn, current_user, login_page, me

bp = Blueprint("pages", __name__)


def _guest_only(template: str):
    if current_user() is not None:
        return redirect(url_for("pages.lobby"))
    return render_template(template, page="auth", user=None)


@bp.get("/login")
def login():
    return _guest_only("login.html")


@bp.get("/signup")
def signup():
    return _guest_only("signup.html")


@bp.get("/")
@login_page
def lobby():
    return render_template("lobby.html", page="lobby", user=me())


@bp.get("/p/<int:project_id>")
@login_page
def office(project_id: int):
    try:
        projects.require_member(conn(), me().id, project_id)
    except PermissionDenied:
        return redirect(url_for("pages.lobby", denied=project_id))
    project = projects.get_project(conn(), project_id)
    return render_template("office.html", page="office", user=me(), project=project)


@bp.get("/p/<int:project_id>/manage")
@login_page
def manage(project_id: int):
    projects.require_owner(conn(), me().id, project_id)
    project = projects.get_project(conn(), project_id)
    return render_template("manage.html", page="manage", user=me(), project=project)


@bp.get("/admin")
@login_page
def admin():
    accounts.require_admin(conn(), me().id)
    return render_template("admin.html", page="admin", user=me())


@bp.get("/me")
@login_page
def my_page():
    return render_template("me.html", page="me", user=me())
