# Planning Workflow Guide

The documentation lifecycle keeps product intent, future work, and available behavior separate.
For a new repository start with [the owner interviews and first plan](project-start.md).
Use the [worked group](plan-example.md) for a complete spec and plan example.

## Choose the work contract

- For a named plan task, run `make plan-task TASK=<id>`, which prints the task and its owning
  specification section. Read the current-state page, verify the prerequisites, and open a
  [task record](../impl/records/README.md) before implementation.
- For an ordinary fix or maintenance request, use the request and the existing specification as
  the contract. Create a record when the work needs a durable handoff.
- Before opening a research task, check the
  [closed-research register](../impl/future-research.md). A closed question reopens only when its
  reopening condition holds. See [Closed research](#closed-research).
- For a new capability, define the operator problem, boundary, evaluation, and valid negative
  result in the [specification](../design/spec.md#extending-this-specification). Register the
  capability and plan its work before editing production code. Amend the owning section when
  changing an existing product promise.

Review findings against the work contract. Fix in-scope findings, attach concrete follow-up to
the owning open task or create one, and route new capabilities through the specification. Include
observed behavior, impact, and an acceptance check when scheduling an unfixed bug.

## Task lanes

Use **Agent Implementation Tasks** when an agent can reach acceptance using repository fixtures,
deterministic tools, or an authorized non-interactive run:

- `CLEAR`: code, tests, and docs can finish locally.
- `RUN NEEDED`: implementation is deterministic, but acceptance includes a declared heavier run.

Use **Human-Assisted Tasks** when acceptance itself needs a person or authority unavailable to an
agent:

- `BLOCKED BY HUMAN`: an agent can prepare support, but a human-provided artifact gates completion.
- `HUMAN-GATED`: the outcome is human judgment, authorization, private access, or spend approval.

### Hand work to a human

Use the same lane for tasks a human performs entirely. For an input use `BLOCKED BY HUMAN`.
For a decision or a privileged action use `HUMAN-GATED`. Make the handoff explicit.

1. In `Dependencies` name the responsible role, the exact input or authority and what the agent
   may prepare. Give work an agent can finish first its own task when useful.
2. In `Execution path` give the human concrete steps, a safe example, where to act and where
   to return the decision or sanitized result. For a fully manual task state that the agent
   only checks the handoff. Keep credentials and private data out of the repository.
3. In `Acceptance gates` state the pass and refusal conditions. Record who acted, what revision
   or scope they approved and how the result was verified. Silence, a proposal or a successful
   dry run cannot stand in for a decision. If the person refuses, resolve the issue with them
   or revise scope explicitly. Keep dependent tasks waiting until the gate is satisfied.

For instance, an agent can supply a migration rehearsal and recovery instructions. The operator
alone may run the live change in the authorized window, verify counts and report the result.
Make the live action its own human task and make rollout depend on it.

### Research

Add `Research: yes` when the path is uncertain and a well-supported negative result is acceptable.
Research tasks still need scope and acceptance criteria. A negative result, including "not at this
scale", leaves the plan as a section in the [closed-research register](../impl/future-research.md)
that states what would reopen the question.

## Prerequisites and scheduling

Use the optional `Requires` field for open tasks that must leave the plan before work can start.
List backticked task IDs separated by commas. IDs can refer to either lane. The integrity check
rejects missing IDs, cycles, and required tasks that depend on optional work.

```markdown
- Requires: `prepare-fixtures`, `approve-inputs`
```

Use the required `Dependencies` field for external inputs, manual prerequisites, or evidence
needed at acceptance. Use `none.` when there is no additional prerequisite. A human-lane task
should name the specific input, decision, or authorization required and what an agent can prepare.

`make plan-status` skips tasks with an open `Requires` entry, then lists priority in each lane.
Check the `Dependencies` field and the task's acceptance gates before starting.

Add `Host: STRONG` to a task whose declared run needs more memory or time than a weak computer has: one
with less than 24 GiB of memory in total. On a weak computer `make plan-status` and `make plan-prompt`
offer every other ready task first. On a strong one the field changes nothing.

## Task shape

Task ids are stable lowercase slugs. A task heading may end with `(optional)`. Use this structure:

```markdown
### Capability name -- `capability-id`

#### stable-task-id

Describe the unresolved operator problem in present or future tense.

- Serves: `capability-id` -- [Specification section](../design/spec.md#section)
- Agent status: CLEAR
- Dependencies: none.
- User-visible outcome: State what becomes possible or trustworthy.
- Scope boundary: State what is in scope and explicitly out of scope.
- Data and artifact paths: Name repository-relative or `$DATA_DIR` locations.
- Execution path: Name modules, fixtures, commands, and any declared run.
- Acceptance gates: State deterministic checks and the negative-result rule.
- Documentation target: [Current-state area](../impl/current.md#areas).
```

The plan integrity gate requires every field shown. Start values on the field line. Keep
`Requires` on one line and omit it when empty. Write optional headings like
`#### refine-output (optional)`. Human-lane tasks use a human-lane status. Optional work follows
required work within its capability. Add the closing audit below when creating a group.

### Split wide tasks

Before planning a task, list the contracts, producers and consumers that it changes. When it touches
all of them, a small mistake repeats everywhere, every check widens to the whole suite, and one
reviewer cannot see the whole change. Split it into parts that each leave the project working:

1. The shared mechanism with one contract that uses it, and the regressions for the hard cases.
2. The other contracts, by owner, in parts that one review can cover. Order them by dependency.
3. The removal of the old form, with the check that finds any use that is left.

Parts 2 and 3 name the earlier part in `Requires`. When a mixed state cannot work, for example because
one key joins two contracts, move those contracts together and keep the others apart. If no part can
stand alone, say why in `Dependencies`. A checkpoint that only verifies every contract is not a wide
change, but its missing fixtures and fixes are work of their own.

## Group audits

Group all tasks serving the same capability across both lanes. End required work with an
independent spec audit and a quality audit. The last task owns both verdicts. Include this
additional field on that task only, with instructions specific to the capability.

```markdown
- Requires: `audit-stock-spec`
- Group audit: Use a different model or reasoning effort to verify spec coverage and code quality.
```

List the final prerequisites from every parallel path. The closing task must depend directly or
transitively on all other required work for that capability, including human decisions. The
dependency graph sets the order across lanes. If optional work exists, give it a separate
optional closing audit that waits on that work and the required audit while open. Keep required
work independent of optional tasks. Repeat the rule when extending a shipped capability.

Use `CLEAR` for a review the assigned independent reviewer can perform locally. If the owner must
arrange access or supply a verdict, use the human lane. Follow the
[review prompts and evidence rules](delivery.md#independent-group-audits). For a failed audit,
add any prerequisite fixes before it and update `Requires`. Keep downstream work blocked.

The audit requires `make ci-release` on the audited inputs. It reuses a recorded group pass for
identical inputs. Task checks are focused, so a failure can
come from any change since the last group pass. `make plan-task` reports whether the recorded digest
covers the current inputs. Rerun after fixes that change those inputs and verify any additional
group-specific gates. Record each gate once when the same execution covers several tasks.

## Ordering

Capability groups follow the registry. Within a group:

1. hard prerequisites;
2. changes to inputs that later evaluation consumes;
3. required work before optional refinements;
4. cheap deterministic work before expensive runs.

The summary prefers required work across capabilities, then uses registry and document order.
If capability priorities change, edit the registry order and move the same groups in both lanes.

### Sequence and test cost

Group work by outcomes that can be checked together. A task count does not establish safety. At each
group audit require `make ci-release` on the audited content. It reuses the recorded pass of
`make ci-full` when the tested inputs match. Explicit acceptance gates still apply.

- Define the observable failure and the smallest check that can expose it. Include a real
  transaction when persistence, isolation or permissions are at risk. Record any additional checks
  the selector misses.
- Leave the group gate to the audit. `make ci-task` runs every unit test and every named transaction
  case for shared storage, migrations, journals, privilege changes or unclear impact. A defect that only
  another service test shows is found at the audit; before a release that is acceptable.
- Keep separate checks for independent sessions, grants, constraints, upgrades and failed recovery.
  At acceptance also exercise one connected history through normal entry points, verify independent
  expected results and check durable inputs after replay.
- Before merge run `make ci`. Only group audits and releases name `make ci-release` as a gate. A task
  that needs evidence from one heavy test or adapter names that check.
- [Split a task](#split-wide-tasks) that changes every contract, producer or consumer.
- List in `Requires` only tasks whose result is used. The written order already gives the sequence, and
  a needless entry makes one missing approval, curator or account hold up unrelated work.
- Place work that waits for a person after work of the group that does not.
- Keep a `Host: STRONG` task out of the path of earlier groups. Give it to the group that uses its
  result.

## Record file naming

Name each task record `NNNN-<group>-<task-id>.md`. Use the next unused four-digit sequence
from the [records index](../impl/records/README.md), starting at `0001`. For planned work, use
the capability ID as `<group>` and the plan task ID as `<task-id>`. For ad hoc work, use
`adhoc` as `<group>` and a descriptive lowercase slug as `<task-id>`.

Copy the [record template](../impl/records/template.md), add the new file to the index in
sequence order, and advance the next unused sequence in the same change. Keep each assigned
number for the life of its record. The index (`README.md`) and `template.md` are unnumbered.

## Failure cases

A planned task that changes code under `src/` or `scripts/` lists its failure cases in the task
record before coding. Read the task, its specification section and the code it touches first. Give
each area at least one concrete case with the promised result and the test that shows it, or one
line on why it does not apply:

- **Order and time.** Input arrives reordered, late, twice or at the same time.
- **Recovery.** The work is interrupted, retried, rerun or rebuilt.
- **Bad input.** Data is empty, partial, malformed or oversized.
- **Scale.** The history or the batch grows, and work repeats over all of it.

Take the promised result from the task or the specification. If neither gives one, settle it before
coding, and ask the owner when it changes a product promise. Write these tests first and check that
each one fails for the expected reason. A case that the current code already handles keeps its test.
Add cases found during implementation to the list.

No reviewer repeats this work for a single task. The [group review](task-review.md) checks the same areas
for the whole group.

## Discovered work

Work on a task can turn up defects, ideas and questions beyond its scope boundary. Fix defects inside
the boundary as part of the task. Note everything else under **Discovered work** in the task record
when it is found, with its evidence and the capability it affects, and continue the task. Do not
search for more outside the boundary. Before the task closes, give each note one outcome:

- a new acceptance check on the open task that already owns it, or a forward task with its operator
  problem and an acceptance check when the note meets the [task threshold](#task-threshold);
- a task with `Research: yes`, unless the
  [closed-research register](../impl/future-research.md) already answers the question and its
  reopening condition does not hold;
- a specification change through [Choose the work contract](#choose-the-work-contract) when it
  adds or changes a product promise;
- dropped, with one line on why and, for a real but unreached defect, what would reopen it. This is the
  normal outcome of a note below the threshold. When a reader of the current-state page needs to know
  the limit, list it there as a known limitation.

Link each new task ID from its note. In the final report, list each new task with the threshold
condition that it meets, so the owner can reorder or remove it. Change code for a note only in its own
task.

### Task threshold

A note becomes a forward task only when its evidence shows one of these:

- a promise of the specification or an accepted gate is broken for input that a current source,
  command or consumer produces;
- data is lost, wrong or disclosed on such a path;
- a required check fails, or passes and fails without a change.

An extreme value that no source sends, a cost at a size that no declared budget or fixture reaches, an
unused mechanism, and a gap in a check that hides no current defect are below the threshold. The owner
can keep a task below it; record the reason in the task.

A task that itself came from discovered work names the note in its `Dependencies`. When such a task is
about documentation checks, test tooling or other project tooling, its own notes become tasks only
after the owner approves them. List them in the final report as proposals.

### Place a new task

The [closing audit](#group-audits) of a capability waits for all its required work, and other tasks can
wait for that audit. Therefore:

- Put the task in the group of the capability whose promise the defect breaks, not in the group of the
  task that found it. A shipped capability needs a new closing audit with it.
- Place it after the planned work of that group and before its closing audit, unless a planned task
  depends on the fix.
- Place it before planned work only for such a dependency, or when the defect makes a required check
  unreliable or damages data on a path in use.

The plan should shrink as work is accepted. When several tasks in a row close without lowering the
count, report it to the owner with the cause before adding more.

## Completion transition

Before reporting completion:

1. Capture the initial counts with `make plan-status` before editing the plan.
2. Run the declared acceptance checks. Record exact commands, results, and any outstanding gate.
   A declared research negative can satisfy acceptance when the evidence supports it.
3. For a group audit, run the [group review](task-review.md) in a fresh subagent and resolve its findings
   while the audit is still in the plan. An ordinary task needs no review agent.
4. Update current-state docs for available behavior with interfaces, locations, verification
   methods and durable findings. For design-only work update the design and record. Give each
   [discovered work](#discovered-work) note its outcome.
5. For a research task that closes negative, add its section to the
   [closed-research register](../impl/future-research.md) in the same change that removes the task
   from the plan, and link the section from the record. A task that reopened a closed question
   rewrites or removes that section as described in [Closed research](#closed-research).
6. Remove the accepted task and its ID from downstream `Requires` fields. Drop empty fields and
   empty group headings. Keep both lanes. Link current facts in `Dependencies` where useful.
   Keep a new capability `planned` until its required audit passes and the promised behavior
   exists. Then mark it `shipped` and link its current documentation in the same change. If
   research rules out the capability, agree on a spec revision and remove any abandoned row
   with the last task. Never mark an unavailable capability shipped.
7. Run `make ci-task` on the resulting tree, including Markdown lint and spec-plan integrity.
   Capture the final counts and close the record when all gates pass.
8. Review the diff and report verification, count changes, affected capabilities, and open gates.

Keep routine run evidence in the record and durable implementation facts in current state.

## Closed research

The [closed-research register](../impl/future-research.md) keeps questions that stopped with a
decision. Its header defines the section shape. A section links the evidence in its record and
current-state pages rather than restating it, and its reopening condition is something a
measurement or an outside change can satisfy.

To reopen a closed question once its condition holds, open a task with a new id; the closed id stays
on the register heading. Link the register section from its `Dependencies` and keep the listed dead
directions out of its scope. When that
task is accepted, update the register in the same change so it never contradicts current state:

- if the task ships the behavior, remove the section and point links to it at the new record;
  `make lint-doc-links` lists any that remain;
- if the task closes negative again, rewrite the section under its original heading so existing
  links resolve, link the new record from the answer, and add the newly closed directions.

A `- Reopening task:` line names the open plan task that owns a reopening path, usually a
human-lane task waiting for an authorization or input. When that task leaves the plan,
`make lint-spec-plan` fails until the section names the follow-up research task or is rewritten.
