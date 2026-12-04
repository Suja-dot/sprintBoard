"""sprintBoard 서버 실행.

외부 접속은 tunnel.sh(Cloudflare Tunnel)로만 받으므로 127.0.0.1 에 묶는다.
"""

import logging

from waitress import serve

from src.app import create_app
from src.config import load_settings

HOST = "127.0.0.1"
THREADS = 8
LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
    settings = load_settings()
    app = create_app(settings)
    logging.getLogger("sprintboard").info("http://localhost:%d 에서 엽니다", settings.port)
    serve(app, host=HOST, port=settings.port, threads=THREADS)


if __name__ == "__main__":
    main()
