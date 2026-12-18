# Agent Python Project Implementation Plan

This file holds only remaining work. Use the [specification](../design/spec.md) for promises,
[current state](current.md) for available behavior and the [research register](future-research.md)
for closed questions. Follow the [planning workflow](../guide/planning-workflow.md) for records,
task fields, group audits and acceptance. Run `make plan-status` and check manual dependencies.

## Agent Implementation Tasks

No independent implementation work yet. Both initial decisions need the project owner.

## Human-Assisted Tasks

### Project identity -- `project-identity`

#### create-or-audit-spec

Establish what the owner wants to ship and how to tell whether it works.

- Serves: `project-identity` -- [Project identity](../design/spec.md#project-identity)
- Agent status: HUMAN-GATED
- Dependencies: The owner supplies intent, any existing requirements and safe examples. The agent
  inventories inputs and brings gaps and conflicting choices to the owner.
- User-visible outcome: The owner can walk through a first release, identify what is excluded and
  decide acceptance from concrete examples.
- Scope boundary: Create a spec if only starter text exists. Audit and amend supplied material
  in place where possible. Preserve confirmed decisions. Defer renaming, product tasks and code.
- Data and artifact paths: `docs/design/spec.md`, supplied design sources and the
  [numbered task record](../guide/planning-workflow.md#record-file-naming).
- Execution path: Follow [spec discovery and audit](../guide/project-start.md#approve-the-spec).
  Trace requirements to evidence, challenge scope and review feasibility, contracts, failure modes,
  migration and evaluation. Keep candidate IDs in the design text until task generation. Preserve
  the working registry and the anchors used by open work.
- Acceptance gates: Show the owner the proposed diff, gap resolutions and passing and failing
  examples per capability. Record explicit approval of the spec revision and release boundary.
  Leave unresolved decisions open. On approval follow the
  [completion transition](../guide/planning-workflow.md#completion-transition), including
  removing the downstream prerequisite, then verify `make plan-status` selects the second task.
- Documentation target: The [product specification](../design/spec.md). No product area ships here.

#### personalize-template-project

Adapt this checkout to the approved product and generate a reviewable first implementation plan.

- Serves: `project-identity` -- [Project identity](../design/spec.md#project-identity)
- Agent status: HUMAN-GATED
- Requires: `create-or-audit-spec`
- Dependencies: Owner-approved spec, repository identity, workflow preferences and an independent
  reviewer. The agent proposes layout and steering changes and prepares the plan for sign-off.
- Group audit: Use a fresh reviewer with a different model or reasoning effort for the two
  [closing checks](../guide/delivery.md#independent-group-audits) on the whole setup.
- User-visible outcome: The installed package and commands use the project's identity. A fresh
  contributor can follow the approved plan from the first ready task through release audits.
- Scope boundary: Customize packaging, layout, rules and workflows. Generate product tasks only.
  Preserve the approved requirements and quality gates. Do not implement the product.
- Data and artifact paths: `src/`, `tests/`, `pyproject.toml`, `uv.lock`, `Makefile`, `make/`,
  `scripts/`, `.github/`, `README.md`, `AGENTS.md`, tool adapters and `docs/`.
- Execution path: Follow [customization](../guide/project-start.md#customize-the-project) and
  [plan generation](../guide/project-start.md#generate-the-plan). Verify names, move imports,
  align commands and tests, update guidance and add registry rows with their full task groups.
  Keep product work waiting on this task until acceptance.
- Acceptance gates: Check the installed import, both commands, build and active links. Independently
  trace spec to plan and inspect the actual customization diff and tests. Resolve findings and get
  owner approval of identity, steering, layout and task order. Follow the
  [completion transition](../guide/planning-workflow.md#completion-transition). Confirm the first
  ready product work with `make plan-status`, pass `make ci` and `make quality`. Keep this task
  open if a gate fails.
- Documentation target: Index `current/product-core.md` under [Areas](current.md#areas) and link it
  from the identity registry row. Update the [spec](../design/spec.md), this plan and contributor
  guidance to match the new project.
