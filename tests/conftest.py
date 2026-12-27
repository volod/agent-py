"""Shared pytest configuration: the local-only markers.

`make ci` and GitHub Actions run the tests without a marker. `make ci-task` follows changed paths, `make ci-full` all of them, and `make ci-release` the heavy ones.
"""

import pytest

pytest_plugins = ("tests.gate_evidence", "tests.parallel_runs")

MARKERS = {
    "integration": "needs a local service such as a database; runs only locally",
    "heavy": "needs large memory or about 10 seconds or more; runs only before a release",
}


def pytest_configure(config: pytest.Config) -> None:
    for name, meaning in MARKERS.items():
        config.addinivalue_line("markers", f"{name}: {meaning}")
