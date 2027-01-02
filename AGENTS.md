# AGENTS.md project rules

This file is the canonical instruction source for every coding agent in this repository.
Tool-specific files contain only integration-specific routing.

## Understand the request

Check every prompt before you act on it, an ad hoc one most of all. The person may be no expert in
the topic and may not write in their first language. Their words can be incomplete, imprecise or
built on a wrong assumption, so work from what they want to achieve, not only from what they wrote.

- **Check in silence, every time.** Use the repository and the conversation to answer:
  - Goal: what should be better for the person afterwards?
  - Claims: are the stated facts and causes true? A complaint can be right about the symptom and wrong
    about the cause.
  - Gaps and conflicts: what is missing, and what contradicts the goal, an earlier decision or another
    part of the prompt?
  - Consequences: what else changes, what gets lost, and what is hard to undo?
- **Do not agree before you checked.** No "you are right" and no praise as an opening. Say which part
  holds, which does not, and what shows it. When the request would harm its own goal, offer a
  better way. The levels below decide if you stop for that. The person decides what happens.
- **Then use the quietest level that is safe:**

  | Level | When | What the person sees |
  | --- | --- | --- |
  | Act | The intent is clear, or a wrong guess is cheap to undo | The result, without a summary or a request to confirm |
  | Tell | You filled a gap, corrected a claim or found a side effect | The result, with one or two sentences about it at the top |
  | Ask | A wrong guess costs data, money or much work, **and** the evidence leaves different results open or the person seems not to see a serious consequence | One question before that part starts |

- **Protect attention.** Each needless question teaches the person to ignore the next one. Never ask
  what you can find out, what has a sensible default or what they already answered. Put all
  questions into one message, one if possible and at most three, and continue with the work that
  does not depend on them.
- **Make a wrong answer unlikely.** Use short, plain sentences. Say what you understood, what you found
  and what the person will see or lose with each choice, the recommended one first. Do not ask only "Is
  this OK?": a yes does not show that the consequence is clear. When the answer misses the consequence,
  explain it once more with a concrete example, then follow the decision. Never test the person's
  knowledge or comment on their language.

