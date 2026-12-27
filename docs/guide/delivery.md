# A maintainer's guide to delivery

Work through one [planned task](planning-workflow.md) at a time. The owner decides what counts
as success. The implementer shows it running. The independent reviewer tries to disprove it.
A green check covers only the cases someone wrote down.

## One task on GitHub

Use [GitHub flow](https://docs.github.com/en/get-started/using-github/github-flow), including for
the two setup tasks. The human publishes and merges changes unless they explicitly delegate
that work. Follow the [Git rules](../../AGENTS.md#development-guardrails) for commits, pushes
and history changes.

1. **Select.** Start from the updated default branch. Inspect `git status --short` and
   `make plan-status`. Read the task, owning spec and dependencies with
   `make plan-task TASK=<id>`, then the current behavior and tests.
   Verify any manual input. Pick a small descriptive branch such as `validate-stock-counts`.
   Open the numbered task record with the original contract and counts.
2. **Predict.** Write down what you expect before seeing the implementation. Pick a normal case,
   an edge case and an error. For the [inventory example](plan-example.md), predict what zero
   and minus one will do. Ask which state must stay unchanged on failure. Resolve differences
   in the spec and plan before coding. A changed promise needs renewed owner agreement.
   List these cases as the [failure cases](planning-workflow.md#failure-cases) in the task record.
3. **Implement.** Give the agent just this task. Ask for a failing test that exposes the gap,
   the smallest coherent change and a rerun. Check the real entry point and the failure path
   yourself. Inspect `git diff`, staged changes and new files. Look for hidden defaults,
   duplicate rules, new dependencies, unrelated cleanup and gaps in test assertions.
4. **Prove.** Gather the declared evidence. An ordinary task gets no review agent. Then follow the
   [completion transition](planning-workflow.md#completion-transition) on the branch. Run
   `make ci-task` and `git diff --check` on the final task tree. Report failures and skips. Require
   `make ci` before merge. Keep an unmet task open. An open draft PR can collect feedback while it
   waits.
5. **Review.** Make focused commits, push the branch and open a pull request (PR). Include task
   ID, spec link, examples and actual results, record link, migration impact, recovery steps and
   any human decisions. Ask for review. Reproduce findings, add regression tests, push fixes
   and rerun affected checks. Revisit sign-off when the reviewed behavior changes.
6. **Merge.** Check the PR diff, required approvals and GitHub Actions for the latest revision.
   Merge only when they agree with the evidence. Delete the merged branch, update your local
   default branch and run `make plan-status` again. Start dependent work from that merged state.

A reusable request for the implementer follows.

> Read AGENTS.md and work on TASK-ID only. Tell me the contract, prerequisites and evidence
> first. Follow the record workflow, test success and failure, and show the diff and check
> results. Pause on a missing decision or change of scope. Leave Git publication to me.

For uninterrupted work, `make plan-status` prints a shorter request for the next ready task in each
lane, and `make agent` starts an agent session on it that stays open for follow-up. It sends the
agent to `make plan-task` and requires a verified fix or a linked plan task for each [finding](planning-workflow.md#discovered-work).

## Contracts before consumers

For shared data, define one declarative contract first. Pick an appropriate schema, typed model
or table definition. State field names, types, units, keys, nullability, defaults, constraints,
version and unknown-field policy. Identify readers, writers, durable state and error behavior.
Derive validation or check each representation against common fixtures. Keep business rules in
one domain owner. Avoid independent copies of validation in every interface.

For example, a row might require a nonempty string `sku` and an integer `units >= 0`. Establish
fixtures for zero, negative, missing and mistyped counts. If the count is renamed, decide how
old data will be handled before changing the importer. Sequence the plan accordingly.

1. Define the contract and tests for valid, invalid and unsupported inputs.
2. Prepare the storage change and migration or an explicit rebuild decision. Verify on clean
   state and a safe copy of representative prior state.
3. Move producers and consumers to the canonical representation. Exercise the actual workflow,
   including retry and failure without partial writes.
4. Remove obsolete paths when their exit conditions hold. Run the same fixtures again.

### Choose a compatibility policy

| Situation | Owner decision and required evidence |
| --- | --- |
| Unreleased, disposable data, no promised consumers | Confirm that all affected state is reproducible. Change schema, callers, docs and fixtures together. Rebuild only authorized disposable state. Remove superseded paths and test a clean install. |
| Valuable pre-release data or an existing integration | Identify protected versions and consumers. Plan and rehearse migration even before version 1. Keep a recovery path for data that cannot be recreated. |
| Published contract or mixed versions in use | State the support window, deprecation notice, upgrade order, owner and measurable removal condition. Test supported combinations until retirement. |

When formats must coexist, use
[expand, migrate, contract](https://martinfowler.com/bliki/ParallelChange.html). Add compatible
structures first. Rehearse a versioned migration with backup and restore, interruption and rerun,
row counts and domain invariants. Switch readers and writers in a tested order. Verify rollback
or a rehearsed forward repair if writes are irreversible. Retire old structures in a separate
reviewed step after consumers move and the rollback window closes. Put any temporary translation
at the boundary and give its removal a task. Unknown data ownership blocks a destructive reset.

### First production release

Ask a fresh contributor to install from the lockfile, use the documented entry point and reproduce
the release examples. Confirm that required audits passed, the public surface is intentional and
the current docs match it. Review remaining flags, duplicate abstractions, temporary adapters,
debug paths and obsolete configuration. Remove unused ones. For each retained compatibility path
verify the consumer, tests and retirement plan. Rehearse upgrades and recovery where relevant,
run `make quality` and review CI. Record the owner's release decision separately from PR approval.

## Independent group audits

Plan two final reviews per capability across both lanes. Use a specification audit task followed
by a code quality audit task. Give only the last task the
[Group audit field](planning-workflow.md#group-audits). For a small group both reviews can share
one closing task with two explicit verdicts. The second starter task uses this form. Its reviewer
checks the spec against the owner's inputs and plan, then checks the customization diff and
tooling. Future product behavior still needs its own audits.

Use a fresh session with a different model or a different reasoning effort from the implementer. The
owner can give the prompts below to another CLI. Supply the approved spec, original contracts, group
PRs or full diff range, fixtures, current docs and verification commands. Include earlier merged
changes in the group. Withhold the author's conclusions until the reviewer has formed an independent
view. If no suitable review is available, leave the audit open and arrange a human handoff. Never
claim a model switch or a run that did not happen. When the session that owns the audit also wrote
the code, a fresh subagent gives the independent view: follow the [group review](task-review.md).

### Specification audit

> Review only. For every promise, boundary and failure case, trace the requirement to a test,
> implementation path and observed output. Try an untested counterexample. Identify behavior
> outside scope and missing or weakened requirements. Mark each item pass, fail or unverified
> with evidence and a reproduction. Report any decision the owner needs to make.

### Code quality audit

> Review only. Inspect the full group diff and call paths for correctness, module boundaries,
> duplicate rules, unnecessary complexity, typing, data loss, compatibility, recovery and tests
> that could pass with broken behavior. Reproduce failures. Verify the spec audit findings were
> resolved. Give location, impact, failing example and a verification step for each finding.

Run `make ci-release` before the verdicts and before a release. It reuses a recorded group pass that
covers the current content. Record the revision, reviewer model and effort when known, commands,
outcomes, skipped checks and both verdicts in the relevant task records. The owner checks
independence and reproduces material claims. For each blocker, keep the audit open, add a
prerequisite fix task or fix it within scope, then rerun the affected tests and independent review.
A changed requirement goes back to the spec. Fix and verify nonblocking findings or link each to a
plan task with an owner and acceptance check under
[discovered work](planning-workflow.md#discovered-work). Only close with evidence for both verdicts
and any requested human authorization.

## Learning path for maintainers

Practice on a throwaway copy or discuss the [worked group](plan-example.md) without editing
the live plan. Each exercise has an observable result.

| Practice | You are ready when you can |
| --- | --- |
| [Interview and specify](project-start.md#approve-the-spec) | Turn "reliable" into a passing example and a counterexample another person predicts correctly. |
| [Plan the work](planning-workflow.md#prerequisites-and-scheduling) | Trace the next ready task by hand. Remove an audit dependency in a practice plan and explain the lint failure. |
| [Review a change](#one-task-on-github) | Show a failing test, a passing run, the actual command output and what CI cannot establish. |
| [Change a contract](#choose-a-compatibility-policy) | Explain which data survives, demonstrate recovery and name when old code can be removed. |
| [Audit a group](#independent-group-audits) | Find a missing edge case, require evidence for its fix and explain the release decision. |

### Improvements to try when needed

- When requirements keep changing, use
  [example mapping](https://cucumber.io/blog/bdd/example-mapping-introduction/) with the owner,
  developer and tester. Sort rules, examples and unanswered questions before sizing tasks.
- When a design choice keeps resurfacing, capture its context, decision and consequences using
  [architecture decision records](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions)
  or the existing decision section of the task record. Link it from the owning design.
- When feasibility is unknown, bound a research task by a measurement and stopping rule.
  Follow [closed research](planning-workflow.md#closed-research) if the result is negative.
- When reviews become too large, deliver one thin end-to-end example first. Expand by behavior.
  Turn recurring review findings into a fixture or a narrowly targeted CI check.
