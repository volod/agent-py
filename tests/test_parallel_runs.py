"""A larger computer runs more test processes, and a small one is not overloaded."""

import pytest

from agent_py.quality.host import GIB
from tests.parallel_runs import worker_count


@pytest.mark.parametrize(
    ("cpus", "free", "workers"),
    [
        (4, 3 * GIB, 2),
        (8, GIB, 1),
        (16, 23 * GIB, 16),
        (64, 120 * GIB, 64),
        (64, 18 * GIB, 32),
        (8, None, 8),
    ],
)
def test_the_processes_follow_the_cpus_and_the_free_memory(
    cpus: int, free: int | None, workers: int
) -> None:
    assert worker_count(cpus, free) == workers
