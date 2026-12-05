#!/usr/bin/env bash
set -euo pipefail

START_TS=$(date +%s)
echo "=== SENTINEL One-Command E2E Verification & Demo ==="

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
