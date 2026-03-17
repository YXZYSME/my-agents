#!/usr/bin/env bash
# =============================================================
# Agentic Monorepo — Development Setup Script
# =============================================================
# Usage: bash scripts/setup.sh
# =============================================================

set -euo pipefail

BOLD='\033[1m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
RED='\033[0;31m'
NC='\033[0m'

info()  { echo -e "${GREEN}[INFO]${NC} $1"; }
warn()  { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

echo -e "${BOLD}=== Agentic Monorepo — Setup ===${NC}\n"

# Check Python version
info "Checking Python version..."
if command -v python3 &> /dev/null; then
    PY_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    PY_MAJOR=$(echo "$PY_VERSION" | cut -d. -f1)
    PY_MINOR=$(echo "$PY_VERSION" | cut -d. -f2)
    if [ "$PY_MAJOR" -lt 3 ] || ([ "$PY_MAJOR" -eq 3 ] && [ "$PY_MINOR" -lt 11 ]); then
        error "Python 3.11+ required, found $PY_VERSION"
    fi
    info "Python $PY_VERSION ✓"
else
    error "Python 3 not found. Install Python 3.11+."
fi

# Check uv
info "Checking uv..."
if ! command -v uv &> /dev/null; then
    warn "uv not found. Installing..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
    info "uv installed ✓"
else
    info "uv $(uv --version) ✓"
fi

# Install dependencies
info "Installing dependencies..."
uv sync --all-extras
info "Dependencies installed ✓"

# Set up environment file
if [ ! -f .env ]; then
    info "Creating .env from .env.example..."
    cp .env.example .env
    warn "Edit .env and add your API keys before running examples."
else
    info ".env already exists ✓"
fi

# Check Docker (optional)
info "Checking Docker..."
if command -v docker &> /dev/null; then
    info "Docker $(docker --version | head -1 | awk '{print $3}') ✓"
    echo ""
    info "To start dev services: make docker-up"
else
    warn "Docker not found. Dev services (Redis, Postgres, ChromaDB) won't be available."
    warn "Install Docker: https://docs.docker.com/get-docker/"
fi

echo ""
echo -e "${BOLD}=== Setup Complete ===${NC}"
echo ""
echo "Next steps:"
echo "  1. Edit .env with your API keys"
echo "  2. Run: make run          (run default example)"
echo "  3. Run: make test         (run tests)"
echo "  4. Run: make docker-up    (start dev services)"
echo ""
