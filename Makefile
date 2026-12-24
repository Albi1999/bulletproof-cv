# Run `make help` for the list of commands.
PYTHON ?= python3
BIN := backend/.venv/bin

.DEFAULT_GOAL := help
.PHONY: help install build demo dev test test-unit test-integration test-frontend e2e coverage lint format

help: ## Show this help
	@awk 'BEGIN {FS = ":.*##"} /^[a-z0-9-]+:.*##/ {printf "  \033[32m%-18s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Install the backend, the frontend and the `bulletproof` command
	@if command -v uv >/dev/null; then \
		uv venv -q --allow-existing backend/.venv && uv pip install -q -p backend/.venv -e "backend[dev]"; \
	else \
		$(PYTHON) -m venv backend/.venv && $(BIN)/pip install -q -e "backend[dev]"; \
	fi
	cd frontend && npm ci

build: ## Build the web interface into the Python package
	cd frontend && npm run build

demo: build ## Try the app offline with a fictional person
	$(BIN)/bulletproof demo

dev: ## Web interface with hot reload (run `bulletproof demo` in another terminal)
	cd frontend && npm run dev

test: test-unit test-integration test-frontend e2e ## Run every test suite

test-unit: ## Backend unit tests
	cd backend && .venv/bin/pytest tests/unit

test-integration: ## Backend integration tests: engine, API, command line, real PDFs
	cd backend && .venv/bin/pytest tests/integration

test-frontend: ## Frontend unit and component tests
	cd frontend && npm test

e2e: build ## Browser tests against the real backend
	cd frontend && npx playwright test

coverage: ## Coverage reports
	cd backend && .venv/bin/pytest --cov --cov-report=term
	cd frontend && npm run test:coverage

lint: ## Static checks
	cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .
	cd frontend && npm run lint

format: ## Format the backend
	cd backend && .venv/bin/ruff format . && .venv/bin/ruff check --fix .
