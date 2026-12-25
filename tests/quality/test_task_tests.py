"""The integration tests of a task: the end-to-end tests and the changed test files."""

import ast
import subprocess
from pathlib import Path

import pytest

from agent_py.quality import task_tests as module
from agent_py.quality.task_tests import END_TO_END, main, task_tests

ROOT = Path(__file__).resolve().parents[2]
LISTED = ("tests/a/test_first.py::test_one", "tests/b/test_second.py::test_two")


def test_each_end_to_end_test_exists_and_is_not_heavy() -> None:
    for test in END_TO_END:
        path, _, name = test.partition("::")
        tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
        found = [item for item in tree.body if isinstance(item, ast.FunctionDef)]
        (function,) = (item for item in found if item.name == name)
        assert not any("heavy" in ast.unparse(item) for item in function.decorator_list), test


def test_changed_test_files_join_and_are_not_named_twice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(module, "END_TO_END", LISTED)
    changed = [
        "tests/a/test_first.py",
        "tests/c/test_new.py",
        "tests/c/support.py",
        "src/test_x.py",
    ]
    for path in changed:
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).touch()
    # A deleted test file cannot run.
    chosen = task_tests(tmp_path, [*changed, "tests/c/test_gone.py"])
    assert chosen == ["tests/a/test_first.py", LISTED[1], "tests/c/test_new.py"]


def test_the_command_reads_edited_and_new_files_from_git(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def git(*args: str) -> None:
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.org")
        subprocess.run(["git", *identity, *args], cwd=tmp_path, check=True, capture_output=True)

    monkeypatch.setattr(module, "END_TO_END", ())
    (tmp_path / "tests").mkdir()
    for name in ("test_edited.py", "test_same.py"):
        (tmp_path / "tests" / name).write_text("", encoding="ascii")
    git("init", "-q")
    git("add", ".")
    git("commit", "-qm", "start")
    assert main(["--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out == ""
    (tmp_path / "tests/test_edited.py").write_text("x = 1\n", encoding="ascii")
    (tmp_path / "tests/test_new.py").touch()
    assert main(["--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines() == ["tests/test_edited.py", "tests/test_new.py"]
    assert main(["--root", str(tmp_path), "--base", "missing"]) == 1
