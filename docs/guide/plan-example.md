# Worked example of a task group

This fictional example belongs in the guide. The two blocks show the relevant parts of
`docs/design/spec.md` and `docs/impl/plan.md` after setup. Links inside the blocks are relative
to those destinations. The plan tests exercise these blocks as a pair.

## Capability and evaluation

```markdown
## Stock preview

A warehouse clerk checks a JSON array of stock rows before import. Each object must contain
exactly a nonempty string sku and a nonnegative integer units. Report the first invalid row
using one-based numbering and exit 1. Otherwise report the row count and exit 0. Never write
stock. Import and duplicate detection are excluded.

Accept [{"sku":"A","units":0}] with count 1. Append {"sku":"B","units":-1} and require an
error on row 2. The clerk must be able to identify the row from the message alone.

## Capability Registry

| # | Capability | Status | How it is evaluated | Implementation |
| --- | --- | --- | --- | --- |
| 1 | `stock-preview` | planned | Zero passes, a negative count identifies its row, no writes | - |
```

## Work across both lanes

```markdown
## Agent Implementation Tasks

### Stock preview -- `stock-preview`

#### define-stock-contract

- Serves: `stock-preview` -- [Stock preview](../design/spec.md#stock-preview)
- Agent status: CLEAR
- Requires: `obtain-stock-sample`
- Dependencies: none.
- User-visible outcome: A clerk can tell which rows are valid before import.
- Scope boundary: Row validation only. Exclude storage and CLI formatting.
- Data and artifact paths: `src/stock/schema.py`, `tests/test_schema.py`, `tests/fixtures/`.
- Execution path: Declare one row schema. Exercise valid, missing, extra and mistyped fields.
- Acceptance gates: Zero passes. Negative, fractional and boolean counts fail. Run `make test`.
- Documentation target: Row format in `docs/impl/current/stock.md`.

#### preview-stock

- Serves: `stock-preview` -- [Stock preview](../design/spec.md#stock-preview)
- Agent status: CLEAR
- Requires: `define-stock-contract`
- Dependencies: none.
- User-visible outcome: The clerk sees a valid count or the first bad row.
- Scope boundary: Preview only. No writes or duplicate checks.
- Data and artifact paths: `src/stock/cli.py`, `tests/test_cli.py`, `tests/fixtures/`.
- Execution path: Feed each row to the schema. Exercise the installed stock preview command.
- Acceptance gates: Check exit 0 and count 1, then exit 1 and row 2. Assert no stock changes.
- Documentation target: Command and errors in `docs/impl/current/stock.md`.

#### audit-stock-spec

- Serves: `stock-preview` -- [Stock preview](../design/spec.md#stock-preview)
- Agent status: CLEAR
- Requires: `accept-stock-message`
- Dependencies: A fresh session with a different model or reasoning effort.
- User-visible outcome: The clerk can verify the advertised behavior against real output.
- Scope boundary: Check the whole preview contract. Exclude import.
- Data and artifact paths: `tests/fixtures/`, stock task records and the group diff.
- Execution path: Independently replay both examples and try two invalid rows.
- Acceptance gates: Trace every rule to evidence. First error wins. Block on any mismatch.
- Documentation target: Verification in `docs/impl/current/stock.md` and verdict in the record.

#### audit-stock-quality

- Serves: `stock-preview` -- [Stock preview](../design/spec.md#stock-preview)
- Agent status: CLEAR
- Requires: `audit-stock-spec`
- Group audit: Use a fresh model or effort to verify spec findings and inspect code quality.
- Dependencies: Independent reviewer with access to the whole group diff and spec verdict.
- User-visible outcome: The preview has one validation rule and repeatable failure behavior.
- Scope boundary: Review schema, CLI, tests and docs. No new features.
- Data and artifact paths: `src/stock/`, `tests/`, stock task records.
- Execution path: Trace failure paths, check for duplicate validation and run `make ci`.
- Acceptance gates: Both reviews pass. Keep open until blockers are fixed and rechecked.
- Documentation target: [Areas](current.md#areas), stock verification page and audit record.

## Human-Assisted Tasks

### Stock preview -- `stock-preview`

#### obtain-stock-sample

- Serves: `stock-preview` -- [Stock preview](../design/spec.md#stock-preview)
- Agent status: BLOCKED BY HUMAN
- Dependencies: Warehouse lead supplies a publishable synthetic row. Agent provides a blank form.
- User-visible outcome: Fixtures reflect the clerk's input format.
- Scope boundary: Synthetic data only. No warehouse access.
- Data and artifact paths: `tests/fixtures/stock.json`.
- Execution path: Lead fills in sku and units. Agent checks the shape and adds a bad row case.
- Acceptance gates: Lead confirms representative data. Reject private or ambiguous samples.
- Documentation target: Fixture provenance in the task record.

#### accept-stock-message

- Serves: `stock-preview` -- [Stock preview](../design/spec.md#stock-preview)
- Agent status: HUMAN-GATED
- Requires: `preview-stock`
- Dependencies: A clerk judges clarity. Agent prepares the command and two-row fixture.
- User-visible outcome: The clerk can locate a bad row without reading code.
- Scope boundary: Judge the message only. No deployment.
- Data and artifact paths: `tests/fixtures/stock.json` and the decision in the task record.
- Execution path: Clerk runs the preview and identifies the bad row from the message alone.
- Acceptance gates: Record explicit approval for row 2 or keep open with the confusing output.
- Documentation target: Troubleshooting in `docs/impl/current/stock.md`.
```

## Check your prediction

With this plan, `make plan-status` reports four agent tasks and two human tasks. The agent lane
waits. The warehouse lead unblocks `obtain-stock-sample`, then the contract and preview can run
in sequence. The clerk must accept the message before either audit. At each acceptance remove
the task and its incoming references, including any empty `Requires` line. The last audit changes
the row to `shipped` with its implementation link when both verdicts pass.

If you add a parallel test task, make the audit wait on it as well. Try removing
`accept-stock-message` from the spec audit's prerequisites while that decision is still open.
The closing audit loses its path to the human task and `make lint-spec-plan` must fail.
