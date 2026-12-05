.PHONY: install lint typecheck test eval bench run clean

install:
	uv sync
	cd frontend && npm ci

lint:
	uv run ruff check src tests
	cd frontend && npm run lint

typecheck:
	uv run mypy src

test:
	uv run pytest tests/

eval:
	bash scripts/run_eval.sh

bench:
	uv run python -m sentinel.benchmarks.runner --calls 1000 --seed 42

run:
	bash scripts/run_eval.sh

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage frontend/dist
