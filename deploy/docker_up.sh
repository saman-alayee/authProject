#!/usr/bin/env bash
# Local / optional Docker helper — does not touch the remote VPS.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from .env.example — review secrets before use."
fi

docker compose up --build -d --remove-orphans
docker compose ps
curl -fsS "http://127.0.0.1:${PUBLIC_PORT:-8080}/healthz"
echo
echo "Docker stack is up locally on port ${PUBLIC_PORT:-8080}"
