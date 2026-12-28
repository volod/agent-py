# The required CI gate and the full release gate.
##@ Gates

.PHONY: ci-checks ci ci-github ci-task full-suite-start ci-full ci-release quality code-quality

CI_CHECKS := format-check lint typecheck complexity-gate shell-lint-gate lint-md \
	lint-spec-plan

# The checks run at the same time. Markdown is formatted first, so that no check reads a file while it
# changes. The output of each check stays together where make supports it.
ci-checks: env-check format-md ## Run every static check of the CI gate at the same time
	@$(MAKE) --no-print-directory --jobs --keep-going \
		$(if $(filter output-sync,$(.FEATURES)),--output-sync=target) $(CI_CHECKS)

ci: ci-checks test ## Run the required local and GitHub CI gate

ci-github: ci ## Explicit GitHub Actions entrypoint

ci-task: ## Check affected behavior and static rules, with every unit test for shared inputs
	@"$(PY)" -m tests.task_gate --checks --data-dir "$(DATA_ROOT)" --base "$(BASE)"

# The content that the full suite starts on; its pass holds only for that content.
full-suite-start:
	@"$(PY)" -m agent_py.quality.full_suite start --root "$(PROJECT_ROOT)" --data-dir "$(DATA_ROOT)"

.NOTPARALLEL: ci-release ci-full
.PHONY: test-group
test-group: ## Require the project history when service tests exist
	@$(LOCAL_PYTEST) --require-runs=group -m "$(INTEGRATION_TESTS)"

ci-full: full-suite-start ci test-group ## Record service-free and group checks
	@"$(PY)" -m agent_py.quality.full_suite record --root "$(PROJECT_ROOT)" --data-dir "$(DATA_ROOT)"

# Reuses a group pass that tested the same content, as ci-task does.
.PHONY: group-gate
group-gate:
	@"$(PY)" -m tests.task_gate --group --data-dir "$(DATA_ROOT)"

ci-release: group-gate ## Run the group gate, unless its recorded pass covers the content, and every configured heavy test
	@$(LOCAL_PYTEST) --require-runs=release -m "$(HEAVY_TESTS)"
	@"$(PY)" -m tests.task_gate --adapters

quality: ci-checks coverage build ## Run the full local quality suite

code-quality: quality ## Alias for the full local quality suite
