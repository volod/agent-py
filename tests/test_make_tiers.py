"""The gates run the test tiers that the guide promises."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UNIT = "not integration and not heavy"
INTEGRATION = "integration and not heavy"
HEAVY = "heavy"


def _dry_run(target: str) -> str:
    command = ["make", "--no-print-directory", "-n", "-C", str(ROOT), target]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def _selections(target: str) -> list[str]:
    return re.findall(r'-m pytest [^\n]*?-m "([^"]+)"', _dry_run(target))


def test_each_gate_selects_its_tiers() -> None:
    assert _selections("ci-github") == [UNIT]
    assert _selections("ci-task") == []
    assert _selections("task-unit") == [UNIT]
    assert _selections("task-local") == ["not heavy"]
    assert _selections("ci-full") == [UNIT, INTEGRATION]
    # The group gate runs inside the task gate, which reuses a recorded pass.
    assert _selections("ci-release") == [HEAVY]
    assert "tests.task_gate --group" in _dry_run("ci-release")


def test_the_task_gate_runs_only_named_tests_and_the_full_suite_records_its_pass() -> None:
    assert "tests.task_gate" in _dry_run("test-task")
    assert "@$TASK_LIST" in _dry_run("task-local")
    assert "full_suite record" in _dry_run("ci-full")
    assert "full_suite record" not in _dry_run("ci-task")
