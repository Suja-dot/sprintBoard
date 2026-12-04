#!/usr/bin/env bash
# sprintBoard 서버를 켠다 (http://localhost:<ports.json 의 frontend>).
set -euo pipefail
cd "$(dirname "$0")"
exec .venv/bin/python run.py
