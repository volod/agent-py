"""Required gates need executed tests. Check reports in the controller, including xdist runs."""

import os
from pathlib import Path

import pytest

from agent_py.quality.task_policy import BOUNDARIES, GROUP_CASES, LIVE_CASES, RELEASE_CASES


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--require-runs", choices=("group", "task", "live", "release", "boundary"))


def pytest_configure(config: pytest.Config) -> None:
    mode = config.getoption("--require-runs")
    if mode and not hasattr(config, "workerinput"):
        config.pluginmanager.register(Evidence(mode))


class Evidence:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.missing = set(GROUP_CASES) if mode == "group" else set()
        if mode == "release":
            self.missing.update(RELEASE_CASES)
        if mode == "live":
            self.missing.update(LIVE_CASES)
        if mode == "group":
            self.missing.update(case for cases in BOUNDARIES.values() for case in cases)
        if mode == "task":
            self.missing.update(
                Path(os.environ["TASK_LIST"]).read_text(encoding="utf-8").splitlines()
            )
        self.skipped: set[str] = set()

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        if report.skipped:
            self.skipped.add(report.nodeid)
        if report.when == "call" and report.passed:
            for case in (
                report.nodeid,
                report.nodeid.split("[", 1)[0],
                report.nodeid.partition("::")[0],
            ):
                self.missing.discard(case)

    def pytest_sessionfinish(self, session: pytest.Session, exitstatus: int) -> None:
        # The starter has no service or scale tests. A configured tier must execute.
        optional = (self.mode == "release" and not RELEASE_CASES) or (
            self.mode == "group" and not GROUP_CASES and not BOUNDARIES
        )
        if optional and exitstatus == pytest.ExitCode.NO_TESTS_COLLECTED:
            session.exitstatus = pytest.ExitCode.OK
        if self.mode == "group" and not GROUP_CASES:
            self.missing.add("configure GROUP_CASES for this service")
        if exitstatus != pytest.ExitCode.OK:
            return
        if self.missing or self.skipped:
            reporter = session.config.pluginmanager.get_plugin("terminalreporter")
            if reporter:
                for node in sorted(self.missing | self.skipped):
                    reporter.write_line(f"Required test did not pass: {node}", red=True)
            session.exitstatus = pytest.ExitCode.TESTS_FAILED
