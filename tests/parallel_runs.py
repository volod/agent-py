"""Pytest plugin: `-n auto` starts as many processes as this computer can use.

Each process gets a CPU and WORKER_BYTES of the free memory, after a reserve for the rest of the
system. More CPUs and memory give more processes without a setting. `PYTEST_WORKERS=<n>` replaces the
count and `PYTEST_WORKERS=0` runs one process, with the same results.
"""

import os

import pytest

from agent_py.quality.host import GIB, MEMINFO, meminfo_bytes

# Raise the budget when the unit tests of the project need more: about twice the measured average.
WORKER_BYTES = GIB // 2
RESERVE_BYTES = 2 * GIB
_COUNT = pytest.StashKey[str]()


def worker_count(cpus: int, free: int | None) -> int:
    """At least one process. An unknown amount of memory sets no limit."""
    if free is None:
        return max(cpus, 1)
    return max(min(cpus, (free - RESERVE_BYTES) // WORKER_BYTES), 1)


def usable_cpus() -> int:
    if hasattr(os, "sched_getaffinity"):
        return len(os.sched_getaffinity(0))
    return os.cpu_count() or 1


def free_memory() -> int | None:
    try:
        return meminfo_bytes(MEMINFO.read_text(encoding="ascii"), "MemAvailable")
    except (OSError, ValueError):
        return None


@pytest.hookimpl(optionalhook=True)
def pytest_xdist_auto_num_workers(config: pytest.Config) -> int:
    cpus, free = usable_cpus(), free_memory()
    count = worker_count(cpus, free)
    memory = "unknown" if free is None else f"{free / GIB:.1f} GiB"
    config.stash[_COUNT] = f"test workers: {count} (cpus {cpus}, free memory {memory})"
    return count


def pytest_sessionstart(session: pytest.Session) -> None:
    # Written also under -q, which hides the report header.
    reporter = session.config.pluginmanager.get_plugin("terminalreporter")
    line = session.config.stash.get(_COUNT, None)
    if reporter is not None and line is not None:
        reporter.write_line(line)
