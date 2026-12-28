# Locked environment, installed package identity, and distributions.
##@ Environment

.PHONY: bootstrap venv env-check lock doctor run build

bootstrap: ## Create/update .venv from uv.lock with development tools
	@command -v uv >/dev/null 2>&1 || { echo "ERROR: uv is required"; exit 1; }
	@$(WITH_ENV) uv sync --locked --extra dev --python "$(PYTHON_VERSION)"

venv: bootstrap ## Alias for bootstrap

env-check: ## Check that .venv matches uv.lock
	@$(WITH_ENV) uv sync --frozen --extra dev --python "$(PYTHON_VERSION)" --check >/dev/null 2>&1 || \
		{ echo "ERROR: $(VENV) does not match uv.lock; run make bootstrap"; exit 1; }

lock: ## Refresh uv.lock after dependency changes
	@$(WITH_ENV) uv lock

doctor: ## Verify required tools, files, and the installed package
	@command -v git >/dev/null
	@command -v uv >/dev/null
	@command -v make >/dev/null
	@test -f pyproject.toml -a -f uv.lock -a -f AGENTS.md
	@$(REQUIRE_VENV)
	@"$(PY)" -c 'import agent_py; print(agent_py.project_info().distribution)'

run: ## Run the starter project identity command
	@test -x "$(VENV)/bin/agent-py" || { echo "ERROR: run 'make bootstrap' first"; exit 1; }
	@"$(VENV)/bin/agent-py" info

build: ## Build source and wheel distributions
	@$(WITH_ENV) uv build
