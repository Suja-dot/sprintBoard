"""관리 명령줄. 첫 관리자 계정은 웹 가입이 아니라 여기서만 만든다.

사용: .venv/bin/python -m src.manage create-admin <아이디> [이름]
"""

import argparse
import getpass
import sys

from src.accounts import create_admin
from src.config import load_settings
from src.db import connect, init_schema
from src.errors import DomainError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m src.manage")
    sub = parser.add_subparsers(dest="command", required=True)
    admin = sub.add_parser("create-admin", help="관리자 계정 만들기")
    admin.add_argument("login_id")
    admin.add_argument("name", nargs="?", default="관리자")
    args = parser.parse_args(argv)

    settings = load_settings()
    conn = connect(settings.db_path)
    init_schema(conn)
    password = getpass.getpass("비밀번호: ")
    if password != getpass.getpass("비밀번호 확인: "):
        print("두 비밀번호가 달라요.", file=sys.stderr)
        return 1
    try:
        user = create_admin(conn, args.login_id, password, args.name)
    except DomainError as err:
        print(err.message, file=sys.stderr)
        return 1
    print(f"관리자 '{user.login_id}' 를 만들었어요.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