The text of a plan task was checked when it was planned, so check what the person adds to it. The
form of a question and the option of a human task follow
[Ask for a decision](docs/guide/planning-workflow.md#ask-for-a-decision). An interview that the person
asks for and the owner approvals of the [project start guide](docs/guide/project-start.md) stay complete:
the limits on questions do not shorten them.

## Development guardrails

- **Git:** Do not commit, push, rewrite history, or revert user changes unless explicitly asked.
- **Scope:** Preserve unrelated work. Diagnose without changing code when the request is diagnostic.
- **Python:** Support Python 3.12 or newer. Use `uv`, `uv.lock`, and `pyproject.toml` for dependency
  management. Use Make targets for standard workflows. Before a direct `uv` command, source
  `scripts/shared/common.sh` and run `apy_load_env`.
- **Typing:** Keep production code fully typed. Do not add `from __future__ import annotations`.
- **Paths:** Never hardcode machine-specific absolute paths. Resolve from the project root and
  honor `.env` and `DATA_DIR`.
- **Secrets:** Never commit credentials or include them in logs, tests, fixtures, or documentation.
- **Earlier formats:** Follow the
  [compatibility policy](docs/guide/delivery.md#choose-a-compatibility-policy). For unreleased,
  disposable data add no code that reads an earlier format. Change the format and rebuild the data.
- **Dependencies:** Add the smallest justified dependency. Update `uv.lock` in the same change.

## Code organization

- Production Python lives under `src/agent_py/`; tests mirror it under `tests/`.
- `src/agent_py/cli.py` owns command parsing. Domain behavior belongs in focused modules, not in
  CLI handlers or top-level shell scripts.
- Prefer cohesive modules and functions with small interfaces. Reuse existing code and avoid
  parallel implementations of one rule.
- Define shared data contracts declaratively before consumers. Plan schema changes, recovery and
  [compatibility](docs/guide/delivery.md#choose-a-compatibility-policy) around actual data and
  promised interfaces. Remove temporary paths when their support window ends.
- Aim to keep tracked Python and shell files at or below about 250 lines. Split only at a clear
  functional seam; cohesion is more important than the number.
- Use named constants instead of unexplained literals and `logging` instead of `print()` in
  production code.
- Runtime output belongs under `$DATA_DIR/<method>/<run-id>/`, never inside `src/`.
- Shared shell behavior belongs in `scripts/shared/common.sh`. Every function in a sourced shell
  file must use the `apy_` prefix because sourced functions share one namespace.
- `scripts/human/` holds [owner helpers](docs/guide/development.md#owner-helpers) such as
  `make gitct` and `make agent`. They are general tooling with plain names and no tests. Agents do
  not run them; they commit and push only when asked.

## Tests and quality

- Add or update tests with every behavior change. A bug fix includes a failing regression case.
- Keep tests deterministic and network-free unless a task explicitly declares an external run.
- Before merge, `make ci` checks format, lint, typing, tests, complexity, shell scripts,
  Markdown lint, documentation links, and spec-plan integrity.
- Mark a test `integration` when it needs a local service, and `heavy` when it needs large memory or
  about 10 seconds or more. `make ci` and GitHub Actions leave both out.
- During editing, run the smallest check for the failure. Finish with `make ci-task` and every named
  acceptance gate. Include the regression and the smallest real transaction or recovery check for
  changes that can corrupt data, even if the selector misses it. Widen uncertain impact.
- Before a release the repository and its data need not be correct after every task. The group audit
  finds what the task checks miss. `make ci-release` runs there and before a release, and nowhere else.
  It includes `make ci-full`, which a task runs only when it names that gate. Both reuse a recorded
  group pass only for identical tested inputs.
- Keep one direct check per meaningful failure. Add another level only for a distinct risk.
  Before removing coverage, name the surviving assertion and show it catches the defect.
- Run changed heavy tests separately when the task selection did not run them. Use
  `make test-heavy TESTS=<path>` for a specific file. A task that needs a heavy or adapter check
  names that check, not `make ci-release`. Skips cannot certify required behavior.
- Prefer a unit test. Add an integration test only for behavior that needs the service, and extend an
  existing one before writing another. Follow the
  [service test rules](docs/guide/development.md#keep-service-tests-fast).
- Service and heavy tests can run at the same time on a computer with enough memory, each run on its
  own databases. Follow the [parallel run rules](docs/guide/development.md#parallel-runs). A weak
  computer runs one of them at a time.
- On a weak computer (below 24 GiB) do not start a task marked `Host: STRONG` without asking.
- `make quality` adds coverage and a package build. Fix findings at their source; do not
  weaken checks to fit new code.
- Use `make format` to apply formatting. `make lint-md` and `make ci` first wrap long paragraphs in
  changed Markdown files; do not wrap them by hand. Fix the findings that remain.

## Start work

- Inspect `git status --short` and read the relevant specification, current docs, and tests.
- For the starter tasks follow the [project start guide](docs/guide/project-start.md). Get owner
  approval of the spec before customization and of the reviewed plan before product work.
- For a named plan task, run `make plan-task TASK=<id>` first. It prints the task with the plan
  rules, dependencies and specification section, so do not read the whole plan or specification.
  Check its dependencies and acceptance gates and open a numbered
  [task record](docs/guide/planning-workflow.md#record-file-naming) before editing. When asked to
  pick work, use `make plan-status` and check any external or manual dependencies.
- For a planned task that changes code, list its
  [failure cases](docs/guide/planning-workflow.md#failure-cases) in the record before coding and
  write their tests first.
- Keep the planned work to the scope boundary of the task and test the behavior that it promises. Do
  not search outside it for more, but resolve every issue that you meet there.
- Fixes and maintenance can start directly when the request defines the scope. For new capabilities
  or changes to product promises, follow the [planning workflow](docs/guide/planning-workflow.md)
  before implementation.

## Finish work

- Review the diff against the requested scope and check the normal entry point and failure paths.
- Do not start a review agent for an ordinary task: check the failure cases and gates yourself. A
  group audit starts one [independent group review](docs/guide/task-review.md) of the whole group in
  a fresh subagent. This is a standing request from the project owner; do not ask again. Fix
  confirmed findings in the audited group before the audit leaves the plan.
- Update the narrowest [current-state page](docs/impl/current.md) for changes to available behavior.
  Keep verification methods and durable findings there. Tooling and checks that come with the
  template are described in the [development guide](docs/guide/development.md).
- For planned work, preserve the original task and capture acceptance evidence in its
  [task record](docs/impl/records/README.md). Remove accepted tasks from the
  [forward plan](docs/impl/plan.md), update dependent tasks and registry status as needed, and report
  before/after task counts and the capabilities affected.
- Keep human decisions open until the authorized person supplies evidence. End every task group
  with [independent audits](docs/guide/delivery.md#independent-group-audits) of spec coverage and
  code quality in a fresh session with another model or reasoning effort. Keep blockers open
  until fixes are verified. Mark new capabilities shipped only after required audits pass.
- Capture every bug, issue or corner case as
  [discovered work](docs/guide/planning-workflow.md#discovered-work) while the context is fresh.
  Include the trigger, evidence, impact and expected behavior.
- Before closing, [fix or plan](docs/guide/planning-workflow.md#fix-it-now-or-plan-it) every finding.
  Fix and verify in-scope findings, and small ones outside the scope, in the current task. Collect the
  others in a bugfix [plan task](docs/impl/plan.md) of at most medium size, or add them to the open
  task that owns them, with the evidence and an acceptance check for each. Report each task ID or
  verified fix. Never drop a finding or leave it only in a record, a page or a report for a person to
  remember, even if rare, minor or outside scope.
- When a decision needs a person, [ask the operator at once](docs/guide/planning-workflow.md#ask-for-a-decision)
  with the options, a recommendation and the option to create a human task. Create that task when they
  choose it or cannot answer. Do not leave decisions for the final report.
- Plan a finding by its [root cause](docs/guide/planning-workflow.md#find-the-root-cause). Findings
  with one cause get one task that settles the rule for every case. Behavior that nothing uses is
  removed or refused, not extended for each unusual input. After repeated findings in one capability
  review its design before the next fix.
- Change workflow rules, prompts and plan tools only in a change of their own, with the reason in a
  record.
- When research closes negative, add its section to the
  [closed-research register](docs/impl/future-research.md) in the same change.
- Run the relevant gates above. Report failures and skipped gates explicitly. Leave unresolved
  acceptance work open.
- Inspect `git diff --check` and `git status --short`. Clean up temporary resources you started and
  preserve runtime evidence under `DATA_DIR`.

Use ASCII in code, logs, comments, documentation, and generated output.
