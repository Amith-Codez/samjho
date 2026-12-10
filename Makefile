.PHONY: install run test lint typecheck e2e check

install:
	python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
	npm ci && npx playwright install chromium

run:
	.venv/bin/uvicorn app.main:app --reload --port 8000

test:
	.venv/bin/pytest --cov=app
	npm test

lint:
	.venv/bin/ruff check . && .venv/bin/ruff format --check .
	npx eslint public/js tests/js

typecheck:
	.venv/bin/mypy
	npx tsc -p jsconfig.json

e2e:
	npx playwright test

check: lint typecheck test e2e
