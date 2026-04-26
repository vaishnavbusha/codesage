PYTHON := .venv/bin/python
UV := uv

.DEFAULT_GOAL := help

.PHONY: help install install-dev lint fmt typecheck test test-cov freeze clean run-api run-ui

help:  ## Show this help message
	@echo "CodeSage — available targets:"
	@echo ""
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@echo ""

install:  ## Install runtime deps only
	$(UV) sync

install-dev:  ## Install runtime + dev deps
	$(UV) sync --group dev

lint:  ## Run ruff lint checks
	$(UV) run ruff check src tests

fmt:  ## Auto-format and auto-fix
	$(UV) run ruff format src tests
	$(UV) run ruff check --fix src tests

typecheck:  ## Run mypy
	$(UV) run mypy src

test:  ## Run pytest
	$(UV) run pytest

test-cov:  ## Run pytest with coverage
	$(UV) run pytest --cov=src/codesage --cov-report=term-missing

freeze:  ## Regenerate requirements*.txt from uv.lock
	$(UV) export --no-hashes --format requirements-txt --no-emit-project --no-dev > requirements.txt
	$(UV) export --no-hashes --format requirements-txt --no-emit-project --only-group dev > requirements-dev.txt

clean:  ## Remove caches and build artifacts
	rm -rf .pytest_cache .ruff_cache .mypy_cache .coverage htmlcov build dist *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

run-api:  ## Run the FastAPI server
	$(UV) run uvicorn codesage.api.main:app --reload --port 8000

run-ui:  ## Run the Streamlit UI
	$(UV) run streamlit run src/codesage/ui/streamlit_app.py
