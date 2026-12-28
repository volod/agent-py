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

`make bootstrap` creates `.venv` from the lockfile with the development tools and Python 3.12, whatever
Python the system has. uv downloads that version when it is missing. For another supported version, name
it: `make bootstrap PYTHON_VERSION=3.13`. Make targets use this environment. Run the installed plan
command from it with `.venv/bin/agent-py-plan`.

The lockfile is committed. After changing dependencies in `pyproject.toml`, run `make lock` and
include the resulting `uv.lock` change.

## Make targets

The root `Makefile` only sets the project root and includes the target groups under `make/`:
`human.mk` comes first because its owner helpers can take words as arguments. `config.mk` holds
shared variables and recipe helpers, and `human.mk`, `gates.mk`, `env.mk`, `checks.mk`, and
`docs.mk` each start a `##@` section. `make help` runs `make/help.awk`, which lists
targets by section in include order. Add a target to the group it belongs to, with a
`## description`.

## Quality workflows

`make ci` is the required merge gate. GitHub Actions runs its explicit alias, `make ci-github`, on
Python 3.12 and 3.13 after `uv sync --locked --extra dev`. It checks formatting, Ruff rules, mypy,
complexity, shell scripts, Markdown style, documentation links, specification and plan integrity,
and tests.

Ruff also refuses `print()` (`T20`), an `except` that swallows every exception (`BLE`), and dates
without a time zone (`DTZ`). mypy runs in strict mode.

`make quality` adds branch coverage and source/wheel builds. Run it before release
or after changing project infrastructure. `make quality-report` reports files over the 250-line soft
limit without turning cohesion into a numeric failure.

## Test tiers

Start with a failure that matters to a user. Keep a direct check at the lowest level that can catch
it. Combine permutations of one rule. Keep separate tests for distinct risks such as a wrong owner
in the resolver and a second active owner under concurrent SQL writes. Avoid testing helper call
order without a behavioral reason. Retire a redundant case only after naming the surviving assertion
and showing that a representative defect still fails it.

| When | Required evidence |
| --- | --- |
| Editing | The smallest relevant example or regression |
| Finish a task | `make ci-task` plus named gates and any missing risk-specific checks |
| Merge | Complete service-free `make ci` on supported Python versions |
| Group audit | `make ci-release` on the audited inputs and the group's own boundary checks |
| Release | `make ci-release` plus installation, upgrade, recovery and environment evidence |

### How a task selects tests

`make test-task` runs the tests without the static checks. `make ci-task` adds static checks and
runs only Markdown, links and plan checks for prose alone. Both compare the working tree with HEAD,
including staged and untracked files. Use `BASE=<revision>` for an earlier starting point. The
selection includes any other pending work in that diff.

`src/agent_py/quality/task_policy.py` maps production paths to unit suites and named transaction
cases. Paths under `BOUNDARIES` also run the corresponding service-free domain suite.
`tests/task_gate.py` collects candidate files without starting services. It uses pytest markers
after fixture resolution to run ordinary changed tests and the required service cases once. Heavy
tests in changed files run separately. A missing case or a skipped required test fails the gate.

Use the selection as a minimum. Run the actual regression even when its file did not change. For
persistence, permissions or concurrency, verify the smallest real failure across that boundary.
Update the map when ownership changes. Unmapped inputs, shared fixtures, deleted tests, migrations,
shared contracts, journals and an empty diff select every unit test and every named transaction case.
The other service tests run in the group gate, at the group audit.

`make ci-full` records a successful run in `$DATA_DIR/cache/full-suite.json`, outside Git.
`make plan-status` reports whether the pass covers current inputs. The digest includes new files and
configuration templates under `docs/`. It excludes prose and owner helpers. A change to tested
inputs during the run prevents recording. A task that widens to a covered group run still runs
static checks, and `make ci-release` then adds only the heavy tests and adapters. For changed
services or environment, run the gate again. Each computer keeps its own pass, and without one the
gate runs.

