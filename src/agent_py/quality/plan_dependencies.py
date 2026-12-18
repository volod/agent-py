"""Validate open-task prerequisites and identify tasks blocked by them."""

import re
from collections import defaultdict
from graphlib import CycleError, TopologicalSorter

from agent_py.quality.plan_model import Task

_TASK_ID = re.compile(r"`([a-z0-9][a-z0-9-]*)`")


def prerequisites(task: Task) -> list[str]:
    """Return the open task IDs explicitly required before a task can start."""
    return _TASK_ID.findall(task.fields.get("requires", ""))


def _task_findings(task: Task, tasks_by_id: dict[str, Task]) -> list[str]:
    where = f"`{task.identifier}`"
    findings: list[str] = []
    if "requires" in task.fields and not re.fullmatch(
        rf"{_TASK_ID.pattern}(?:,\s*{_TASK_ID.pattern})*", task.fields["requires"]
    ):
        findings.append(f"{where}: Requires must list comma-separated backticked task IDs")
    for identifier in prerequisites(task):
        prerequisite = tasks_by_id.get(identifier)
        if prerequisite is None:
            findings.append(f"{where}: requires unknown open task `{identifier}`")
        elif prerequisite.optional and not task.optional:
            findings.append(f"{where}: required work depends on optional task `{identifier}`")
    return findings


def _audit_scope(audit: Task, graph: dict[str, list[str]]) -> set[str]:
    """Follow Requires across both lanes, including the closing task itself."""
    pending = [audit.identifier]
    seen: set[str] = set()
    while pending:
        identifier = pending.pop()
        if identifier not in seen:
            seen.add(identifier)
            pending.extend(graph[identifier])
    return seen


def _audit_findings(work: list[Task], scope: list[Task], graph: dict[str, list[str]]) -> list[str]:
    if not work:
        return []
    audits = [task for task in work if "group audit" in task.fields]
    if len(audits) != 1 or not audits[0].fields["group audit"]:
        kind = "optional" if work[0].optional else "required"
        return [f"`{work[0].group}`: {kind} work needs exactly one non-empty `Group audit`"]
    audit = audits[0]
    missing = {task.identifier for task in scope} - _audit_scope(audit, graph)
    return [
        f"`{audit.identifier}`: must wait for `{item}` via Requires" for item in sorted(missing)
    ]


def dependency_findings(tasks: list[Task]) -> list[str]:
    """Check prerequisite syntax, targets, cycles and terminal audits across both lanes."""
    tasks_by_id = {task.identifier: task for task in tasks}
    findings = [finding for task in tasks for finding in _task_findings(task, tasks_by_id)]
    graph = {task.identifier: prerequisites(task) for task in tasks}
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        findings.append("task dependency cycle: " + " -> ".join(error.args[1]))
    if findings:
        return findings

    groups: dict[str, list[Task]] = defaultdict(list)
    for task in tasks:
        groups[task.group].append(task)
    for members in groups.values():
        required = [task for task in members if not task.optional]
        optional = [task for task in members if task.optional]
        findings.extend(_audit_findings(required, required, graph))
        findings.extend(_audit_findings(optional, members, graph))
    return findings
