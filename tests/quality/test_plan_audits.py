from pathlib import Path

import pytest

from agent_py.quality.plan_integrity import integrity_findings
from agent_py.quality.plan_summary import INVALID_PLAN_MESSAGE, summary_lines
from tests.quality._plan_fixture import plan_with, task_block, write_project


@pytest.mark.parametrize(
    "blocks",
    [
        [task_block()],
        [task_block(audit=True).replace("Independently check spec and code quality.", "")],
        [task_block(audit=True), task_block("second-audit", audit=True)],
        [task_block(audit=True), task_block("extension", optional=True)],
    ],
)
def test_each_set_needs_one_named_group_audit(tmp_path: Path, blocks: list[str]) -> None:
    root = write_project(tmp_path, plan=plan_with(*blocks))

    assert any(
        "Group audit" in finding and "feature" in finding for finding in integrity_findings(root)
    )
    assert summary_lines(root) == [INVALID_PLAN_MESSAGE]


def test_audit_must_wait_for_each_branch_across_lanes(tmp_path: Path) -> None:
    audit = task_block("audit", audit=True, requires=("build-feature",))
    approval = task_block("approve", status="HUMAN-GATED")
    root = write_project(tmp_path, plan=plan_with(task_block(), audit, human_blocks=(approval,)))

    assert integrity_findings(root) == [
        "docs/impl/plan.md: `audit`: must wait for `approve` via Requires"
    ]


def test_optional_audit_waits_for_required_audit(tmp_path: Path) -> None:
    required = task_block("audit-core", audit=True)
    optional = task_block("audit-extra", optional=True, audit=True)
    root = write_project(tmp_path, plan=plan_with(required, optional))

    assert integrity_findings(root) == [
        "docs/impl/plan.md: `audit-extra`: must wait for `audit-core` via Requires"
    ]


def test_transitive_audit_dependencies_can_cross_lanes(tmp_path: Path) -> None:
    approval = task_block("approve", status="BLOCKED BY HUMAN", requires=("build-feature",))
    review = task_block("review", requires=("build-feature",))
    audit = task_block("audit", audit=True, requires=("approve", "review"))
    extra = task_block("audit-extra", optional=True, audit=True, requires=("audit",))
    plan = plan_with(task_block(), review, audit, extra, human_blocks=(approval,))

    assert integrity_findings(write_project(tmp_path, plan=plan)) == []
