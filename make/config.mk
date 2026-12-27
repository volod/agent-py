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

# Test tiers by marker. make ci runs the unit tests, make ci-task selects affected tests, make
# ci-full all of them, and make ci-release the heavy tests.
UNIT_TESTS := not integration and not heavy
INTEGRATION_TESTS := integration and not heavy
HEAVY_TESTS := heavy
# Unit tests run in parallel processes. With auto, tests/parallel_runs.py follows the CPUs and the free
# memory of the computer. A number overrides it, and PYTEST_WORKERS=0 runs one process.
PYTEST_WORKERS ?= auto
PARALLEL := -n $(PYTEST_WORKERS)
# Service and heavy tests run in one process until each process has a database of its own. Then set
# this to $(PARALLEL).
SERVICE_PARALLEL :=
# Command of the local tiers. A project whose tests need a service starts it here.
LOCAL_PYTEST = "$(PY)" -m pytest $(PYTEST_CACHE) $(SERVICE_PARALLEL)

# Prefix for a recipe line that needs .env, DATA_DIR, and the uv link mode resolved.
WITH_ENV = source "$(PROJECT_ROOT)/scripts/shared/common.sh"; apy_load_env;

# Recipe guard. Usage: @$(REQUIRE_VENV).
REQUIRE_VENV = test -x "$(PY)" || { echo "ERROR: run 'make bootstrap' first"; exit 1; }
