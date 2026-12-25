# The required CI gate and the full release gate.
##@ Gates

.PHONY: ci-checks ci ci-github ci-task full-suite-start ci-full ci-release quality code-quality

CI_CHECKS := format-check lint typecheck complexity-gate shell-lint-gate lint-md \
	lint-spec-plan

ci-checks: $(CI_CHECKS) ## Run every static check of the CI gate

ci: ci-checks test ## Run the required local and GitHub CI gate

ci-github: ci ## Explicit GitHub Actions entrypoint

ci-task: ci test-task ## Gate during a task: make ci and make test-task

# The content that the full suite starts on; its pass holds only for that content.
full-suite-start:
	@"$(PY)" -m agent_py.quality.full_suite start --root "$(PROJECT_ROOT)" --started "$(FULL_SUITE_START)"

ci-full: full-suite-start ci test-integration ## Full suite for group audits: make ci and every test that is not heavy; records its pass
	@"$(PY)" -m agent_py.quality.full_suite record --root "$(PROJECT_ROOT)" --started "$(FULL_SUITE_START)"

ci-release: ci-full test-heavy ## Release gate: make ci-full and the heavy tests

quality: ci-checks coverage build ## Run the full local quality suite

code-quality: quality ## Alias for the full local quality suite
