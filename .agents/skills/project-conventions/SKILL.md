---
name: project-conventions
description: Coding standards and conventions for the agentic monorepo template
version: 1.0.0
authors:
  - YXZYSME
tags:
  - conventions
  - standards
  - python
triggers:
  - "writing code"
  - "creating files"
  - "code review"
---

# Project Conventions Skill

## Overview

This skill provides coding standards and conventions for the agentic monorepo template. Load this skill when writing or reviewing code to ensure consistency.

## Instructions

### Python Standards

1. **Imports**: Always include `from __future__ import annotations` as the first import
2. **Type Hints**: All function parameters and return types must have type hints
3. **Docstrings**: Use triple-quote docstrings on all public classes and methods
4. **Line Length**: 99 characters maximum
5. **Formatting**: Follow ruff defaults — run `make format` before committing

### File Structure

- Each module should have an `__init__.py` with explicit exports
- Agent directories follow the pattern: `agent.py`, `prompts.py`, `config.yaml`
- Skill directories follow the pattern: `SKILL.md`, `scripts/`, `references/`

### Async Patterns

- Prefer `async def` for I/O-bound operations
- Use `asyncio.gather()` for concurrent operations
- All base classes provide both sync and async interfaces

### Configuration

- Use Pydantic `BaseSettings` for environment-based config
- Use YAML files for static configuration
- Never hardcode API keys or secrets

### Testing

- Unit tests go in `tests/unit/`
- Integration tests (requiring services) go in `tests/integration/`
- End-to-end tests go in `tests/e2e/`
- Use pytest fixtures defined in `conftest.py`

### Git Workflow

- Run `make lint` and `make test` before committing
- Write descriptive commit messages
- Keep PRs focused on a single concern
