"""Summarize the forward plan, or print the brief of one task."""

import argparse
import logging
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from agent_py.quality.full_suite import status_line
from agent_py.quality.host import GIB, is_weak, total_memory
from agent_py.quality.plan_brief import UnknownTaskError, task_brief
from agent_py.quality.plan_dependencies import prerequisites
from agent_py.quality.plan_design import design_review_line, design_reviews
from agent_py.quality.plan_diff import PlanRevisionError, plan_diff_lines
from agent_py.quality.plan_integrity import PLAN_DOC, integrity_findings
from agent_py.quality.plan_model import (
    AGENT_SECTION,
    HUMAN_SECTION,
    Task,
    read_tasks,
)
from agent_py.quality.plan_prompt import LANE_SECTIONS, task_prompt
from agent_py.quality.project_root import discover_project_root

_LOG = logging.getLogger(__name__)


INVALID_PLAN_MESSAGE = "plan is invalid; run make lint-spec-plan"


def _next_task(tasks: list[Task], section: str, weak_host: bool) -> Task | None:
    candidates = (task for task in tasks if task.section == section and not prerequisites(task))
    # Validated document order preserves registry order between tasks of equal priority. A weak
    # computer gets the tasks that need a strong one last.
    return min(
        candidates,
        key=lambda task: (weak_host and task.needs_strong_host, task.optional),
        default=None,
    )


def _lane_priority(tasks: list[Task], section: str, weak_host: bool) -> str:
    task = _next_task(tasks, section, weak_host)
    if task is None:
        lane_has_tasks = any(other.section == section for other in tasks)
        return "all waiting on prerequisites" if lane_has_tasks else "none"
    optional = " (optional)" if task.optional else ""
    optional += " (needs a strong computer)" if weak_host and task.needs_strong_host else ""
    return f"{task.identifier}{optional} [{task.group}]"


def _host_line(tasks: list[Task], memory: int | None) -> str:
    size = "unknown memory" if memory is None else f"{memory / GIB:.1f} GiB"
    strength = "weak" if is_weak(memory) else "strong"
    waiting = sum(task.needs_strong_host for task in tasks)
    return f"computer: {strength}, {size}; tasks that need a strong one: {waiting}"


def _prompt_lines(tasks: list[Task], weak_host: bool) -> list[str]:
    lines: list[str] = []
    for lane, section in LANE_SECTIONS.items():
        task = _next_task(tasks, section, weak_host)
        if task is not None:
            lines += ["", f"next {lane} prompt:", task_prompt(task.identifier, section)]
    return lines


def summary_lines(
    project_root: Path, memory: int | None = None, data_dir: Path | None = None
) -> list[str]:
    """Render lane counts, lane priority and next-task prompts after validating the plan.

    `memory` is the total memory of the computer in bytes; an unknown size holds no task back.
    """
    if integrity_findings(project_root):
        return [INVALID_PLAN_MESSAGE]

    tasks = read_tasks(project_root / PLAN_DOC)
    status_counts = Counter(task.agent_status for task in tasks)
    lines = [
        f"tasks: {len(tasks)}",
        f"agent lane: {sum(task.section == AGENT_SECTION for task in tasks)}",
        f"human lane: {sum(task.section == HUMAN_SECTION for task in tasks)}",
    ]
    if status_counts:
        rendered = ", ".join(
            f"{status}={count}" for status, count in sorted(status_counts.items()) if status
        )
        lines.append(f"statuses: {rendered}")
    lines.append(f"tasks from discovered work: {sum(task.is_discovered for task in tasks)}")
    if reviews := design_reviews(tasks):
        lines.append(design_review_line(reviews))
    lines += [status_line(project_root, data_dir), _host_line(tasks, memory)]
    weak_host = is_weak(memory)
    lines.append(f"priority agent task: {_lane_priority(tasks, AGENT_SECTION, weak_host)}")
    lines.append(f"priority human task: {_lane_priority(tasks, HUMAN_SECTION, weak_host)}")
    return lines + _prompt_lines(tasks, weak_host)


def _print_brief(project_root: Path, identifier: str, data_dir: Path | None) -> int:
    try:
        brief = task_brief(project_root, identifier, data_dir)
    except UnknownTaskError as error:
        _LOG.error("ERROR: %s", error)
        return 1
    # The brief is the output of the command, so it can be piped, unlike log messages.
    sys.stdout.write(f"{brief}\n")
    return 0


def _print_prompt(project_root: Path, lane: str) -> int:
    if integrity_findings(project_root):
        _LOG.error("ERROR: %s", INVALID_PLAN_MESSAGE)
        return 1
    section = LANE_SECTIONS[lane]
    task = _next_task(read_tasks(project_root / PLAN_DOC), section, is_weak(total_memory()))
    if task is None:
        _LOG.error("ERROR: no ready %s task; run make plan-status", lane)
        return 1
    # The prompt is the output of the command, so it can be passed to an agent CLI.
    sys.stdout.write(f"{task_prompt(task.identifier, section)}\n")
    return 0


def _print_diff(project_root: Path, base: str | None) -> int:
    try:
        lines = plan_diff_lines(project_root, base)
    except PlanRevisionError as error:
        _LOG.error("ERROR: %s", error)
        return 1
    sys.stdout.write("".join(f"{line}\n" for line in lines))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Print plan status, a task brief, a plan diff or the next task prompt."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description="summarize the forward implementation plan")
    parser.add_argument("--root", type=Path, default=None)
    parser.add_argument("--data-dir", type=Path, help="default: .data in the project root")
    commands = parser.add_subparsers(dest="command")
    task = commands.add_parser("task", help="print one open task with the context to start it")
    task.add_argument("identifier", metavar="ID", help="task ID from its plan heading")
    prompt = commands.add_parser("prompt", help="print the session prompt for the next task")
    prompt.add_argument("lane", nargs="?", default="agent", choices=list(LANE_SECTIONS))
    diff = commands.add_parser("diff", help="list tasks removed, added and changed since BASE")
    diff.add_argument("base", nargs="?", default=None, help="Git revision; default: branch start")
    args = parser.parse_args(argv)
    root = args.root.resolve() if args.root else discover_project_root()
    if args.command == "task":
        return _print_brief(root, args.identifier, args.data_dir)
    if args.command == "diff":
        return _print_diff(root, args.base)
    if args.command == "prompt":
        return _print_prompt(root, args.lane)
    lines = summary_lines(root, total_memory(), args.data_dir)
    for line in lines:
        _LOG.info("%s", line)
    return 1 if lines == [INVALID_PLAN_MESSAGE] else 0


if __name__ == "__main__":
    raise SystemExit(main())
