"""블록 시험 공용: 웹 앱(B9·B10)을 임시 DB 로 띄우고 사용자·방·스프린트를 준비한다."""

from dataclasses import replace

import pytest

from src.accounts import create_admin, signup
from src.app import create_app
from src.db import connect
from src.models import SprintPlan
from src.projects import create_project, decide_member, request_join
from src.sprints import create_sprint
from tests.conftest import PASSWORD, TODAY, make_settings

HEADERS = {"X-Requested-With": "sprintboard"}


@pytest.fixture
def app(tmp_path):
    settings = make_settings(tmp_path)
    application = create_app(settings)
    conn = connect(settings.db_path)
    admin = create_admin(conn, "admin", PASSWORD, "관리자")
    owner = signup(conn, "owner", PASSWORD, "담당")
    member = signup(conn, "member", PASSWORD, "참여")
    signup(conn, "outsider", PASSWORD, "바깥")
    project = create_project(conn, admin.id, "우리방", "office", (owner.id,))
    request_join(conn, member.id, project["id"])
    decide_member(conn, owner.id, project["id"], member.id, "approve")
    sprint = create_sprint(
        conn,
        owner.id,
        project["id"],
        SprintPlan(end_date=TODAY.replace(day=20), start_date=TODAY),
        TODAY,
    )
    conn.close()
    application.config["ids"] = {
        "project": project["id"],
        "sprint": sprint["id"],
        "member": member.id,
    }
    return application


def login(client, login_id):
    response = client.post(
        "/api/login", json={"login_id": login_id, "password": PASSWORD}, headers=HEADERS
    )
    assert response.status_code == 200, response.get_json()
    return client


def ids(app):
    return app.config["ids"]


@pytest.fixture
def secure_app(tmp_path):
    settings = make_settings(tmp_path)
    return create_app(replace(settings, cookie_secure=True))
