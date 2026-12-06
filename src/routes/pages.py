"""HTML 페이지. 화면 데이터는 각 페이지의 JS 가 API 로 받는다."""

from flask import Blueprint, redirect, render_template, request, url_for

from src import accounts, coins, projects, sprints
from src.errors import NotFound, PermissionDenied
from src.report import build_report
from src.report_llm import with_llm
from src.routes.common import conn, current_user, login_page, me, my_ai_key, settings

bp = Blueprint("pages", __name__)


@bp.app_context_processor
def topbar_coins() -> dict:
    """위 막대의 코인 칸: 처음 그릴 때부터 내 코인 수가 보이게 (바뀌면 api.js 가 고친다)."""
    return {"coin_count": lambda user: coins.coins_of(conn(), user.id)}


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


@bp.get("/shop")
@login_page
def shop():
    """매점: 복도에서 아래로 내려가면 있다. 상품은 아직 없어 '준비중..' 만 붙어 있다."""
    return render_template("shop.html", page="shop", user=me())


@bp.get("/account")
@login_page
def account():
    """내 정보: 이름 바꾸기·아이디 보기와 비밀번호 바꾸기 (위 막대의 내 이름을 누르면 온다)."""
    return render_template(
        "account.html", page="account", user=me(), max_name_len=accounts.MAX_NAME_LEN
    )


CROSS_SITE_VALUES = ("cross-site", "same-site")


def _same_site_request() -> bool:
    """다른 사이트에서 넘어온 이동이면 False.

    Sec-Fetch-Site 를 보내지 않는 옛 브라우저는 허용한다.
    """
    return request.headers.get("Sec-Fetch-Site") not in CROSS_SITE_VALUES


@bp.get("/p/<int:project_id>/sprints/<int:sprint_id>/report")
@login_page
def sprint_report(project_id: int, sprint_id: int):
    """A4 한 장 스프린트 정리 (F20).

    ?ai=1 이면 LLM 총평을 시도한다(내 키나 서버 키가 있을 때만, 실패하면 낱말 규칙 분류).
    ?embed=1 이면 교실의 복사기 창 안(같은 사이트 iframe)에 넣을 모양: 위 막대·방으로 링크 없이
    종이만.
    """
    if sprints.get_sprint(conn(), sprint_id)["project_id"] != project_id:
        raise NotFound("이 방의 스프린트가 아니에요.")
    report = build_report(conn(), me().id, sprint_id, settings().today())
    key = my_ai_key()
    ai_reason = None
    if request.args.get("ai") == "1" and _same_site_request():
        report, ai_reason = with_llm(report, settings(), key)
    return render_template(
        "report.html",
        page="report",
        user=me(),
        report=report,
        ai_reason=ai_reason,
        today=settings().today().isoformat(),
        llm_available=bool(key),
        embed=request.args.get("embed") == "1",
    )