### Configuring a project

Mark service tests `integration` and large or long tests `heavy`. Configure `LOCAL_PYTEST` in
`make/config.mk` to start only disposable services and restore their prior state. Use
`make test-integration TESTS=<path>` or `make test-heavy TESTS=<path>` to select a file.

With the first service, name the required history node in `GROUP_CASES` and its task boundaries in
`BOUNDARIES`. Run a small connected history through normal entry points. Include a duplicate, late
correction, withdrawal, interruption after durable append, retry, reviewed ownership change and
private data. Check independent expected and forbidden rows. Recover twice from durable inputs,
compare with the live projection and ensure the inputs did not change. Keep independent transaction,
privilege and migration checks. Require each named case to execute. The starter permits empty
service and heavy tiers until configured.

Use `LOCAL_ADAPTERS` for disposable adapter targets and the paths that require them during a task.
Each target must verify its pin, test permissions and retry, and run pytest with
`--require-runs=live` for its required `LIVE_CASES`. Add required scale checks to `RELEASE_CASES`.
At release verify clean install, supported upgrade and restoration on isolated data. Keep production
access out of development and use only authorized representative data in isolation.

### Keep service tests fast

These choices keep database tests short on a small computer without weaker checks. Add each one with
the first tests that need it.

- Write a unit test when the behavior does not need the service.
- Test against the real service. A mock hides the defects that these tests exist for, and disk writes
  are rarely what takes the time.
- Create the databases once per session: the schemas and reviewed seeds in a template database, and
  a clone of it for each test process. No test creates its own, except a heavy one that drops the
  schemas, kills a process or needs an empty server.
- Isolate journals and archives per case. Roll the transaction back after each test. Tests that must
  commit share one database of the process and start by emptying its tables.
- Put the cases of one rule in one test that returns to a savepoint after each case, instead of
  parameters that each prepare the database again.
- Empty intact schemas instead of recreating them. Compare a fingerprint of the catalog with the one
  after a verified creation, and recreate when anything differs. Tests of the creation itself always
  use the real one. Test that the shortcut leaves the rows of a real one: a table that it forgets leaks
  data between tests.
- Lock the tables before emptying them in a transaction that also changes their grants. Otherwise it
  can deadlock with PostgreSQL's automatic `ANALYZE`.
- Do not test the test tooling at length. One test for each promise is enough.
- Size parallel workers to the CPUs and the free memory, let tests wait while memory is short, and run
  heavy tests one at a time on a weak computer.
- Let the limits of the service follow the computer too. PostgreSQL allows 100 connections by default.
  With 6 for each worker, every computer stops at 15 workers, however many CPUs it has. Set
  `max_connections` from the CPU count when the service starts, and check that its lock table fits.
- Turn on parallel service tests with `SERVICE_PARALLEL` in `make/config.mk` only after each process
  has databases of its own.

### Parallel runs

Unit tests run in parallel processes (pytest-xdist). `tests/parallel_runs.py` starts one for each CPU
that has 0.5 GiB of free memory, so a larger computer uses its resources without a setting. The run
prints the count. `PYTEST_WORKERS=<n>` overrides it and `PYTEST_WORKERS=0` runs one process. Give each
test its own files and no order.

A computer with enough memory can run service tests, heavy tests and an adapter gate at the same time.
Before a project allows it, each of these must hold:

- Each run creates its own databases and drops only those. A shared server is enough.
- Each run knows how many others share the computer, and takes only its part of the memory, the CPUs
  and the connections. Two runs that start together otherwise count the same free memory twice.
- The larger part goes to the run that gains from more workers. Measure the gate both ways: equal parts
  can make it slower than running the stages in turn.
- A test that measures time waits for the tests of the other runs too, not only for those of its own.
- One owner starts the shared services and stops them after the last run. A run that stops a server when
  it ends would break the others.
- Every run has its own log, all of them finish, and one failure fails the gate.
- A weak computer, or one whose free memory holds less than one heavy worker for each run, runs them
  one after another without a different command.

