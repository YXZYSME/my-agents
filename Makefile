.PHONY: install install-all test lint format run new-agent new-skill docs clean help

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

install: ## Install core dependencies with uv
	uv sync

install-all: ## Install all dependencies including all framework extras
	uv sync --all-extras

test: ## Run test suite with pytest
	uv run pytest tests/ -v --tb=short

lint: ## Run linting (ruff + mypy)
	uv run ruff check .
	uv run mypy .

format: ## Auto-format code with ruff
	uv run ruff format .
	uv run ruff check --fix .

run: ## Run the default LangGraph ReAct agent example
	uv run python -m examples.langgraph.react_agent

new-agent: ## Scaffold a new agent (usage: make new-agent NAME=my_agent)
	uv run python scripts/new_agent.py $(NAME)

new-skill: ## Scaffold a new skill (usage: make new-skill NAME=my_skill)
	uv run python scripts/new_skill.py $(NAME)

docs: ## Open documentation
	@echo "Documentation available in docs/"
	@ls docs/

clean: ## Remove build artifacts and caches
	rm -rf .skills-data/ __pycache__/ .pytest_cache/ .mypy_cache/ .ruff_cache/
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

docker-up: ## Start development services (Redis, Postgres, ChromaDB)
	docker compose up -d

docker-down: ## Stop development services
	docker compose down
