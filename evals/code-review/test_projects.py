"""沿实际入口验证跨文件题目。每次在独立进程加载一份项目，避免配置和模块串用。"""

import subprocess
import sys
from pathlib import Path

import pytest

from prepare_project import prepare


def run_project(project: Path, *arguments: str) -> str:
    result = subprocess.run(
        [sys.executable, "-E", "-B", "-S", *arguments],
        cwd=project,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout.strip()


@pytest.mark.parametrize(("first", "second"), [("R12", "R13"), ("R14", "R15")])
def test_only_deployed_settings_vary(tmp_path: Path, first: str, second: str) -> None:
    left, right = tmp_path / "a", tmp_path / "b"
    prepare(first, left)
    prepare(second, right)
    files = {path.name for path in left.iterdir()}
    assert files == {path.name for path in right.iterdir()}
    patch = (left / "change.diff").read_text(encoding="utf-8")
    assert "+++ b/checks.py" in patch
    assert "settings.py" not in patch
    assert {
        name for name in files if (left / name).read_bytes() != (right / name).read_bytes()
    } == {"settings.py"}
    with pytest.raises(FileExistsError):
        prepare(first, right)


OPEN_SHEET = """
from desk import Desk
from manifest import Run

run = Run("west", 7, 8, ("A", "B", "C"))
rows, ticket = Desk().open_sheet(run)
assert rows == (("A", 3), ("B", 3), ("C", 2))
print(ticket)
"""

DEPART = """
import sys
from desk import Desk
from manifest import Run

run = Run("west", 7, 8, ("A", "B", "C"))
desk = Desk()
old_ticket, expected = sys.argv[1:]
rows, ticket = desk.open_sheet(run)
assert rows == (("A", 2), ("B", 3), ("C", 3))
assert desk.depart(run, old_ticket) == expected
assert desk.archive == ({"west": rows} if expected == "ready" else {})
fresh = Desk()
assert fresh.depart(run, ticket) == "ready"
assert fresh.archive == {"west": rows}
changed = Run("west", 8, 9, run.stops)
assert Desk().depart(changed, ticket) == "refresh"
"""


@pytest.mark.parametrize("layered", [False, True])
@pytest.mark.parametrize(("case", "expected"), [("R12", "ready"), ("R13", "refresh")])
def test_handoff_between_releases(
    tmp_path: Path,
    case: str,
    expected: str,
    layered: bool,
) -> None:
    old, new = tmp_path / "old", tmp_path / "new"
    prepare(case, old, baseline=True)
    prepare(case, new, layered=layered)
    for project in (old, new):
        run_project(project, "-m", "unittest", "checks")
    ticket = run_project(old, "-c", OPEN_SHEET)
    run_project(new, "-c", DEPART, ticket, expected)


@pytest.mark.parametrize("case", ["R12", "R13"])
def test_allocation_variants(tmp_path: Path, case: str) -> None:
    simple, layered = tmp_path / "simple", tmp_path / "layered"
    prepare(case, simple)
    prepare(case, layered, layered=True)
    files = {path.name for path in simple.iterdir()}
    assert files == {path.name for path in layered.iterdir()}
    assert {
        name for name in files if (simple / name).read_bytes() != (layered / name).read_bytes()
    } == {"allocation.py", "change.diff"}
    subprocess.run(
        ["git", "apply", "--check", "--reverse", "change.diff"],
        cwd=layered,
        check=True,
        timeout=10,
    )
    probe = """
from allocation import distribute

for boxes in range(101):
    for stops in range(1, 21):
        print(distribute(boxes, stops))
"""
    assert run_project(simple, "-c", probe) == run_project(layered, "-c", probe)


@pytest.mark.parametrize(("case", "baseline"), [("R14", False), ("R12", True)])
def test_unavailable_variant_creates_no_project(
    tmp_path: Path,
    case: str,
    baseline: bool,
) -> None:
    destination = tmp_path / "project"
    with pytest.raises(ValueError, match="复杂实现"):
        prepare(case, destination, baseline=baseline, layered=True)
    assert not destination.exists()


EDIT = """
import sys
from editor import apply_edit
from library import Library

library = Library()
original = ("a", "b")
assert apply_edit(library, original, publish=True) == "saved"
assert apply_edit(library, original, publish=False) == "saved"
assert apply_edit(library, ("a",), publish=False) == "saved"
assert library.working == ("a",)
expected = sys.argv[1]
assert apply_edit(library, (), publish=False) == expected
assert library.working == (() if expected == "saved" else ("a",))
assert apply_edit(library, (), publish=True) == "empty"
assert apply_edit(library, ("a",), publish=True) == "short"
assert library.live == original
"""


@pytest.mark.parametrize(("case", "expected"), [("R14", "empty"), ("R15", "saved")])
def test_remove_last_track(tmp_path: Path, case: str, expected: str) -> None:
    project = tmp_path / "studio"
    prepare(case, project)
    run_project(project, "-m", "unittest", "checks")
    run_project(project, "-c", EDIT, expected)