## Direct uv commands

Make targets are the stable workflow. For one-off dependency debugging:

```bash
source scripts/shared/common.sh
apy_load_env
uv <command>
```

This resolves `DATA_DIR`, moves supported tool caches with it, and avoids cross-filesystem link
warnings.

## Owner helpers

Helpers that the project owner runs by hand live in `scripts/human/` and `make/human.mk`, travel
with the checkout and need nothing beyond Git, Bash and, for `agent` and `ask`, the `claude` or
`codex` CLI. Each one runs directly as `scripts/human/<name>.sh` as well. A typical task cycle is
`make gitnew <slug>`, `make agent`, `make review`, `make gitct "<task>"`.

| Command | Effect |
| --- | --- |
| `make gitnew <slug words>` | Update the default branch fast-forward only, delete local branches merged into it and start `<prefix>-<next number>-<slug>`; a full name such as `ap-30-slug` is used as given |
| `make agent` | Start an interactive `claude` session on the next ready plan task; the session stays open for follow-up. `A=codex` selects Codex and `L=human` the human lane |
| `make ask "<question>"` | Start a read-only agent session that answers with `file:line` evidence, records, spec sections and commits, and names three places to read next (`A=codex`) |
| `make trace <term>` | List where a task ID, file, symbol, error code or phrase appears: plan, records, specification, current state, other docs, code and tests, then its commits. `N` sets lines per area (15) |
| `make review` | Map the branch since it left the default branch: commits, files by area, new files, code over 250 lines, dependency changes, added `TODO`s, task record status and verdict, and `make plan-diff`. `BASE=<rev>` sets the start |
| `make gitct "<task name>"` | Stage the whole tree, commit `<PREFIX> \| implemented <task name>`, push with upstream tracking and print the GitHub pull request link |
| `make gitct <words>` | The same with the message as typed: `make gitct "finished audit" task-id` commits `<PREFIX> \| finished audit task-id` |
| `make helpers-sync` | Show how `scripts/human/` and `make/human.mk` differ from the template and copy its files after confirmation; local-only helpers stay. `HELPERS_TEMPLATE` names another source |

`gitct` takes `<PREFIX>` from the branch name: `ap-24-compact-keys` and `feature/ap-24-slug`
give `AP-24`. It refuses a branch without that identifier, a detached HEAD, an empty change
and staged whitespace errors. It lists the staged files and asks before it commits; an answer of
`n` keeps the changes staged. `GITCT_REMOTE` selects a remote other than `origin`. `gitnew` takes
the prefix and number from the newest `<PREFIX>-<N>` commit subject and branch names, and refuses
to start while the tree has changes.

`gitct`, `gitnew`, `trace` and `ask` take their words as arguments. When one of them is the first
goal, the root `Makefile` reads only `make/human.mk`, so words such as `lint` or `test` never start
those targets. For `gitct`, one argument, quoted or a single word, gets the default verb
`implemented`, and several arguments form the message as typed. Make itself reads a word with `=`
as a variable and a word that starts with `-` as an option; pass such a message as
`make gitct M="<task name>"`.

A new owner helper follows the same rules:

- It is a standalone executable script in `scripts/human/` that sources `lib.sh` for shared steps.
  It is general tooling, not project code: it uses plain names without the project function
  prefix, and it has no tests or coverage target. Check it by hand once when it changes;
  `make shell-lint-gate` still checks it.
- It shows what it will do and asks before an outward or irreversible action. An interactive
  helper refuses to run without a terminal on standard input, so agents cannot start it.
  Read-only helpers such as `trace` and `review` change nothing and need no terminal.
- Its Make target lives in `make/human.mk`, which the root `Makefile` includes before anything else.
  A helper that takes words joins `HUMAN_ARG_GOALS`. Read a command-line variable such as `M` in
  the recipe as `"$$M"` so that quotes in the value survive.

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

