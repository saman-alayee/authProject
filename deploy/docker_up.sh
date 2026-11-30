#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from .env.example — review secrets before production use."
fi

# Stop legacy host deploy if present (keeps asarchin on 80/443 untouched).
if systemctl is-active --quiet authproject 2>/dev/null; then
  systemctl stop authproject || true
  systemctl disable authproject || true
fi
if [ -f /etc/nginx/sites-enabled/authproject-temp ]; then
  rm -f /etc/nginx/sites-enabled/authproject-temp
  nginx -t && systemctl reload nginx || true
fi

docker compose pull || true
docker compose up --build -d --remove-orphans
docker compose ps
curl -fsS "http://127.0.0.1:${PUBLIC_PORT:-8080}/healthz"
echo
echo "Docker stack is up on port ${PUBLIC_PORT:-8080}"
