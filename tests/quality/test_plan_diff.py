import os
import subprocess
from pathlib import Path

import pytest

from agent_py.quality.plan_diff import PlanRevisionError, compare_plans, plan_diff_lines
from agent_py.quality.plan_summary import main
from tests.quality._plan_fixture import plan_with, task_block, write_project

GIT_IDENTITY = {
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
    "GIT_CONFIG_NOSYSTEM": "1",
}


def _git(root: Path, *args: str) -> None:
    env = {**os.environ, **GIT_IDENTITY, "GIT_CONFIG_GLOBAL": os.devnull}
    subprocess.run(["git", *args], cwd=root, env=env, check=True, capture_output=True)


def _committed_project(tmp_path: Path, plan: str) -> Path:
    root = write_project(tmp_path, plan=plan)
    _git(root, "init", "--quiet", "-b", "main")
    _git(root, "add", ".")
    _git(root, "commit", "--quiet", "-m", "plan")
    return root


def _plan(*identifiers: str) -> str:
    audit = task_block("feature-audit", audit=True, requires=identifiers)
    return plan_with(*(task_block(identifier) for identifier in identifiers), audit)


def test_compare_plans_reports_removed_added_and_changed_tasks() -> None:
    before = _plan("keep-task", "leave-task")
    after = _plan("keep-task", "new-task").replace(
        "#### keep-task\n\nDescribe future product behavior.\n\n- Serves: `feature` -- [Feature]"
        "(../design/spec.md#feature)\n- Agent status: CLEAR",
        "#### keep-task\n\nDescribe future product behavior.\n\n- Serves: `feature` -- [Feature]"
        "(../design/spec.md#feature)\n- Agent status: RUN NEEDED",
    )

    change = compare_plans(before, after)

    assert (change.before, change.after) == (3, 3)
    assert [task.identifier for task in change.removed] == ["leave-task"]
    assert [task.identifier for task in change.added] == ["new-task"]
    assert [(task.identifier, fields) for task, fields in change.changed] == [
        ("keep-task", ["agent status"]),
        ("feature-audit", ["requires"]),
    ]


def test_unchanged_plan_reports_no_tasks() -> None:
    plan = _plan("build-feature")

    change = compare_plans(plan, plan)

    assert (change.removed, change.added, change.changed) == ([], [], [])


def test_diff_against_branch_start_names_the_record_of_a_removed_task(tmp_path: Path) -> None:
    root = _committed_project(tmp_path, _plan("done-task", "open-task"))
    _git(root, "checkout", "--quiet", "-b", "ap-1-work")
    (root / "docs/impl/plan.md").write_text(_plan("open-task"), encoding="utf-8")
    records = root / "docs/impl/records"
    records.mkdir()
    (records / "0001-feature-done-task.md").write_text("# Record\n", encoding="utf-8")

    lines = plan_diff_lines(root)

    assert lines[0].endswith("tasks 3 -> 2")
    assert "  - done-task [feature]: docs/impl/records/0001-feature-done-task.md" in lines
    assert "added (0):" in lines


def test_unknown_revision_is_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = _committed_project(tmp_path, _plan("build-feature"))

    with pytest.raises(PlanRevisionError):
        plan_diff_lines(root, "missing-revision")
    assert main(["--root", str(root), "diff", "missing-revision"]) == 1
    assert capsys.readouterr().out == ""
