.PHONY: help install install-dev test lint format type-check clean run generate enrich stream docker-build docker-run docker-test docker-ci

# Variables
PYTHON := python
UV := uv
DOCKER_IMAGE := real-time-ecommerce-llm
DOCKER_TAG := latest

help: ## Show this help message
	@echo "Usage: make [target]"
	@echo ""
	@echo "Available targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install dependencies
	$(UV) sync

install-dev: ## Install development dependencies
	$(UV) sync --extra dev

test: ## Run tests
	$(PYTHON) -m pytest tests/ -v --cov=. --cov-report=html --cov-report=term --cov-report=xml

test-fast: ## Run tests without coverage
	$(PYTHON) -m pytest tests/ -v

lint: ## Run linter (ruff)
	$(PYTHON) -m ruff check .

format: ## Format code with ruff
	$(PYTHON) -m ruff format .

format-check: ## Check code formatting without making changes
	$(PYTHON) -m ruff format --check .

type-check: ## Run type checker (mypy)
	$(PYTHON) -m mypy . --ignore-missing-imports

check: lint format-check type-check test ## Run all checks (lint, format, type-check, test)

clean: ## Clean generated files and caches
	find . -type d -name "__pycache__" -exec rm -r {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -r {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -r {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -r {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -r {} + 2>/dev/null || true
	find . -type f -name ".coverage" -delete
	rm -rf dist/ build/

run: ## Run the API server
	uv run python run.py

generate: ## Generate synthetic data (default: 100 entities)
	uv run python generators/generate_data.py --count 100

generate-large: ## Generate large dataset (1000 entities)
	uv run python generators/generate_data.py --count 1000

enrich: ## Run enrichment on generated data
	uv run python agents/agent_enrichment.py

stream: ## Stream events to S3/Kafka
	uv run python streaming/stream_events.py

docker-build: ## Build Docker image
	docker build -t $(DOCKER_IMAGE):$(DOCKER_TAG) .

docker-run: ## Run Docker container
	docker run --rm -p 8000:8000 --env-file .env $(DOCKER_IMAGE):$(DOCKER_TAG)

docker-test: ## Run tests in Docker
	docker build -t $(DOCKER_IMAGE):test -f Dockerfile.test .
	docker run --rm $(DOCKER_IMAGE):test

docker-ci: ## Run CI checks in Docker
	docker build -t $(DOCKER_IMAGE):ci -f Dockerfile.ci .
	docker run --rm $(DOCKER_IMAGE):ci

ci: ## Run CI pipeline locally (all checks)
	@echo "🚀 Running CI pipeline..."
	@echo ""
	@echo "1️⃣  Checking code formatting..."
	@make format-check || (echo "❌ Format check failed!" && exit 1)
	@echo "✅ Format check passed!"
	@echo ""
	@echo "2️⃣  Linting code..."
	@make lint || (echo "❌ Lint check failed!" && exit 1)
	@echo "✅ Lint check passed!"
	@echo ""
	@echo "3️⃣  Type checking..."
	@make type-check || (echo "❌ Type check failed!" && exit 1)
	@echo "✅ Type check passed!"
	@echo ""
	@echo "4️⃣  Running tests..."
	@make test-fast || (echo "❌ Tests failed!" && exit 1)
	@echo "✅ Tests passed!"
	@echo ""
	@echo "🎉 All CI checks passed!"

setup: install-dev ## Initial setup (install dependencies)
	@echo "Setting up project..."
	@if [ ! -f .env ]; then \
		echo "Creating .env file from .env.example..."; \
		cp .env.example .env; \
		echo "⚠️  Please edit .env with your credentials"; \
	fi
	@echo "✅ Setup complete!"

