import logging
import re
from pathlib import Path

import pytest

from agent_py.quality import plan_brief
from agent_py.quality.host import GIB
from agent_py.quality.plan_brief import SPEC_TEXT_LIMIT, UnknownTaskError, task_brief
from agent_py.quality.plan_model import read_tasks
from agent_py.quality.plan_summary import main
from tests.quality._plan_fixture import SPEC, plan_with, task_block, write_project

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FEATURE_SPEC = SPEC + "\n## Feature\n\nThe feature promise.\n\n## Other\n\nUnrelated promise.\n"


def _part(brief: str, heading: str) -> str:
    """Return one top-level part of a brief."""
    return brief.split(f"\n## {heading}", 1)[1].split("\n## ", 1)[0]


def test_every_repository_task_has_a_brief(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(plan_brief, "integrity_findings", lambda root: [])
    tasks = read_tasks(PROJECT_ROOT / "docs/impl/plan.md")

    for task in tasks:
        brief = task_brief(PROJECT_ROOT, task.identifier)
        assert f"\n#### {task.identifier}" in brief
        assert "\n## Specification (docs/design/" in brief


def test_brief_holds_the_rules_the_task_and_its_specification_only(tmp_path: Path) -> None:
    plan = plan_with(task_block("first"), task_block("second")).replace(
        "# Plan\n", "# Plan\n\nA rule for every task.\n"
    )
    root = write_project(tmp_path, spec=FEATURE_SPEC, plan=plan)

    brief = task_brief(root, "first")

    assert "A rule for every task." in _part(brief, "Rules for every task")
    assert _part(brief, "Task (docs/impl/plan.md:9-21)").strip() == task_block("first").strip()
    specification = (
        "## Specification (docs/design/spec.md:10-12)\n\n## Feature\n\nThe feature promise."
    )
    assert specification in brief
    assert "Unrelated promise." not in brief
    assert "#### second" not in brief
    assert "- docs/impl/current.md" in _part(brief, "Other project links")


def test_brief_of_a_plan_without_lanes_keeps_the_rules_and_warns(tmp_path: Path) -> None:
    plan = plan_with(task_block()).replace("# Plan\n", "# Plan\n\nA rule for every task.\n", 1)
    plan = plan.replace("## Agent Implementation Tasks", "## Later")
    plan = plan.replace("## Human-Assisted Tasks", "## Much later")

    brief = task_brief(write_project(tmp_path, spec=FEATURE_SPEC, plan=plan), "build-feature")

    assert "WARNING: the plan has" in brief
    assert _part(brief, "Rules for every task").endswith("\n\nA rule for every task.\n")
    assert brief.count("\n#### build-feature\n") == 1


def test_brief_lists_group_and_both_dependency_directions(tmp_path: Path) -> None:
    review = task_block("review", status="HUMAN-GATED")
    middle = task_block("middle", requires=("review",))
    last = task_block("last", requires=("middle",), audit=True)
    plan = plan_with(middle, last, human_blocks=(review,)).replace(
        "### Feature -- `feature`\n", "### Feature -- `feature`\n\nA rule for the group.\n", 1
    )
    root = write_project(tmp_path, spec=FEATURE_SPEC, plan=plan)

    brief = task_brief(root, "middle")
    group = _part(brief, "Delivery group `feature`")
    required, dependents = _part(brief, "Dependencies").split("Tasks that require this one")

    assert "A rule for the group." in group
    assert all(f"- `{name}`" in group for name in ("review", "middle", "last"))
    assert "- `review`: HUMAN-GATED" in required
    assert re.search(
        r"- `last`: CLEAR, docs/impl/plan\.md:\d+-\d+; requires `middle`\n", dependents
    )
    assert "WARNING" not in brief


def test_brief_stays_inside_its_own_group(tmp_path: Path) -> None:
    outside = task_block("outside", optional=True).replace("` -- [Feature]", "` --\n  [Feature]")
    outside = outside.replace("fixtures/` only.", "fixtures/`, [state](current.md).")
    extension = f"\n### Extension -- `extension`\n\nAn extension rule.\n\n{outside}"
    plan = plan_with(task_block("inside")) + extension
    root = write_project(tmp_path, spec=FEATURE_SPEC, plan=plan)

    first = task_brief(root, "inside")
    second = task_brief(root, "outside")

    assert "`outside`" not in first
    assert "An extension rule." not in first
    assert "`inside`" not in second
    group = _part(second, "Delivery group `extension`")
    assert "An extension rule." in group
    assert "- `outside` (optional): CLEAR, docs/impl/plan.md:" in group
    assert "The feature promise." in second
    assert _part(second, "Other project links").count("- docs/impl/current.md") == 1


def test_rules_include_every_part_before_the_tasks(tmp_path: Path) -> None:
    plan = plan_with(task_block()).replace(
        "# Plan\n", "# Plan\n\nIntro.\n\n## Rules\n\nA rule.\n", 1
    )
    section = "Tasks\n\n### Feature"
    assert section in plan
    plan = plan.replace(section, "Tasks\n\nA lane rule.\n\n### Feature", 1)
    root = write_project(tmp_path, spec=FEATURE_SPEC, plan=plan)

    brief = task_brief(root, "build-feature")

    assert "Intro.\n\n## Rules\n\nA rule.\n\n## Task (" in brief
    assert "A lane rule." in brief


def test_malformed_headings_do_not_hide_a_task(tmp_path: Path) -> None:
    plan = plan_with(task_block()).replace("#### build", "####  \n\n#### build", 1)
    root = write_project(tmp_path, spec=FEATURE_SPEC, plan=plan)

    brief = task_brief(root, "build-feature")

    assert "WARNING: the plan has" in brief
    assert "#### build-feature" in brief


def test_missing_specification_link_is_reported(tmp_path: Path) -> None:
    plan = plan_with(task_block()).replace(" -- [Feature](../design/spec.md#feature)", "")
    root = write_project(tmp_path, spec=FEATURE_SPEC, plan=plan)

    assert "`Serves` links no section" in task_brief(root, "build-feature")


def test_group_audit_prints_its_open_members_in_full(tmp_path: Path) -> None:
    member = task_block("member")
    audit = task_block("closing-audit", requires=("member",), audit=True)
    root = write_project(tmp_path, spec=FEATURE_SPEC, plan=plan_with(member, audit))

    group = _part(task_brief(root, "closing-audit"), "Delivery group `feature`")

    assert member.strip() in group
    assert "#### closing-audit" not in group


def test_long_specification_section_is_outlined(tmp_path: Path) -> None:
    text = "x" * SPEC_TEXT_LIMIT
    spec = f"{SPEC}\n## Feature\n\nThe lead.\n\n### Rules\n\n{text}\n\n#### Detail\n\nMore.\n"
    root = write_project(tmp_path, spec=spec)

    brief = task_brief(root, "build-feature")

    assert "The lead." in brief
    assert text not in brief
    assert "- Rules (docs/design/spec.md:14-20)\n  - Detail (docs/design/spec.md:18-20)" in brief


def test_long_specification_section_without_subsections_is_complete(tmp_path: Path) -> None:
    text = "x" * SPEC_TEXT_LIMIT
    root = write_project(tmp_path, spec=f"{SPEC}\n## Feature\n\n{text}\n")

    brief = task_brief(root, "build-feature")

    assert text in brief
    assert "The section is long" not in brief


def test_broken_specification_link_is_reported(tmp_path: Path) -> None:
    root = write_project(tmp_path)

    assert "Not found: ../design/spec.md#feature" in task_brief(root, "build-feature")


def test_record_names_the_next_number_or_the_existing_record(tmp_path: Path) -> None:
    root = write_project(tmp_path, spec=FEATURE_SPEC)
    records = root / "docs/impl/records"

    assert "records/0001-feature-build-feature.md" in task_brief(root, "build-feature")

    records.mkdir()
    (records / "README.md").touch()
    (records / "0007-feature-rebuild-feature.md").touch()
    brief = task_brief(root, "build-feature")
    assert f"Next unused name: {Path('docs/impl/records/0008-feature-build-feature.md')}" in brief

    (records / "0008-feature-build-feature.md").touch()
    (records / "0009-adhoc-other.md").touch()
    assert (
        "Continue the existing record: docs/impl/records/0008-feature-build-feature.md"
        in task_brief(root, "build-feature")
    )


def test_invalid_plan_is_printed_with_a_warning(tmp_path: Path) -> None:
    plan = plan_with(task_block(requires=("missing-task",), audit=True))
    root = write_project(tmp_path, spec=FEATURE_SPEC, plan=plan)

    brief = task_brief(root, "build-feature")

    assert "WARNING: the plan has" in brief
    assert "#### build-feature" in brief


def test_unknown_task_names_close_matches(tmp_path: Path) -> None:
    root = write_project(tmp_path)

    with pytest.raises(UnknownTaskError, match="close matches: build-feature"):
        task_brief(root, "build-features")
    with pytest.raises(UnknownTaskError, match="missing required document"):
        task_brief(tmp_path / "empty", "build-feature")


def test_command_prints_the_brief_and_refuses_an_unknown_task(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    caplog.set_level(logging.INFO)
    root = write_project(tmp_path, spec=FEATURE_SPEC)

    assert main(["--root", str(root), "task", "build-feature"]) == 0
    assert capsys.readouterr().out.startswith("# Task brief: `build-feature`\n")
    assert main(["--root", str(root), "task", "zzz"]) == 1
    assert "ERROR: no open task `zzz` in docs/impl/plan.md" in caplog.text


def test_brief_names_the_test_runs_of_a_task_and_of_an_audit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    strong = task_block().replace("- Agent status:", "- Host: STRONG\n- Agent status:")
    audit_task = task_block(identifier="audit", requires=("build-feature",), audit=True)
    root = write_project(tmp_path, plan=plan_with(strong, audit_task))
    monkeypatch.setattr(plan_brief, "is_due", lambda root: True)
    monkeypatch.setattr(plan_brief, "total_memory", lambda: 15 * GIB)
    runs = _part(task_brief(root, "build-feature"), "Test runs")
    assert "The full suite is due. Run `make ci-full` before this task." in runs
    assert "needs a strong computer" in runs

    monkeypatch.setattr(plan_brief, "total_memory", lambda: 64 * GIB)
    monkeypatch.setattr(plan_brief, "is_due", lambda root: False)
    runs = _part(task_brief(root, "build-feature"), "Test runs")
    assert runs.strip().endswith("- `make ci-task` during and after the task.")
    audit = _part(task_brief(root, "audit"), "Test runs")
    assert "needs a pass of the full suite: `make ci-full`" in audit
    assert "The recorded pass covers" not in audit
    monkeypatch.setattr(plan_brief, "is_covered", lambda root: True)
    identifier = "audit"
    audit = _part(task_brief(root, identifier), "Test runs")
    assert "The recorded pass covers the current content." in audit
