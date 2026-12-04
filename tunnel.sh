#!/usr/bin/env bash
# Cloudflare Tunnel 로 sprintBoard 를 외부 HTTPS 주소에 연다. 서버(run.sh)는 따로 켜 둔다.
# - 환경변수 파일에 CLOUDFLARE_TUNNEL_TOKEN 이 있으면 이름 붙은 터널(고정 주소)
# - 없으면 임시 주소(https://<무작위>.trycloudflare.com, 다시 켤 때마다 바뀜)
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v cloudflared >/dev/null 2>&1; then
  echo "cloudflared 가 없습니다. 설치 안내: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/" >&2
  exit 1
fi

port=$(.venv/bin/python -c "from src.config import read_port; print(read_port())")
env_file="$(pwd)/.env"
token=""
if [ -f "$env_file" ]; then
  # source 하지 않고 그 한 줄만 읽는다 (파일의 다른 내용을 실행하지 않게).
  token=$(grep -E '^CLOUDFLARE_TUNNEL_TOKEN=' "$env_file" | tail -n1 | cut -d= -f2- | tr -d "\"' " || true)
fi

if [ -n "$token" ]; then
  echo "이름 붙은 터널로 엽니다 (주소는 Cloudflare 대시보드의 Public Hostname)."
  echo "외부에서 로그인하려면 SPRINTBOARD_COOKIE_SECURE=true 로 서버를 켜 두세요."
  # 토큰은 명령줄 인자가 아닌 환경변수로 넘겨 프로세스 목록에 보이지 않게 한다.
  TUNNEL_TOKEN="$token" exec cloudflared tunnel --no-autoupdate run
fi

echo "임시 주소로 엽니다. 아래 출력의 https://....trycloudflare.com 주소를 공유하세요."
echo "외부에서 로그인하려면 SPRINTBOARD_COOKIE_SECURE=true 로 서버를 켜 두세요."
exec cloudflared tunnel --no-autoupdate --url "http://localhost:${port}"