`make plan-status` also counts the open tasks with a `Discovered in` field. When one capability has
four or more in one group, it asks for a [design review](planning-workflow.md#find-the-root-cause)
before the next task there, and `make plan-task` repeats the note in the brief of each such task.
`plan_design.py` holds the number. It is a signal to look for a common cause, not a limit.

`make plan-status` ends with a session prompt for the next ready task in each lane, and
`make plan-prompt LANE=agent|human` (or `agent-py-plan prompt <lane>`) prints only that prompt for
an agent CLI. `plan_prompt.py` keeps one template per lane and fills in only the task ID, so a
hand-edited task cannot break it. Both prompts require a verified fix or a linked plan task with an
acceptance check for each [finding](planning-workflow.md#discovered-work), and collect related ones by
[root cause](planning-workflow.md#find-the-root-cause). A lane with no ready task
gets no prompt, and `plan-prompt` exits with status 1.

`make plan-diff` (or `agent-py-plan diff [BASE]`) compares the plan at a Git revision with the working
tree by task ID. `plan_diff.py` lists removed tasks with their task records, added tasks, and
changed tasks with the names of the fields that changed, after the before and after counts. The
default revision is where the branch left `main`; `BASE=<rev>` selects another, and an unknown
revision exits with status 1.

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

The plan and documentation commands read Markdown with `markdown-it-py`, the one runtime dependency of
the template. `tests/test_installed_commands.py` fails when an installed command imports a package that
only the `dev` extra installs.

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

`make lint-spec-plan` also runs `record_index.py` over the
[task records](../impl/records/README.md). It reports, with the record name:

- a record without an index row, and a row whose link is not a record;
- a sequence that two records or two rows use, a row whose sequence differs from its record, and a row
  out of sequence order;
- a record name without a four-digit sequence, and a row without a sequence or without exactly one
  link;
- an index without its table, and a numbered row outside it. Comments and fenced code do not count;
- a next unused sequence that is not one above the highest used one. `make plan-task` names a new
  record by the same rule.

`record_outcomes.py` runs with it. In every accepted record each row under **Discovered work** must
end with `Fixed`, `False alarm` or a task ID that the plan or another record knows, and findings
outside the table are refused. So an issue cannot stay only documented.

`known_limits.py` runs with it. On the [current-state pages](../impl/current.md) each entry of a section
about known limitations must name an open task of the plan. A true boundary goes to a section
`Boundaries`. When a task leaves the plan, the check points at the entries that it resolved.

A row can link its record inline or by reference. A number that no record and no row uses is not a
finding. The check does not read the records themselves.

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
Git commit is required. It reads each document as rendered Markdown and reports, with the document
and line:

- an inline link or image whose file or heading is missing;
- a link definition, `[label]: target`, whose file or heading is missing. It is reported once at its
  own line, whether or not a reference uses it;
- a reference, `[text][label]` or `[label][]`, without a definition in the same document;
- a code fence that never closes, at the line where it opens. It turns the rest of the page, list item
  or quotation into code. A closing line has the same mark as the opening one, is at least as long and
  has no other text.

External links are not checked. Code, comments and footnote marks give no finding, and neither does
a single bracketed word, which Markdown shows as text when nothing defines it. Brackets directly
after a word, as in `matrix[0][1]`, count as an index when their label has no definition.
Put other adjacent brackets that are not a link, such as `[a-z][0-9]`, in a code span.
`record_index.py` resolves the links of its rows by the same rule.

`markdown_fences.py` holds the one rule for fenced code: backtick, tilde and nested fences, as the
rendered document shows them. The link check uses it for headings, so a link to a heading in a fence
is a missing anchor. The plan, specification, register and index checks use it to skip fenced
headings, fields and rows. Fenced text still counts as the content of a register part.

Fixtures in `tests/quality/` exercise the failure cases of every check, including invalid task
graphs, cross-lane scheduling, and refused register shapes, rather than only asserting that the
repository passes.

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
