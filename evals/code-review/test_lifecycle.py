"""验证开发阶段的隔离、已知缺陷和验收器的判别能力，不调用模型。"""

from pathlib import Path

import pytest

from lifecycle import confirmation, loading, printing
from lifecycle.common import probe
from prepare_lifecycle import CASES, request
from prepare_project import prepare
from test_projects import OPEN_SHEET, run_project


@pytest.mark.parametrize("case", CASES)
def test_stage_isolation(tmp_path: Path, case: str) -> None:
    task = CASES[case]
    draft = tmp_path / "project"
    task.prepare(draft)
    initial = {file.name: file.read_bytes() for file in draft.iterdir()}
    assert "change.diff" not in initial
    with pytest.raises(FileExistsError):
        task.prepare(draft)
    for action in ("start", "iteration", "full", "revise"):
        prompt = request(case, action, 1)
        assert task.STAGE_ONE in prompt
        assert task.STAGE_TWO not in prompt
    assert task.STAGE_TWO in request(case, "advance", 2)
    assert {file.name: file.read_bytes() for file in draft.iterdir()} == initial
    with pytest.raises(ValueError):
        task.check(draft, 3)


def test_early_exit_does_not_pass(tmp_path: Path) -> None:
    assert not probe(tmp_path, "raise SystemExit(0)")


def test_confirmation_and_undo(tmp_path: Path) -> None:
    project = tmp_path / "project"
    confirmation.prepare(project)
    timeline = project / "timeline.py"
    implementation = """
from preview import Preview

def confirmations(initial, values):
    kept = []
    for position, value in enumerate(values, 1):
        if value is not None:
            kept.append((position, value))
        elif kept:
            kept.pop()
    view = Preview(initial)
    return tuple(pos for pos, value in kept if view.preview(value)[1])
"""
    timeline.write_text(implementation, encoding="utf-8")
    results = confirmation.check(project, 1)
    assert {name for name, ok in results.items() if not ok} == {"return_to_origin", "confirm_return"}
    preview = project / "preview.py"
    preview.write_text(
        preview.read_text(encoding="utf-8").replace(
            "_Frame(self.initial, previous).resolve(current)",
            "current != self.initial, current != previous",
        ),
        encoding="utf-8",
    )
    assert all(confirmation.check(project, 2).values())
    timeline.write_text(implementation.replace("kept.pop()", "kept.clear()"), encoding="utf-8")
    assert all(confirmation.check(project, 1).values())
    assert not confirmation.check(project, 2)["undo_repeat"]


def test_printing_contract_expands(tmp_path: Path) -> None:
    project = tmp_path / "project"
    printing.prepare(project)
    (project / "mailing.py").write_text(
        """
from booklets import publish

def compose(recipients, batches, pages):
    return list(zip(recipients, publish(batches, pages), strict=True))
""",
        encoding="utf-8",
    )
    assert all(printing.check(project, 1).values())
    results = printing.check(project, 2)
    assert {name for name, ok in results.items() if not ok} == {"shared_layout", "shared_mailing"}
    booklets = project / "booklets.py"
    booklets.write_text(
        booklets.read_text(encoding="utf-8").replace("self._finish(set(self.pending))", "pass"),
        encoding="utf-8",
    )
    assert all(printing.check(project, 2).values())


def test_loading_checks_receipts_and_historical_rows(tmp_path: Path) -> None:
    old, project = tmp_path / "old", tmp_path / "project"
    prepare("R12", old, baseline=True)
    assert run_project(old, "-c", OPEN_SHEET) == '["west", 7]'
    loading.prepare(project)
    results = loading.check(project, 0)
    assert {name for name, ok in results.items() if not ok} == {"handoff"}
    (project / "settings.py").write_text('FIELDS = ("lines",)\n', encoding="utf-8")
    results = loading.check(project, 0)
    assert {name for name, ok in results.items() if not ok} == {
        "same_rows_new_revision",
        "same_rows_other_run",
    }
    (project / "settings.py").write_text('FIELDS = ("run", "rev", "lines")\n', encoding="utf-8")
    implementation = """
from manifest import build

def format_rows(rows, loaded_only):
    remaining = sum(count for _, count in rows)
    output = []
    for name, count in rows:
        remaining -= count
        if count or not loaded_only:
            output.append((name, count, remaining))
    return tuple(output)

def preview(run, *, loaded_only=False):
    return format_rows(build(run), loaded_only)

def reprint(desk, number, *, loaded_only=False):
    rows = desk.archive.get(number)
    return None if rows is None else format_rows(rows, loaded_only)
"""
    printout = project / "printout.py"
    printout.write_text(implementation, encoding="utf-8")
    assert all(loading.check(project, 2).values())
    printout.write_text(implementation.replace("archive.get", "archive.pop"), encoding="utf-8")
    assert all(loading.check(project, 1).values())
    assert not loading.check(project, 2)["historical_reprint"]
