# From an idea to a first plan

Use this with the two tasks in the [forward plan](../impl/plan.md) in a new checkout. Bring one
realistic input, the result you want, a failure you cannot tolerate and any existing requirements.
Redact sensitive examples. Name who can decide scope and who can approve external actions.
For each task, follow [GitHub flow](delivery.md#one-task-on-github) and the
[record and acceptance rules](planning-workflow.md#record-file-naming).

## Approve the spec

Start `create-or-audit-spec`. First identify the sources and their authority. Treat the starter
package description and tooling capabilities as information about the base. They tell you
nothing about the new product's customers.

| What you have | How to proceed |
| --- | --- |
| Only an idea or template text | Interview the owner. Draft the smallest useful workflow from a real example. |
| Notes, a partial draft or competing sources | Map each claim to its source. Keep agreements, flag conflicts and ask about gaps in order of impact. |
| A detailed spec | Audit it against the examples, current constraints and release goal. Show evidence and a minimal diff. A clean audit can leave the text unchanged. |

Keep the original input available. If a draft lives outside the repository, fold approved decisions
into [spec.md](../design/spec.md) or link a maintained design page from it. If the draft replaced
the template spec, reconcile it with the registry and linked sections from the template before
running the checks. Preserve existing user work.

### Run three conversations

Prefer [gstack](https://github.com/garrytan/gstack#install) when available and authorized.
Use the names exposed by your installation. These examples use Claude Code skills and Codex CLI
mentions. With another CLI or no skills, paste the corresponding prompt below after asking the
agent to read `AGENTS.md`, the spec and your inputs. You can also run the interviews yourself.
No install, account, network access or model-specific file is required by the template.

| Review | Claude Code | Codex CLI | Bring back |
| --- | --- | --- | --- |
| [Office hours](https://github.com/garrytan/gstack/blob/main/office-hours/SKILL.md) | `/office-hours` | `$office-hours` | Evidence, assumptions, alternatives |
| [Product scope](https://github.com/garrytan/gstack/blob/main/plan-ceo-review/SKILL.md) | `/plan-ceo-review` | `$plan-ceo-review` | First release and explicit cuts |
| [Engineering review](https://github.com/garrytan/gstack/blob/main/plan-eng-review/SKILL.md) | `/plan-eng-review` | `$plan-eng-review` | Feasibility, risks and tests |

**Office hours.** For a mature draft focus on unanswered questions.

> Interview me one question at a time. Who last had the problem, what did they do instead and
> what did it cost them? Walk through an input and the expected result. Challenge the riskiest
> assumption. Compare a small solution, a different approach and keeping the current process.
> Separate evidence from guesses. Give me a decision memo without writing code.

**Product review.** Give the reviewer the memo and the draft release scope.

> Check each promise against the stated need. What could we cut and still solve it? What useful
> outcome is missing? Show disputed requirements with source, impact, options and a recommended
> decision. Propose a success threshold and a result that would make us stop. Wait for my choice.

**Technical director review.** Give the reviewer the selected approach. Repeat on the generated
plan before approving it.

> Trace one success and one failure through the entry point, data contracts, state changes and
> output. Identify ownership, reuse, migration and recovery, permissions, cost and performance
> limits. Find ambiguous behavior, untestable promises and simpler designs. For each blocker
> give the affected requirement, a counterexample and the evidence needed to clear it.

Review skill outputs before transferring decisions. Keep private transcripts and local tool state
out of Git. Permission to review does not authorize sending data elsewhere, spending or publishing.

### Write and challenge the specification

Replace generic purpose and scope with the user, problem, present workaround, intended improvement,
first release and non-goals. Describe the smallest architecture that can support it. For each
candidate capability, write a section using this worksheet.

| Question | Required answer |
| --- | --- |
| Who needs it and why? | Stable lowercase ID, actor, trigger, evidence and visible outcome |
| What crosses the boundary? | Inputs, outputs, owner, validation rules, versions, effects and exclusions |
| What can go wrong? | Invalid input, interruption, retry behavior and any data that must survive |
| How will we judge it? | Safe fixture, procedure, expected output or metric, threshold, failure signal and reviewer |
| What limits the design? | Relevant volume, latency, cost, privacy, environment and compatibility constraints |
| What remains uncertain? | Assumption, test, decision owner and what happens if it fails |

For example, replace "validate inventory reliably" with "Given a row for item A with zero units,
accept it. Given minus one, identify that row and exit unsuccessfully without writing stock."
Ask a reviewer to predict both outcomes from the spec alone. Change the examples and ask again.
Two plausible answers expose a missing rule.

Resolve release blockers with the owner. Record accepted choices and exclusions, including which
data or callers already need protection. A research question can remain if its test and stopping
condition are clear. Ask the owner to approve the specific revision and examples. If they decline,
revise and repeat. Keep the task open while a decision is missing.

Keep proposed IDs in the design sections until the second task. A `planned` registry row requires
open work in the same change. Preserve existing rows and their working links. After acceptance
remove only the first task and its `Requires` reference. Check that `make ci` passes and
`make plan-status` offers `personalize-template-project` next.

## Customize the project

Start the second task by showing the owner a short table of proposed changes, the spec requirement
behind each, and what will stay unchanged. Resolve conflicting product and workflow preferences
before moving files.

1. **Identify the project.** Prefer owner choices and approved spec over repository defaults.
   Check the `origin` remote and, if available, GitHub metadata with
   `gh repo view OWNER/REPO --json name,description,url`. Ask about missing or ambiguous values.
   Confirm display name, description, repository URL, distribution name, valid non-keyword import
   name and both CLI names. The slug may differ from the display name.
2. **Choose boundaries.** Map each workflow to an entry point, domain module, data owner and
   mirrored tests. A small CLI can use a parser and a focused domain module. A service might add
   a transport adapter and a storage boundary. Add directories only for actual responsibilities.
   Decide where schemas, migrations and fixtures live. Defer feature modules to their tasks.
3. **Steer every agent.** Update [AGENTS.md](../../AGENTS.md) with real paths, allowed dependency
   directions, commands, contract ownership, human-only actions, review roles and release policy.
   Ask which runs need approval and which evidence is sufficient. Put repeatable checks in Make
   and CI. Keep [CLAUDE.md](../../CLAUDE.md), [GEMINI.md](../../GEMINI.md) and any other adapter
   thin. In a fresh session ask each supported CLI to identify its policy, first eligible task,
   forbidden actions and verification command. Supply the root file explicitly if needed.
4. **Apply the rename.** Move the starter package and fix imports, metadata, entry points, test
   expectations, typing and coverage settings, Make targets, scripts, CI, URLs and examples.
   Replace the template README setup with actual usage. Update the spec and plan titles and
   architecture. Retire bootstrap-only directions and repair links. Preserve reusable guides,
   original task records and all quality gates.
5. **Exercise the result.** Run `make lock`, `make bootstrap`, `make doctor`, `make run`, the renamed
   installed plan command and `make build`. Check source and wheel names, import and CLI identity,
   README and metadata agreement. Search tracked files for old names and placeholder URLs.
   Describe the verified interface in `docs/impl/current/product-core.md`, index it under
   [Areas](../impl/current.md#areas) and point the identity row and development guide there.

## Generate the plan

> Read the approved spec and planning workflow. For each release promise show its capability,
> acceptance example, task IDs, prerequisite graph, human decisions and closing audits. Generate
> the registry and forward plan together. Report gaps and the first eligible work. Stop before
> implementation.

1. Put upstream contracts and evaluation inputs first. Add one `planned` row per new capability
   under `## Capability Registry` in spec.md with a concrete evaluation and `-` for implementation.
   Keep shipped rows accurate. Replace temporary candidate lists with the registry.
2. Keep both lane headings. Follow the [task format](planning-workflow.md#task-shape) and
   [worked group](plan-example.md). Split by independently verifiable outcomes, and
   [split wide tasks](planning-workflow.md#split-wide-tasks). Plan contracts and
   migration before consumers. Include failures, end-to-end verification and release cleanup. Order
   the tasks by the [rules for sequence and test cost](planning-workflow.md#sequence-and-test-cost).
   Use explicit cross-lane dependencies for decisions and handoffs. Make each initially ready
   product task require `personalize-template-project` while setup is open.
3. Finish every group with [independent audits](delivery.md#independent-group-audits). Make
   dependent groups wait on the upstream audit when they need its accepted result. Check both
   directions by hand. Every promise needs a task and a test. Every task needs a promise.
4. Run `make lint-spec-plan`, `make lint-doc-links` and `make plan-status`. Inspect blocked work
   and simulate removing the first prerequisite. Check the expected next tasks in both lanes.
   Have the independent reviewer inspect the setup diff, steering and complete plan against
   the spec. Resolve findings and get the owner's approval of the resulting revision.
5. Follow the [completion transition](planning-workflow.md#completion-transition). Remove
   remaining starter-only text and setup dependencies. Check the final counts, ready tasks,
   `make ci` and `make quality`. Hand the owner the first task and its acceptance example.
