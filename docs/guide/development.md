# Development Guide

This guide describes the tooling, starter command, documentation checks, and agent adapters that
every project copied from the template starts with. The project's own product behavior is indexed
under [current implementation](../impl/current.md).

## Setup

Install Git, Make, and uv, then run:

```bash
make bootstrap
make doctor
make run
```

The lockfile is committed. After changing dependencies in `pyproject.toml`, run `make lock` and
include the resulting `uv.lock` change.

## Make targets

The root `Makefile` only sets the project root and includes the target groups under `make/`:
`config.mk` holds shared variables and recipe helpers, and `gates.mk`, `env.mk`, `checks.mk`, and
`docs.mk` each start a `##@` section. `make help` runs `make/help.awk`, which lists targets by
section in include order. Add a target to the group it belongs to, with a `## description`.

## Quality workflows

`make ci` is the required fast gate. GitHub Actions runs its explicit alias, `make ci-github`, on
Python 3.12 and 3.13 after `uv sync --locked --extra dev`. It checks formatting, Ruff rules, mypy,
complexity, shell scripts, Markdown style, documentation links, specification and plan integrity,
and tests.

Ruff also refuses `print()` (`T20`), an `except` that swallows every exception (`BLE`), and dates
without a time zone (`DTZ`). mypy runs in strict mode.

`make quality` adds branch coverage and source/wheel builds. Run it before release
or after changing project infrastructure. `make quality-report` reports files over the 250-line soft
limit without turning cohesion into a numeric failure.

## Direct uv commands

Make targets are the stable workflow. For one-off dependency debugging:

```bash
source scripts/shared/common.sh
apy_load_env
uv <command>
```

This resolves `DATA_DIR`, moves supported tool caches with it, and avoids cross-filesystem link
warnings.

## Runtime artifacts

Write generated data under `$DATA_DIR/<method>/<run-id>/`. Use a stable method name and a unique run
id. Keep fixtures under `tests/` only when they are small, deterministic, safe to publish, and
required for CI.

`.env.example` declares `DATA_DIR=.data`, and relative values resolve against the project root.
Ruff, mypy, pytest, and complexipy caches stay below the same root. `.gitignore` excludes runtime
artifacts, local environments, secrets, caches, and root build outputs without hiding same-named
source subpackages.

## Starter identity

The `agent_py` package provides a typed `ProjectInfo` value through `project_info()`. It reports
the distribution name, import package, and installed version, with a source-checkout fallback when
distribution metadata is unavailable. `src/agent_py/cli.py` owns argument parsing, and
`agent-py info`, run by `make run`, logs the same identity as a packaging and executable-path smoke
test. `tests/test_metadata.py` and `tests/test_cli.py` cover the API and command boundary.

Replace this identity during [project customization](project-start.md#customize-the-project)
after the owner approves the specification.

## Documentation checks

`plan_model.py` reads the capability registry and task metadata. `plan_integrity.py` checks group
placement, lane statuses, required metadata, registry order, and forward-only language.
`plan_dependencies.py` checks open task references across both lanes for unknown IDs, cycles and
required work that depends on optional work. For each capability it checks that exactly one task
closes each nonempty set of required or optional work. That task must have a nonempty
[`Group audit` field](planning-workflow.md#group-audits) and a prerequisite path to every other
task in the set. The optional audit must also wait on required work. The check sees the graph.
Reviewers verify the two verdicts, independence and evidence.

`make plan-status` and `agent-py-plan` use `plan_summary.py`. They count work and surface lane
priority after filtering tasks whose explicit prerequisites are still open. Contributors verify
manual prerequisites before taking a task.

`make plan-task TASK=<id>` (or `agent-py-plan task <id>`) prints what is needed to start one open
task, so that nobody has to read the whole plan and specification. `plan_brief.py` renders it from
the current files:

- the plan text before the first task section, which holds the rules for every task;
- the task in full, with its line range in the plan;
- the open tasks of its group in both lanes, in full when the task carries the `Group audit` field;
- the open tasks it requires and the tasks that must be updated when it is accepted;
- the specification section that `Serves` links. A section over 10,000 characters that has
  subsections is printed up to the first one, followed by the line range of each;
- the other project links in the task, and its existing record or the next unused record name.

The brief goes to standard output. An unknown ID exits with status 1 and names close matches. A plan
with integrity findings is still printed, with a warning. `markdown_sections.py` splits a document
into headings and line ranges for this command and for the link check.

`make lint-spec-plan` also runs `research_register.py` over the
[closed-research register](../impl/future-research.md). It reports, with the register line:

- a `##` heading that is not a backticked task id followed by ` -- ` and the question;
- a section whose id is still an open task in the plan, or appears twice;
- a missing, repeated, out-of-order, or empty `Question`, `Answer`, `Reopening condition`, or
  `Do not re-run` part. Part headings match without case, and extra `###` subsections are allowed;
- a `- Reopening task:` line that is not a list of backticked IDs, or that names a task not open in
  either plan lane. When the owning task leaves the plan, the check fails until the section is
  updated.

Fenced examples are ignored, so the register header can show the section shape. The plan's
forward-language check does not read the register, which records history by design, and
`make plan-status` does not read it either. Reviewers judge whether a reopening condition is a
number or a change in the world.

`make format-md` uses `markdown_format.py` to rewrap long paragraphs in the Markdown files that
differ from the last commit, including new ones. `make format` and `make lint-md` run it, so
`make ci` does too. It never opens unchanged files, so a clean checkout such as the one in GitHub
Actions is only checked.

When a paragraph, list item, or quotation has a line over 100 characters, the whole paragraph is
wrapped again. Lines break only between words, and each code span and link stays on one line when it
fits. Everything else keeps its lines: paragraphs that fit, headings, tables, code, and blank lines.
A file is written only when the rendered document stays the same; otherwise the command logs a
warning and the lint reports the long line.

`make lint-doc-links` uses `doc_links.py` to validate relative links and heading anchors before a
Git commit is required. It follows links that wrap over lines and ignores fenced code. Fixtures in
`tests/quality/` exercise the failure cases of every check, including invalid task graphs,
cross-lane scheduling, and refused register shapes, rather than only asserting that the repository
passes.

## Agent instructions

[AGENTS.md](../../AGENTS.md) contains shared rules and points agents to the relevant workflow.
Use repository checks to enforce testable rules and keep detailed procedures in this guide.

- Codex discovers the root policy and supports discovery of narrower instructions along the
  working-directory path. [Codex instruction discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
- Claude Code expands the `@AGENTS.md` import in [CLAUDE.md](../../CLAUDE.md).
  Use `/memory` to inspect loaded instructions. [Claude Code memory](https://code.claude.com/docs/en/memory)
- Cursor Agent uses the root policy directly. Projects copied from the template can add scoped
  project rules for directory-specific guidance. [Cursor rules](https://cursor.com/docs/rules)
- [GEMINI.md](../../GEMINI.md) routes Gemini contributors to the shared policy.
- For another CLI, include a request to read `AGENTS.md` in the opening prompt or reference it
  from a tool-specific instruction file. Verify the agent can state the current constraints
  and handoff rules. Keep product-specific steering in the shared policy.
