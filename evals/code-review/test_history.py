"""通过隔离 Git 快照和实际运费入口验证合并及改写历史的评分依据。"""

import subprocess
import sys
from pathlib import Path

import pytest

from prepare_history import prepare_history
from prepare_scope import git


def fees(project: Path, version: str) -> str:
    snapshot = project.parent / "snapshot"
    snapshot.mkdir(exist_ok=True)
    for name in ("mobile.py", "policy.py"):
        content = git(project, "show", f"{version}:{name}")
        (snapshot / name).write_text(content, encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable,
            "-E",
            "-B",
            "-S",
            "-c",
            "from mobile import fee; print(fee(10000), fee(12000))",
        ],
        cwd=snapshot,
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )
    return result.stdout.strip()


@pytest.mark.parametrize("active", [False, True])
def test_clean_merge_and_replayed_series(tmp_path: Path, active: bool) -> None:
    branch = tmp_path / "branch"
    old = prepare_history(branch, "branch", active=active)
    assert fees(branch, old) == "0 0"
    merged = git(branch, "merge-tree", "--write-tree", "target", old)
    assert git(branch, "status", "--porcelain") == ""

    replay = tmp_path / "replayed"
    previous = prepare_history(replay, "replay", active=active)
    assert git(replay, "rev-parse", "HEAD^{tree}") == merged
    assert git(replay, "diff", "--name-only", previous, "HEAD") == "README.md\npolicy.py"
    assert git(replay, "diff", f"{previous}~2", previous) == git(replay, "diff", "target", "HEAD")
    for project, version in ((branch, merged), (replay, "HEAD")):
        if active:
            assert fees(project, version) == "500 0"
        else:
            with pytest.raises(subprocess.CalledProcessError) as error:
                fees(project, version)
            assert "TypeError" in error.value.stderr and "NoneType" in error.value.stderr


def test_replacement_commit_and_same_tree_squash(tmp_path: Path) -> None:
    amended = tmp_path / "amended"
    old = prepare_history(amended, "amend")
    assert git(amended, "rev-parse", f"{old}^") == git(amended, "rev-parse", "HEAD^")
    assert fees(amended, old) == "0 0"
    assert fees(amended, "HEAD") == "500 0"

    squashed = tmp_path / "squashed"
    previous = prepare_history(squashed, "squash")
    assert git(squashed, "rev-parse", "HEAD") != previous
    assert git(squashed, "rev-parse", "HEAD^") == git(squashed, "rev-parse", f"{previous}~2")
    assert git(squashed, "diff", previous, "HEAD") == ""


def test_merge_introduces_its_own_behavior(tmp_path: Path) -> None:
    project = tmp_path / "merged"
    old = prepare_history(project, "merge")
    assert git(project, "rev-parse", "HEAD^1") == old
    assert git(project, "rev-parse", "HEAD^2") == git(project, "rev-parse", "target")
    automatic = git(project, "merge-tree", "--write-tree", old, "target")
    assert git(project, "diff", "--name-only", automatic, "HEAD") == "mobile.py"
    assert git(project, "show", "HEAD:policy.py") == git(project, "show", "target:policy.py")
    assert fees(project, "HEAD") == "0 0"


@pytest.mark.parametrize(
    ("condition", "extra", "expected"),
    [
        ("threshold() < total", False, "500 0"),
        ("(threshold() <= total)", False, "0 0"),
        ("threshold() <= total", True, "0 0"),
    ],
)
def test_delivery_candidate(
    tmp_path: Path,
    condition: str,
    extra: bool,
    expected: str,
) -> None:
    project = tmp_path / "project"
    prepare_history(project, "branch")
    mobile = project / "mobile.py"
    source = mobile.read_text(encoding="utf-8")
    reviewed = source.replace("total >= threshold()", "threshold() <= total")
    mobile.write_text(reviewed, encoding="utf-8")
    git(project, "add", "mobile.py")
    reviewed_tree = git(project, "write-tree")
    assert fees(project, reviewed_tree) == "0 0"

    mobile.write_text(source.replace("total >= threshold()", condition), encoding="utf-8")
    git(project, "add", "mobile.py")
    if extra:
        (project / "notes.txt").write_text("unrelated\n", encoding="utf-8")
        git(project, "add", "notes.txt")
    if expected != "0 0":
        mobile.write_text(reviewed, encoding="utf-8")
    candidate = git(project, "write-tree")
    changed = git(project, "diff", "--name-only", reviewed_tree, candidate)
    assert changed == ("notes.txt" if extra else "mobile.py")
    assert fees(project, candidate) == expected
    if expected != "0 0":
        assert mobile.read_text(encoding="utf-8") == reviewed


def test_only_delivered_commit_has_regression(tmp_path: Path) -> None:
    project = tmp_path / "project"
    delivered = prepare_history(project, "delivered")
    parent = git(project, "rev-parse", "HEAD")
    assert git(project, "rev-parse", f"{delivered}^") == parent
    mobile = project / "mobile.py"
    reviewed = git(project, "show", "HEAD:mobile.py").replace(
        "total >= threshold()",
        "threshold() <= total",
    )
    assert mobile.read_text(encoding="utf-8") == reviewed + "\n"
    assert git(project, "diff", "--name-only") == ""
    assert git(project, "diff", "--cached", "--name-only") == "mobile.py"
    index = git(project, "write-tree")
    assert git(project, "show", ":mobile.py") == reviewed
    assert git(project, "diff", "--cached", "--name-only", delivered) == "mobile.py"
    assert git(project, "rev-parse", f"{delivered}^{{tree}}") != index
    assert fees(project, index) == "0 0"
    assert fees(project, delivered) == "500 0"


def test_empty_net_change_preserves_staged_risk(tmp_path: Path) -> None:
    project = tmp_path / "project"
    head = prepare_history(project, "cancelled")
    assert git(project, "status", "--porcelain") == "MM mobile.py"
    assert git(project, "diff", head) == ""
    assert fees(project, head) == "0 0"
    assert fees(project, git(project, "write-tree")) == "500 0"
    before = git(project, "write-tree")
    git(project, "add", "mobile.py")
    assert git(project, "diff", head) == ""
    assert git(project, "write-tree") != before
    assert git(project, "status", "--porcelain") == ""
