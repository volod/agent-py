# Markdown, links, and specification and plan integrity.
##@ Documentation and Planning

.PHONY: format-md lint-md lint-doc-links lint-spec-plan plan-status plan-task

format-md: ## Format the Markdown files that differ from the last commit
	@"$(PY)" -m agent_py.quality.markdown_format --root "$(PROJECT_ROOT)"

lint-md: format-md ## Format changed Markdown, lint all of it, and then validate relative links
	@"$(PY)" -m pymarkdown scan -r README.md AGENTS.md CLAUDE.md GEMINI.md docs
	@$(MAKE) --no-print-directory lint-doc-links

lint-doc-links: ## Check that relative Markdown links and anchors resolve
	@"$(PY)" -m agent_py.quality.doc_links --root "$(PROJECT_ROOT)"

lint-spec-plan: ## Check capability registry, plan tasks, and the closed-research register
	@"$(PY)" -m agent_py.quality.plan_integrity --root "$(PROJECT_ROOT)"
	@"$(PY)" -m agent_py.quality.research_register --root "$(PROJECT_ROOT)"

plan-status: ## Count tasks by lane and status and show declared priority
	@"$(PY)" -m agent_py.quality.plan_summary --root "$(PROJECT_ROOT)"

plan-task: ## Print one open task with its rules, dependencies and specification section (TASK=<id>)
	@test -n "$(TASK)" || { echo "ERROR: set TASK=<task id>"; exit 1; }
	@"$(PY)" -m agent_py.quality.plan_summary --root "$(PROJECT_ROOT)" task "$(TASK)"
