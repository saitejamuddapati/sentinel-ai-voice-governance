#!/usr/bin/env bash
set -euo pipefail

START_TS=$(date +%s)
echo "=== SENTINEL One-Command E2E Verification & Demo ==="

if [ ! -f .env ] && [ -f .env.example ]; then
  cp .env.example .env
fi

# If Docker is available and default localhost Postgres is unreachable, boot Compose postgres
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  if ! (echo > /dev/tcp/127.0.0.1/5432) >/dev/null 2>&1; then
    echo "Starting PostgreSQL via Docker Compose..."
    docker compose up -d postgres
    for i in $(seq 1 30); do
      if docker compose exec -T postgres pg_isready -U sentinel_admin -d sentinel >/dev/null 2>&1; then
        break
      fi
      sleep 1
    done
  fi
fi

uv sync --frozen
uv run alembic upgrade head
uv run sentinel bootstrap-demo
uv run python -c "from pathlib import Path; from sentinel.datasets.generator import materialize_corpus_files; print(materialize_corpus_files(Path('data')))"
uv run sentinel eval-batch data/samples/demo_calls.json
uv run pytest tests/invariants tests/security

END_TS=$(date +%s)
ELAPSED=$((END_TS - START_TS))
echo "=== SENTINEL E2E completed cleanly in ${ELAPSED}s (ceiling: 180s) ==="
if [ "$ELAPSED" -gt 180 ]; then
  echo "ERROR: Exceeded 180s execution ceiling"
  exit 1
fi
