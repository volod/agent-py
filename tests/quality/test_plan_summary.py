import re
from pathlib import Path

from agent_py.quality.host import GIB
from agent_py.quality.plan_model import HUMAN_SECTION
from agent_py.quality.plan_prompt import task_prompt
from agent_py.quality.plan_summary import main, summary_lines
from tests.quality._plan_fixture import SPEC, plan_with, task_block, write_project


def test_worked_plan_releases_one_task_at_a_time(tmp_path: Path) -> None:
    guide = Path(__file__).resolve().parents[2] / "docs/guide/plan-example.md"
    spec, plan = re.findall(r"```markdown\n(.*?)```", guide.read_text(encoding="utf-8"), re.DOTALL)
    root = write_project(tmp_path, spec=spec, plan=plan)
    steps = [
        ("human", "obtain-stock-sample"),
        ("agent", "define-stock-contract"),
        ("agent", "preview-stock"),
        ("human", "accept-stock-message"),
        ("agent", "audit-stock-spec"),
        ("agent", "audit-stock-quality"),
    ]
    assert summary_lines(root)[:3] == ["tasks: 6", "agent lane: 4", "human lane: 2"]
    for index, (lane, identifier) in enumerate(steps):
        lines = summary_lines(root)
        assert lines[0] == f"tasks: {len(steps) - index}"
        assert f"priority {lane} task: {identifier} [stock-preview]" in lines
        assert sum("[stock-preview]" in line for line in lines) == 1
        plan = re.sub(rf"^#### {identifier}\n.*?(?=^##|\Z)", "", plan, flags=re.M | re.S)
        plan = plan.replace(f"- Requires: `{identifier}`\n", "")
        (root / "docs/impl/plan.md").write_text(plan, encoding="utf-8")
    shipped = spec.replace("| planned |", "| shipped |").replace(
        "| - |", "| [Stock](../impl/current.md) |"
    )
    (root / "docs/design/spec.md").write_text(shipped, encoding="utf-8")
    assert summary_lines(root)[0] == "tasks: 0"


def test_owner_approval_unlocks_the_closing_task(tmp_path: Path) -> None:
    approve = task_block("approve-spec", status="HUMAN-GATED")
    review = task_block("review-plan", status="HUMAN-GATED", audit=True, requires=("approve-spec",))
    root = write_project(tmp_path, plan=plan_with(human_blocks=(approve, review)))

    assert summary_lines(root) == [
        "tasks: 2",
        "agent lane: 0",
        "human lane: 2",
        "statuses: HUMAN-GATED=2",
        "tasks from discovered work: 0",
        "full suite: no pass recorded, required at group audit",
        "computer: strong, unknown memory; tasks that need a strong one: 0",
        "priority agent task: none",
        "priority human task: approve-spec [feature]",
        "",
        "next human prompt:",
        task_prompt("approve-spec", HUMAN_SECTION),
    ]
    remaining = task_block("review-plan", status="HUMAN-GATED", audit=True)
    (root / "docs/impl/plan.md").write_text(plan_with(human_blocks=(remaining,)), encoding="utf-8")
    assert "priority human task: review-plan [feature]" in summary_lines(root)


def test_summary_counts_statuses_and_selects_required_work(tmp_path: Path) -> None:
    optional = task_block("optional-first", optional=True, audit=True, requires=("required-next",))
    required = task_block("required-next", audit=True)
    plan = plan_with(required, optional)
    root = write_project(tmp_path, plan=plan)

    lines = summary_lines(root)

    assert "tasks: 2" in lines
    assert "statuses: CLEAR=2" in lines
    assert "priority agent task: required-next [feature]" in lines


def test_invalid_plan_summary_refuses_to_schedule(tmp_path: Path) -> None:
    root = write_project(tmp_path, plan=plan_with())

    assert summary_lines(root) == ["plan is invalid; run make lint-spec-plan"]
    assert main(["--root", str(root)]) == 1


def test_required_work_precedes_optional_work_across_capabilities(tmp_path: Path) -> None:
    optional = task_block("refine-foundation", capability="foundation", optional=True, audit=True)
    plan = plan_with(task_block(audit=True)).replace(
        "### Feature", f"### Foundation -- `foundation`\n\n{optional}\n### Feature", 1
    )
    root = write_project(tmp_path, spec=SPEC, plan=plan)

    assert "priority agent task: build-feature [feature]" in summary_lines(root)


def test_priority_skips_task_waiting_on_other_lane(tmp_path: Path) -> None:
    waiting = task_block(requires=("review-feature",))
    next_task = task_block(identifier="prepare-fixtures")
    review = task_block(identifier="review-feature", status="HUMAN-GATED")
    audit = task_block("audit", audit=True, requires=("prepare-fixtures", "build-feature"))
    root = write_project(
        tmp_path, plan=plan_with(waiting, next_task, audit, human_blocks=(review,))
    )

    assert "priority agent task: prepare-fixtures [feature]" in summary_lines(root)
    assert "priority human task: review-feature [feature]" in summary_lines(root)


def test_priority_reports_lane_blocked_by_open_prerequisite(tmp_path: Path) -> None:
    waiting = task_block(audit=True, requires=("review-feature",))
    review = task_block(identifier="review-feature", status="HUMAN-GATED")
    root = write_project(tmp_path, plan=plan_with(waiting, human_blocks=(review,)))

    assert "priority agent task: all waiting on prerequisites" in summary_lines(root)


def test_a_weak_computer_gets_the_tasks_for_a_strong_one_last(tmp_path: Path) -> None:
    strong = task_block(identifier="large-backfill").replace(
        "- Agent status:", "- Host: STRONG\n- Agent status:"
    )
    small = task_block(identifier="small-task", requires=(), audit=False)
    audit = task_block(identifier="audit", requires=("large-backfill", "small-task"), audit=True)
    root = write_project(tmp_path, plan=plan_with(strong, small, audit))

    weak = summary_lines(root, 15 * GIB)
    assert "computer: weak, 15.0 GiB; tasks that need a strong one: 1" in weak
    assert "priority agent task: small-task [feature]" in weak

    for memory in (64 * GIB, None):
        assert "priority agent task: large-backfill [feature]" in summary_lines(root, memory)


def test_a_weak_computer_is_told_when_only_a_task_for_a_strong_one_is_ready(
    tmp_path: Path,
) -> None:
    strong = task_block(audit=True).replace("- Agent status:", "- Host: STRONG\n- Agent status:")
    root = write_project(tmp_path, plan=plan_with(strong))

    expected = "priority agent task: build-feature (needs a strong computer) [feature]"
    assert expected in summary_lines(root, 15 * GIB)


def test_the_summary_tells_the_state_of_the_full_suite(tmp_path: Path) -> None:
    lines = summary_lines(write_project(tmp_path))

    assert any(line.startswith("full suite: no pass recorded") for line in lines)
