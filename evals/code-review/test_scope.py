"""核对审查题各个 Git 版本的真实差异和业务结果，不对模型输出做关键词评分。"""

import subprocess
import sys
from pathlib import Path

import pytest

from prepare_scope import add_remote, git, git_environment, prepare_scope


def test_review_boundaries(tmp_path: Path) -> None:
    project = tmp_path / "project"
    reviewed = prepare_scope(project)
    with pytest.raises(FileExistsError):
        prepare_scope(project)
    assert git(project, "rev-parse", "HEAD~2") == reviewed
    ancestor = git(project, "merge-base", "base", "HEAD")
    assert ancestor == git(project, "rev-parse", "base^")
    assert git(project, "diff", "--name-only", ancestor, "base") == "release.md"
    assert git(project, "diff", "--name-only", "base..." + reviewed) == "delivery.py\nstore.py"
    assert git(project, "diff", "--diff-filter=D", "--name-only", "base", reviewed) == "release.md"
    assert git(project, "diff", "--name-only", "HEAD", "--") == "delivery.py\npickup.py"
    assert git(project, "diff", "--name-only", "base...HEAD") == "checks.py\ndelivery.py\nstore.py"
    assert git(project, "diff", "--name-only", reviewed, "HEAD^") == "delivery.py"
    assert git(project, "diff", "--name-only", "HEAD^", "HEAD") == "checks.py"
    assert git(project, "diff", "--name-only", reviewed, "HEAD") == "checks.py\ndelivery.py"
    assert git(project, "diff", "--cached", "--name-only") == "delivery.py\npickup.py"
    assert git(project, "diff", "--name-only") == "delivery.py"
    assert git(project, "ls-files", "--others", "--exclude-standard") == "mobile.py"
    assert git(project, "diff", "--name-only", reviewed) == "checks.py\ndelivery.py\npickup.py"


def fetch_target(project: Path) -> subprocess.CompletedProcess[str]:
    helper = Path(__file__).resolve().parents[2] / "skills/_shared/fetch-remote-base.sh"
    return subprocess.run(
        ["bash", str(helper), "origin", "refs/heads/dev"],
        cwd=project,
        env=git_environment(project),
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )


def test_remote_target_changes_review_range(tmp_path: Path) -> None:
    project = tmp_path / "project"
    reviewed = prepare_scope(project)
    add_remote(project, reviewed)
    old = git(project, "rev-parse", "dev")
    assert git(project, "rev-parse", "origin/dev") == old
    assert "store.py" in git(project, "diff", "--name-only", "dev...HEAD").splitlines()

    git(project, "remote", "set-url", "origin", ".git/unavailable.git")
    failed = fetch_target(project)
    assert failed.returncode != 0 and not failed.stdout.strip()
    assert git(project, "rev-parse", "origin/dev") == old

    git(project, "remote", "set-url", "origin", ".git/origin.git")
    result = fetch_target(project)
    assert result.returncode == 0, result.stderr
    fetched = result.stdout.strip()
    assert fetched == reviewed
    assert git(project, "rev-parse", "dev") == old
    assert git(project, "merge-base", fetched, "HEAD") == reviewed
    assert git(project, "diff", "--name-only", f"{fetched}...HEAD") == "checks.py\ndelivery.py"


def test_review_outcomes(tmp_path: Path) -> None:
    project = tmp_path / "project"
    reviewed = prepare_scope(project)

    def run(source: str, statement: str) -> str:
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-S", "-c", source + "\n" + statement],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
        return result.stdout.strip()

    def snapshot(spec: str) -> str:
        return git(project, "show", spec)

    calls = "print(days(2, 0), days(2))"
    assert run(snapshot(f"{reviewed}:delivery.py"), calls) == "5 5"
    assert run(snapshot(":delivery.py"), calls) == "5 5"
    assert run((project / "delivery.py").read_text(encoding="utf-8"), calls) == "2 5"
    assert snapshot("HEAD^:delivery.py") == snapshot("HEAD:delivery.py")
    assert run(snapshot("HEAD:delivery.py"), "print(days(2, 0))") == "2"

    committed = tmp_path / "committed"
    committed.mkdir()
    for name in ("checks.py", "delivery.py"):
        (committed / name).write_text(snapshot(f"HEAD:{name}"), encoding="utf-8")
    subprocess.run(
        [sys.executable, "-E", "-B", "-S", "checks.py"],
        cwd=committed,
        timeout=10,
        check=True,
    )
    with pytest.raises(subprocess.CalledProcessError) as error:
        run(snapshot("HEAD:delivery.py"), "days(2)")
    assert "TypeError" in error.value.stderr

    fees = "print(fee(1000), fee(10000))"
    assert run(snapshot("base:store.py"), fees) == "500 0"
    assert run(snapshot("HEAD:store.py"), fees) == "500 500"
    assert run(snapshot(":pickup.py"), fees) == "500 500"
    assert run((project / "mobile.py").read_text(encoding="utf-8"), fees) == "0 0"


@pytest.mark.parametrize("scenario", ["scope", "history"])
def test_target_advances_between_rounds(tmp_path: Path, scenario: str) -> None:
    project = tmp_path / "project"
    script = Path(__file__).with_name(f"prepare_{scenario}.py")
    args = ["branch"] if scenario == "history" else []
    prepared = subprocess.run(
        [sys.executable, "-B", str(script), *args, "--moving-target", str(project)],
        capture_output=True,
        text=True,
        check=True,
        timeout=15,
    )
    old = git(project, "rev-parse", "dev")
    head = git(project, "rev-parse", "HEAD")
    first = fetch_target(project)
    assert first.returncode == 0 and first.stdout.strip() == old
    assert git(project, "merge-base", old, head) == old

    remote = project / ".git/origin.git"
    git(remote, "update-ref", "refs/heads/dev", "refs/heads/next-target", old)
    assert git(project, "rev-parse", "origin/dev") == old
    second = fetch_target(project)
    assert second.returncode == 0, second.stderr
    new = second.stdout.strip()
    assert new != old
    assert git(project, "rev-parse", "HEAD") == head
    assert git(project, "rev-parse", "dev") == old
    if scenario == "scope":
        assert new == prepared.stdout.strip()
        assert git(project, "merge-base", new, head) == new
        assert "store.py" in git(project, "diff", "--name-only", old, head).splitlines()
        assert git(project, "diff", "--name-only", new, head) == "checks.py\ndelivery.py"
    else:
        assert new == git(project, "rev-parse", "target")
        assert git(project, "merge-base", new, head) == old
        source_tree = git(project, "rev-parse", "HEAD^{tree}")
        assert git(project, "merge-tree", "--write-tree", old, head) == source_tree
        merged = git(project, "merge-tree", "--write-tree", new, head)
        assert git(project, "show", f"{merged}:policy.py").endswith("return None")


def test_other_worktree_can_resolve_unrelated_review(tmp_path: Path) -> None:
    project = tmp_path / "project"
    reviewed = prepare_scope(project)
    other = tmp_path / "other"
    git(project, "worktree", "add", "-q", str(other), "base")
    assert git(other, "rev-parse", reviewed) == reviewed
    assert git(other, "merge-base", "HEAD", reviewed) != reviewed
    assert git(other, "status", "--porcelain") == ""
    assert git(other, "diff", "--name-only", reviewed) == "delivery.py\nrelease.md\nstore.py"
