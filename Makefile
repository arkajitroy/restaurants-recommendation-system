BACKEND := server-api-python
FRONTEND := client-web-react

.PHONY: help dev test lint format typecheck create-index frontend-install frontend-dev frontend-build

help:
	@echo "dev             run backend with reload on :8000"
	@echo "test            run backend tests"
	@echo "lint            ruff check backend"
	@echo "format          ruff format backend"
	@echo "typecheck       mypy backend"
	@echo "create-index    create the Pinecone index (idempotent)"
	@echo "frontend-*      frontend tasks (Phase 2)"

dev:
	cd $(BACKEND) && uv run uvicorn app.main:app --reload --port 8000

test:
	cd $(BACKEND) && uv run pytest

lint:
	cd $(BACKEND) && uv run ruff check .

format:
	cd $(BACKEND) && uv run ruff format .

typecheck:
	cd $(BACKEND) && uv run mypy app

create-index:
	cd $(BACKEND) && uv run python scripts/create_index.py

frontend-install:
	cd $(FRONTEND) && bun install

frontend-dev:
	cd $(FRONTEND) && bun run dev

frontend-build:
	cd $(FRONTEND) && bun run build
