# Shared variables and recipe helpers for agent-py make targets.
VENV := $(PROJECT_ROOT)/.venv
PY := $(VENV)/bin/python
PYTHON_VERSION ?= 3.12
DATA_DIR ?= .data
DATA_ROOT := $(if $(filter /%,$(DATA_DIR)),$(DATA_DIR),$(PROJECT_ROOT)/$(DATA_DIR))

# Tool caches live under DATA_DIR so the project root stays clean.
export RUFF_CACHE_DIR := $(DATA_ROOT)/cache/ruff
export MYPY_CACHE_DIR := $(DATA_ROOT)/cache/mypy
PYTEST_CACHE := -o cache_dir=$(DATA_ROOT)/cache/pytest

# Prefix for a recipe line that needs .env, DATA_DIR, and the uv link mode resolved.
WITH_ENV = source "$(PROJECT_ROOT)/scripts/shared/common.sh"; apy_load_env;

# Recipe guard. Usage: @$(REQUIRE_VENV).
REQUIRE_VENV = test -x "$(PY)" || { echo "ERROR: run 'make bootstrap' first"; exit 1; }
