# Markdown, links, and specification and plan integrity.
##@ Documentation and Planning

.PHONY: format-md lint-md lint-doc-links lint-spec-plan plan-status plan-task plan-prompt plan-diff

format-md: ## Format the Markdown files that differ from the last commit
	@"$(PY)" -m agent_py.quality.markdown_format --root "$(PROJECT_ROOT)"

lint-md: format-md ## Format changed Markdown, lint all of it, and then validate relative links
	@"$(PY)" -m pymarkdown scan -r README.md AGENTS.md CLAUDE.md GEMINI.md docs
	@$(MAKE) --no-print-directory lint-doc-links

lint-doc-links: ## Check that relative Markdown links and anchors resolve and code fences close
	@"$(PY)" -m agent_py.quality.doc_links --root "$(PROJECT_ROOT)"

lint-spec-plan: ## Check capability registry, plan tasks, closed-research register and records index
	@"$(PY)" -m agent_py.quality.plan_integrity --root "$(PROJECT_ROOT)"
	@"$(PY)" -m agent_py.quality.research_register --root "$(PROJECT_ROOT)"
	@"$(PY)" -m agent_py.quality.record_index --root "$(PROJECT_ROOT)"
	@"$(PY)" -m agent_py.quality.record_outcomes --root "$(PROJECT_ROOT)"
	@"$(PY)" -m agent_py.quality.known_limits --root "$(PROJECT_ROOT)"

plan-status: ## Count tasks by lane and status and show priority and next-task prompts
	@"$(PY)" -m agent_py.quality.plan_summary --root "$(PROJECT_ROOT)" \
		--data-dir "$(DATA_ROOT)"

plan-task: ## Print one open task with its rules, dependencies and specification section (TASK=<id>)
	@test -n "$(TASK)" || { echo "ERROR: set TASK=<task id>"; exit 1; }
	@"$(PY)" -m agent_py.quality.plan_summary --root "$(PROJECT_ROOT)" \
		--data-dir "$(DATA_ROOT)" task "$(TASK)"

plan-prompt: ## Print only the next task prompt for an agent CLI (LANE=agent|human)
	@"$(PY)" -m agent_py.quality.plan_summary --root "$(PROJECT_ROOT)" prompt "$(or $(LANE),agent)"

plan-diff: ## List plan tasks removed, added and changed since BASE (default: where the branch left main)
	@"$(PY)" -m agent_py.quality.plan_summary --root "$(PROJECT_ROOT)" diff $(if $(BASE),"$(BASE)")
