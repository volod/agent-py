from pathlib import Path

import pytest

from agent_py.quality.plan_model import AGENT_SECTION, HUMAN_SECTION, PLAN_SECTIONS
from agent_py.quality.plan_prompt import LANE_SECTIONS, PROMPT_TEMPLATES, task_prompt
from agent_py.quality.plan_summary import main, summary_lines
from tests.quality._plan_fixture import plan_with, task_block, write_project


def _waiting_plan() -> str:
    waiting = task_block(audit=True, requires=("review-feature",))
    review = task_block(identifier="review-feature", status="HUMAN-GATED")
    return plan_with(waiting, human_blocks=(review,))


def test_every_lane_has_a_single_line_prompt_naming_the_task_command() -> None:
    assert set(PROMPT_TEMPLATES) == set(PLAN_SECTIONS) == set(LANE_SECTIONS.values())
    for section in PLAN_SECTIONS:
        prompt = task_prompt("build-feature", section)
        assert "`make plan-task TASK=build-feature`" in prompt
        assert "\n" not in prompt
        assert prompt.isascii()


def test_every_prompt_requires_a_verified_fix_or_plan_task() -> None:
    for lane in PROMPT_TEMPLATES:
        prompt = task_prompt("build-feature", lane)
        assert "Discovered work" in prompt
        assert "every bug, issue or corner case" in prompt
        assert "verify the fix" in prompt
        assert "create or update a plan task with an acceptance check" in prompt
        assert "Report each fix or linked task ID" in prompt
        assert "Keep the planned work to the scope boundary" in prompt
        assert "when it is in scope or small" in prompt
        assert "by root cause in one bugfix task of at most medium size" in prompt
        assert "Remove or refuse behavior that nothing uses" in prompt
        assert "Leave no finding only documented" in prompt
        assert "ask me at once with the options, your recommendation" in prompt
        assert "the option to create a human task" in prompt
        assert "drop" not in prompt
        assert "threshold" not in prompt


def test_agent_prompt_limits_review_and_commits() -> None:
    prompt = task_prompt("build-feature", AGENT_SECTION)

    assert "Start an independent review only when the task is a group audit" in prompt
    assert "Do not commit." in prompt


def test_prompt_ignores_task_body_so_hand_edits_cannot_break_it(tmp_path: Path) -> None:
    edited = task_block(audit=True).replace(
        "Describe future product behavior.", "Free text {task} with braces."
    )
    root = write_project(tmp_path, plan=plan_with(edited))

    lines = summary_lines(root)

    assert task_prompt("build-feature", AGENT_SECTION) in lines
    assert not any("{" in line for line in lines)


def test_summary_prints_a_prompt_for_each_ready_lane(tmp_path: Path) -> None:
    review = task_block(identifier="review-feature", status="HUMAN-GATED")
    audit = task_block("audit", audit=True, requires=("prepare-fixtures", "review-feature"))
    plan = plan_with(task_block("prepare-fixtures"), audit, human_blocks=(review,))
    root = write_project(tmp_path, plan=plan)

    lines = summary_lines(root)

    agent = task_prompt("prepare-fixtures", AGENT_SECTION)
    assert lines[lines.index("next agent prompt:") + 1] == agent
    human = task_prompt("review-feature", HUMAN_SECTION)
    assert lines[lines.index("next human prompt:") + 1] == human


def test_summary_omits_the_prompt_of_a_lane_without_ready_work(tmp_path: Path) -> None:
    root = write_project(tmp_path, plan=_waiting_plan())

    lines = summary_lines(root)

    assert "priority agent task: all waiting on prerequisites" in lines
    assert "next agent prompt:" not in lines
    assert "next human prompt:" in lines


def test_prompt_command_writes_only_the_prompt(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write_project(tmp_path, plan=_waiting_plan())

    assert main(["--root", str(root), "prompt", "human"]) == 0
    assert capsys.readouterr().out == task_prompt("review-feature", HUMAN_SECTION) + "\n"


def test_prompt_command_refuses_a_lane_without_ready_work(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write_project(tmp_path, plan=_waiting_plan())

    assert main(["--root", str(root), "prompt"]) == 1
    assert capsys.readouterr().out == ""


def test_prompt_command_refuses_an_invalid_plan(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write_project(tmp_path, plan=plan_with())

    assert main(["--root", str(root), "prompt"]) == 1
    assert capsys.readouterr().out == ""
