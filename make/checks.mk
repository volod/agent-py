# Formatting, lint, typing, tests, and code-size checks.
##@ Code Checks

.PHONY: format format-check lint typecheck test test-integration test-heavy test-task coverage \
	complexity-gate shell-lint-gate quality-report

format: ## Format production code and tests with Ruff, and changed Markdown
	@"$(VENV)/bin/ruff" format src tests
	@"$(VENV)/bin/ruff" check --fix src tests
	@$(MAKE) --no-print-directory format-md

format-check: ## Check Python formatting without changing files
	@"$(VENV)/bin/ruff" format --check src tests

lint: ## Run Ruff lint checks
	@"$(VENV)/bin/ruff" check src tests

typecheck: ## Run mypy over production code
	@"$(VENV)/bin/mypy" --python-version "$(PYTHON_VERSION)"

test: ## Run the unit tests in parallel, the set that GitHub Actions runs
	@"$(PY)" -m pytest $(PYTEST_CACHE) $(PARALLEL) -m "$(UNIT_TESTS)"

test-integration: ## Run every test that needs a local service and is not heavy (TESTS=<path>)
	@$(LOCAL_PYTEST) -m "$(INTEGRATION_TESTS)" $(TESTS)

test-heavy: ## Run every test that needs large memory or a long run time (TESTS=<path>)
	@$(LOCAL_PYTEST) -m "$(HEAVY_TESTS)" $(TESTS)

.PHONY: task-unit task-local task-heavy
test-task: ## Run affected tests for the working tree (BASE=<revision>)
	@"$(PY)" -m tests.task_gate --data-dir "$(DATA_ROOT)" --base "$(BASE)"

task-unit:
	@"$(PY)" -m pytest $(PYTEST_CACHE) $(PARALLEL) --require-runs=task -m "$(UNIT_TESTS)" "@$$TASK_LIST"

task-heavy:
	@$(LOCAL_PYTEST) --require-runs=task -m "heavy" "@$$TASK_LIST"

task-local:
	@$(LOCAL_PYTEST) --require-runs=task -m "not heavy" "@$$TASK_LIST"

coverage: ## Run the unit tests and enforce the coverage floor
	@"$(PY)" -m pytest $(PYTEST_CACHE) $(PARALLEL) -m "$(UNIT_TESTS)" --cov=agent_py --cov-report=term-missing

complexity-gate: ## Fail on Radon D-or-worse or cognitive complexity above 15
	@output="$$($(VENV)/bin/radon cc src tests -s -n D)"; \
		if [ -n "$$output" ]; then printf '%s\n' "$$output"; exit 1; fi
	@mkdir -p "$(DATA_ROOT)/cache/complexipy"
	@cd "$(DATA_ROOT)/cache/complexipy"; \
		output="$$($(VENV)/bin/complexipy "$(PROJECT_ROOT)/src" "$(PROJECT_ROOT)/tests" \
		--max-complexity-allowed 15 --failed --ignore-complexity --color no --plain --sort desc)"; \
		if [ -n "$$output" ]; then printf '%s\n' "$$output"; exit 1; fi

shell-lint-gate: ## Check every tracked shell script with bash and ShellCheck
	@find scripts -type f -name '*.sh' -print0 | xargs -0 -r -n1 bash -n
	@find scripts -type f -name '*.sh' -print0 | \
		xargs -0 -r "$(VENV)/bin/shellcheck" -x -P SCRIPTDIR -S warning

quality-report: ## Report Python and shell files over the 250-line soft limit
	@find src tests scripts -type f \( -name '*.py' -o -name '*.sh' \) -print0 | \
		xargs -0 -r wc -l | awk '$$2 != "total" && $$1 > 250 {print}' | sort -nr
