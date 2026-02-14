# ============================================================================
#                              Makefile
#           Developer Workflow Commands for MyLocalFoodie
# ============================================================================
#
# Usage:
#   make help          Show available commands
#   make setup         Run the full automated setup
#   make run           Start the development server
#   make test          Run the test suite
#   make css-build     Build Tailwind CSS for production
#
# ============================================================================

.PHONY: help setup setup-ci run run-prod test test-cov test-verbose \
        css-build css-watch lint clean clean-all check-env validate \
        deps-python deps-node deps-upgrade shell ci-gate freeze

# ============================================================================
# Variables
# ============================================================================

SHELL := /bin/bash
VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
PYTEST := $(VENV)/bin/python -m pytest
FLASK_APP := run.py
HOST ?= 0.0.0.0
PORT ?= 5000

# ============================================================================
# Default Target
# ============================================================================

.DEFAULT_GOAL := help

# ============================================================================
# Help
# ============================================================================

help: ## Show this help message
	@echo ""
	@echo "  MyLocalFoodie - Developer Commands"
	@echo "  ==================================="
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'
	@echo ""

# ============================================================================
# Setup Commands
# ============================================================================

setup: ## Run the full interactive setup
	@./setup.sh

setup-ci: ## Run setup in CI/CD mode (non-interactive)
	@./setup.sh --ci

setup-quick: ## Quick setup (skip services, tests, CSS)
	@./setup.sh --skip-services --skip-tests --skip-css

# ============================================================================
# Run Commands
# ============================================================================

run: check-venv ## Start the development server
	$(PYTHON) $(FLASK_APP)

run-prod: check-venv ## Start the production server with Gunicorn
	$(VENV)/bin/gunicorn \
		-c app/config/gunicorn/gunicorn_config.py \
		"app:create_app('production')"

run-debug: check-venv ## Start with Flask debug mode
	FLASK_ENV=development FLASK_DEBUG=1 $(PYTHON) $(FLASK_APP)

# ============================================================================
# Testing Commands
# ============================================================================

test: check-venv ## Run the test suite
	$(PYTEST) tests/ --tb=short -q

test-cov: check-venv ## Run tests with coverage report
	$(PYTEST) tests/ --cov=app --cov-report=term-missing --cov-report=html

test-verbose: check-venv ## Run tests with verbose output
	$(PYTEST) tests/ -v --tb=long

test-markers: check-venv ## List available test markers
	$(PYTEST) --markers

test-permissions: check-venv ## Run RBAC permission tests
	$(PYTEST) tests/ -m permissions -v

test-models: check-venv ## Run model validation tests
	$(PYTEST) tests/ -m models -v

test-services: check-venv ## Run service layer tests
	$(PYTEST) tests/ -m services -v

test-integration: check-venv ## Run integration tests
	$(PYTEST) tests/ -m integration -v

# ============================================================================
# Frontend Build Commands
# ============================================================================

css-build: ## Build Tailwind CSS for production
	npm run build:css

css-watch: ## Watch and rebuild Tailwind CSS on changes
	npm run watch:css

# ============================================================================
# Dependency Management
# ============================================================================

deps-python: check-venv ## Install Python dependencies
	$(PIP) install -r requirements.txt

deps-node: ## Install Node.js dependencies
	npm install

deps-upgrade: check-venv ## Show outdated Python packages
	$(PIP) list --outdated

freeze: check-venv ## Output current pip freeze
	$(PIP) freeze

# ============================================================================
# Code Quality
# ============================================================================

lint: check-venv ## Run basic code quality checks
	@echo "Checking for syntax errors..."
	@$(PYTHON) -m py_compile run.py && echo "  run.py: OK"
	@$(PYTHON) -m py_compile app/__init__.py && echo "  app/__init__.py: OK"
	@$(PYTHON) -m py_compile app/config/base_config.py && echo "  app/config/base_config.py: OK"
	@echo "Basic syntax check passed"

# ============================================================================
# Validation
# ============================================================================

validate: check-venv ## Validate application configuration
	@echo "Validating configuration..."
	@$(PYTHON) -c "\
	import sys; sys.path.insert(0, '.'); \
	from app.config.base_config import get_config; \
	c = get_config('development'); \
	print(f'Config: {c.__name__}'); \
	print(f'Debug: {c.DEBUG}'); \
	print('Configuration valid')"

ci-gate: check-venv ## Run CI registry gate checks
	$(PYTHON) ci/registry_gate.py

check-env: ## Verify .env file exists and has required keys
	@if [ ! -f .env ]; then \
		echo "ERROR: .env file not found. Run 'make setup' first."; \
		exit 1; \
	fi
	@echo "Checking required environment variables..."
	@grep -q "SECRET_KEY=" .env && echo "  SECRET_KEY: set" || echo "  SECRET_KEY: MISSING"
	@grep -q "MONGODB_URI=" .env && echo "  MONGODB_URI: set" || echo "  MONGODB_URI: MISSING"
	@grep -q "JWT_SECRET_KEY=" .env && echo "  JWT_SECRET_KEY: set" || echo "  JWT_SECRET_KEY: MISSING"
	@grep -q "FLASK_ENV=" .env && echo "  FLASK_ENV: set" || echo "  FLASK_ENV: MISSING"
	@echo "Environment check complete"

# ============================================================================
# Shell
# ============================================================================

shell: check-venv ## Start a Python shell with app context
	$(PYTHON) -c "\
	import sys; sys.path.insert(0, '.'); \
	from app import create_app; \
	app = create_app('development'); \
	ctx = app.app_context(); \
	ctx.push(); \
	print('Flask app context ready. Use app, ctx.'); \
	" -i

# ============================================================================
# Cleanup
# ============================================================================

clean: ## Remove Python cache and build artifacts
	find . -type d -name "__pycache__" -not -path "./.venv/*" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -not -path "./.venv/*" -delete 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	find . -name ".coverage" -delete 2>/dev/null || true
	@echo "Cleaned build artifacts"

clean-all: clean ## Remove all generated files (venv, node_modules, etc.)
	rm -rf $(VENV)
	rm -rf node_modules
	rm -f .setup.log
	@echo "Cleaned all generated files"

# ============================================================================
# Internal Helpers
# ============================================================================

check-venv:
	@if [ ! -x $(VENV)/bin/python ]; then \
		echo "ERROR: Virtual environment not found at $(VENV)"; \
		echo "Run 'make setup' to create it."; \
		exit 1; \
	fi
