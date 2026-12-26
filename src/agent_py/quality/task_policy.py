"""Map project behavior to suites as it is introduced. Unmapped inputs widen to the full gate."""

FULL = (
    "src/agent_py/quality/task_",
    "src/agent_py/quality/project_",
    "src/agent_py/quality/full_suite.py",
    "src/agent_py/db/",
    "src/agent_py/contracts/",
    "contracts/",
)
UNITS = {
    "src/agent_py/quality/": "tests/quality",
    "src/agent_py/metadata.py": "tests/test_metadata.py",
    "src/agent_py/cli.py": "tests/test_cli.py",
}
# Most specific prefix under src/agent_py/ first. For example, map "orders/" to
# ("tests/integration/test_orders.py::test_retry",). Its units live in tests/orders.
BOUNDARIES: dict[str, tuple[str, ...]] = {}
# Add the synthetic recovery history with the first service boundary.
GROUP_CASES: tuple[str, ...] = ()
# Projects with live adapters or heavy checks name required node IDs here.
LIVE_CASES: tuple[str, ...] = ()
RELEASE_CASES: tuple[str, ...] = ()

# Map each disposable adapter target to its compatibility, login and write paths.
LOCAL_ADAPTERS: dict[str, tuple[str, ...]] = {}
