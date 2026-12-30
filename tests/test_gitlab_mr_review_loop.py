"""只用临时本地仓库验证 MR 审查副本，不连接 GitLab。"""

import os
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/general/gitlab-mr-review-loop"
SNAPSHOT = SKILL / "scripts/prepare-review.sh"


def test_review_skill_is_listed_and_links_to_snapshot() -> None:
    for index in (ROOT / "README.md", ROOT / "skills/README.md"):
        link = (SKILL / "SKILL.md").relative_to(index.parent)
        assert f"[{SKILL.name}]({link})" in index.read_text(encoding="utf-8")
    reference = SKILL / "references/review-and-report.md"
    script_link = os.path.relpath(SNAPSHOT, reference.parent)
    assert f"({script_link})" in reference.read_text(encoding="utf-8")


class ReviewRepository:
    def __init__(self, root: Path) -> None:
        self.repo = root / "source repo"
        self.repo.mkdir()
        self.review = root / "review copy"
        self.env = {
            "HOME": str(root),
            "PATH": os.environ["PATH"],
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_ALLOW_PROTOCOL": "file",
            "GIT_AUTHOR_NAME": "Fixture",
            "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
            "GIT_COMMITTER_NAME": "Fixture",
            "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
        }
        self.git("init", "-q")

    def git(self, *args: str, cwd: Path | None = None, stdin: str = "") -> str:
        return subprocess.run(
            ["git", *args],
            cwd=cwd or self.repo,
            env=self.env,
            input=stdin,
            capture_output=True,
            text=True,
            check=True,
            timeout=15,
        ).stdout.strip()

    def prepare(self, head: str, target: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(SNAPSHOT), head, target, str(self.review)],
            cwd=self.repo,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=15,
        )

    def run_example(
        self,
        head: str,
        target: str,
        checks: str,
        *,
        extra_env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        reference = (SKILL / "references/review-and-report.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```bash\n(.*?)\n```", reference, re.DOTALL)
        (example,) = (block for block in blocks if SNAPSHOT.name in block)
        # 只重定向临时目录位置，实际运行文档中的调用方及准备脚本。
        scratch = self.repo.parent / "scratch"
        scratch.mkdir(exist_ok=True)
        harness = 'mktemp() { command mktemp -d "$HOME/scratch/agent-task.XXXXXX"; }'
        result = subprocess.run(
            ["bash", "-c", "\n".join((harness, checks, example))],
            cwd=self.repo,
            env={
                **self.env,
                **(extra_env or {}),
                "skill_dir": str(SKILL),
                "head_sha": head,
                "target_sha": target,
            },
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert not list(scratch.iterdir())
        return result


def test_review_example_isolates_git_and_cleans_up(tmp_path: Path) -> None:
    fixture = ReviewRepository(tmp_path)
    fixture.git("commit", "--allow-empty", "-qm", "source")
    head = fixture.git("rev-parse", "HEAD")
    (fixture.repo / "local-only").touch()
    fixture.git("add", "local-only")
    fixture.git("commit", "-qm", "local checkout")
    checks = """
    verify_review() {
        git rev-parse HEAD || return 1
        git --no-optional-locks status --porcelain || return 1
        return "$check_status"
    }
    verify_combination() { git --no-optional-locks status --porcelain; }
    """
    # Git 钩子等调用方可能把后续验证命令固定到原仓库。
    source_env = {
        "GIT_DIR": str(fixture.repo / ".git"),
        "GIT_WORK_TREE": str(fixture.repo),
        "GIT_INDEX_FILE": str(fixture.repo / ".git/index"),
    }
    for target, check_status, expected, git_env in (
        ("0" * 40, 0, 1, {}),
        (head, 17, 17, {}),
        (head, 0, 0, {}),
        (head, 0, 0, source_env),
    ):
        result = fixture.run_example(
            head,
            target,
            checks,
            extra_env={**git_env, "check_status": str(check_status)},
        )
        assert result.returncode == expected, result.stderr
        assert result.stdout.strip() == (head if target == head else "")
        if target == head:
            assert "merge_prepare=0 combined=0" in result.stderr


def test_conflict_and_simulation_error_leave_source_checks_runnable(tmp_path: Path) -> None:
    fixture = ReviewRepository(tmp_path)
    git = fixture.git
    item = fixture.repo / "value"
    item.write_text("base\n")
    git("add", "value")
    git("commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    item.write_text("source\n")
    git("commit", "-qam", "source")
    head = git("rev-parse", "HEAD")
    item.write_text("target\n")
    git("add", "value")
    tree = git("write-tree")
    conflict = git("commit-tree", tree, "-p", base, "-m", "conflict")
    unrelated = git("commit-tree", tree, "-m", "no common ancestor")
    checks = """
    verify_review() { cat value; }
    verify_combination() { echo unexpected; }
    """
    for target, expected in ((conflict, 3), (unrelated, 2)):
        result = fixture.run_example(head, target, checks)
        assert result.returncode == expected, result.stderr
        assert result.stdout.strip() == "source"
        assert f"merge_prepare={expected} combined=skipped" in result.stderr
    # 组合测试本身也可能返回 3，不能被当成准备阶段发现的冲突。
    failed_check = fixture.run_example(
        head,
        base,
        "verify_review() { :; }\nverify_combination() { return 3; }",
    )
    assert failed_check.returncode == 3
    assert "merge_prepare=0 combined=3" in failed_check.stderr
    assert git("rev-parse", "HEAD") == head
    assert git("write-tree") == tree
    assert item.read_text() == "target\n"


def test_case_collisions_cannot_silently_drop_a_file(tmp_path: Path) -> None:
    fixture = ReviewRepository(tmp_path)
    probe = tmp_path / "probe"
    probe.touch()
    # 相同内容时，两个索引项可同时匹配同一个文件，单看 diff 检不出遗漏。
    blob = fixture.git("hash-object", "-w", "--stdin", stdin="exit 0\n")
    entries = "".join(f"100644 blob {blob}\t{name}\n" for name in ("Spec.sh", "spec.sh"))
    tree = fixture.git("mktree", stdin=entries)
    head = fixture.git("commit-tree", tree, "-m", "two paths")
    result = fixture.prepare(head, head)
    if (tmp_path / "PROBE").exists():
        assert result.returncode != 0
        assert "incomplete checkout" in result.stderr
    else:
        assert result.returncode == 0, result.stderr
        assert not (fixture.review / "Spec.sh").samefile(fixture.review / "spec.sh")


def test_isolated_review_of_two_pinned_commits(tmp_path: Path) -> None:
    fixture = ReviewRepository(tmp_path)
    repo, review = fixture.repo, fixture.review
    git = fixture.git
    (repo / ".gitattributes").write_text("tests export-ignore\nversion export-subst\n")
    (repo / "version").write_text("$Format:%H$\n")
    (repo / "tests").mkdir()
    (repo / "tests/check.sh").write_text("exit 1\n")
    (repo / "lib.sh").write_text("old_api() { echo OK; }\n")
    (repo / "client.sh").write_text("echo OK\n")
    git("add", ".")
    git("commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    # MR 的发布头可能只存在于对象库，不受本地分支引用。
    git("checkout", "-q", "--detach", base)
    (repo / "lib.sh").write_text("new_api() { echo OK; }\n")
    git("commit", "-qam", "MR removes old_api")
    head = git("rev-parse", "HEAD")
    git("checkout", "-q", "--detach", base)
    (repo / "client.sh").write_text("old_api\n")
    git("commit", "-qam", "target starts using old_api")
    target = git("rev-parse", "HEAD")
    (repo / "client.sh").write_text("uncommitted\n")
    (repo / "local-only").touch()
    before = git("status", "--porcelain")
    worktrees = git("worktree", "list", "--porcelain")

    assert fixture.prepare("HEAD", target).returncode != 0
    assert fixture.prepare(head, "main").returncode != 0
    assert not review.exists()
    result = fixture.prepare(head, target)
    assert result.returncode == 0, result.stderr
    assert git("rev-parse", "HEAD", cwd=review) == head
    assert git("status", "--porcelain", cwd=review) == ""
    assert (review / "tests/check.sh").read_text() == "exit 1\n"
    assert (review / "version").read_text() == "$Format:%H$\n"
    assert not (review / "local-only").exists()

    # 两个端点各自可运行，目标推进后无文本冲突，组合结果却缺少函数。
    original = git("merge-tree", "--write-tree", base, head, cwd=review)
    combined = git("merge-tree", "--write-tree", target, head, cwd=review)
    for revision in (head, target, original, combined):
        library = git("show", f"{revision}:lib.sh", cwd=review)
        client = git("show", f"{revision}:client.sh", cwd=review)
        run = subprocess.run(
            ["sh", "-c", f"{library}\n{client}"],
            cwd=review,
            env=fixture.env,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if revision == combined:
            assert run.returncode != 0 and "old_api" in run.stderr
        else:
            assert run.returncode == 0 and run.stdout == "OK\n"

    # 在真正的工作目录运行同一客户端，避免只检验 git show 解析出的内容。
    checks = """
    verify_review() {
        touch source-artifact
        sh -c '. ./lib.sh; . ./client.sh'
    }
    verify_combination() {
        test ! -e source-artifact || return 10
        git rev-parse 'HEAD^{tree}'
        sh -c '. ./lib.sh; . ./client.sh'
    }
    """
    valid = fixture.run_example(head, base, checks)
    assert valid.returncode == 0, valid.stderr
    assert valid.stdout.splitlines() == ["OK", original, "OK"]
    broken = fixture.run_example(head, target, checks)
    assert broken.returncode != 0 and "old_api" in broken.stderr
    assert broken.stdout.splitlines() == ["OK", combined]

    (review / "client.sh").write_text("review only\n")
    assert fixture.prepare(target, head).returncode != 0
    assert (review / "client.sh").read_text() == "review only\n"
    assert git("status", "--porcelain") == before
    assert git("rev-parse", "HEAD") == target
    assert git("worktree", "list", "--porcelain") == worktrees
    assert (repo / "client.sh").read_text() == "uncommitted\n"
