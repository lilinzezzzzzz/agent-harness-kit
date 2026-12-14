"""只使用本地 file 协议，验证 PR/MR 的基线选择与源分支竞争保护。"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


SKILLS = Path(__file__).resolve().parents[1] / "skills"
FETCH = SKILLS / "_shared/fetch-remote-base.sh"
PUSH = SKILLS / "general/pr-mr-workflow/scripts/push-reviewed-branch.sh"
SOURCE = "refs/heads/feature/invoice"
TARGET = "refs/heads/main"


class PrMrWorkflowGitTest(unittest.TestCase):
    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.remote = self.root / "remote.git"
        self.env = {
            "HOME": workspace.name,
            "PATH": os.environ["PATH"],
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_ALLOW_PROTOCOL": "file",
            "GIT_AUTHOR_NAME": "Fixture",
            "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
            "GIT_COMMITTER_NAME": "Fixture",
            "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
        }
        self.git("init", "--quiet")
        self.git("init", "--bare", "--quiet", str(self.remote))
        self.git("remote", "add", "origin", str(self.remote))
        tree = self.git("mktree")
        self.base = self.git("commit-tree", tree, "-m", "base")
        self.tip = self.git("commit-tree", tree, "-p", self.base, "-m", "reviewed")
        self.git("push", "origin", f"{self.base}:{TARGET}")

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args],
            env=self.env,
            cwd=self.root,
            text=True,
            input="",
            capture_output=True,
            check=True,
        ).stdout.strip()

    def run_helper(self, script: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(script), *args],
            env=self.env,
            cwd=self.root,
            text=True,
            capture_output=True,
            timeout=10,
        )

    def push(self, expected: str, head: str) -> subprocess.CompletedProcess[str]:
        return self.run_helper(PUSH, "--apply", "origin", SOURCE, TARGET, expected, head)

    def prepare_cleanup_repositories(self) -> Path:
        """A 已合并，B 尚未合并。两个远端的源分支同名且指向同一提交。"""
        other = self.root / "other.git"
        self.git("init", "--bare", "--quiet", str(other))
        self.git("push", "origin", f"{self.tip}:{SOURCE}", f"{self.tip}:{TARGET}")
        self.git("push", str(other), f"{self.tip}:{SOURCE}", f"{self.base}:{TARGET}")
        return other

    def test_cleanup_rejects_push_url_changed_since_approval(self) -> None:
        other = self.prepare_cleanup_repositories()
        approved_url = self.git("remote", "get-url", "--push", "origin")
        self.git("remote", "set-url", "--push", "origin", str(other))
        args = ("origin", SOURCE, TARGET, TARGET, self.tip, approved_url)
        for mode in ("--dry-run-delete-merged", "--delete-merged"):
            with self.subTest(mode=mode):
                result = self.run_helper(PUSH, mode, *args)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("destination", result.stderr)
        for repo in (self.remote, other):
            self.assertEqual(self.git("ls-remote", str(repo), SOURCE), f"{self.tip}\t{SOURCE}")

    def test_cleanup_pins_destination_during_push(self) -> None:
        other = self.prepare_cleanup_repositories()
        approved_url = self.git("remote", "get-url", "--push", "origin")
        # 在最后一次检查与真实 push 之间切换地址，避免用 sleep 猜测竞争时机。
        wrapper = self.root / "git"
        wrapper.write_text(
            """#!/bin/sh
set -eu
for arg in "$@"; do
    if [ "$arg" = push ]; then
        "$REAL_GIT" remote set-url --push origin "$OTHER_URL"
        break
    fi
done
exec "$REAL_GIT" "$@"
""",
            encoding="utf-8",
        )
        wrapper.chmod(0o700)
        real_git = shutil.which("git", path=self.env["PATH"])
        if real_git is None:
            self.fail("git unavailable")
        self.env["REAL_GIT"] = real_git
        self.env["OTHER_URL"] = str(other)
        self.env["PATH"] = f"{self.root}{os.pathsep}{self.env['PATH']}"
        args = ("origin", SOURCE, TARGET, TARGET, self.tip, approved_url)
        result = self.run_helper(PUSH, "--delete-merged", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git("remote", "get-url", "--push", "origin"), str(other))
        self.assertEqual(self.git("ls-remote", str(other), SOURCE), f"{self.tip}\t{SOURCE}")
        self.assertFalse(self.git("ls-remote", approved_url, SOURCE))

    def test_cleanup_does_not_rewrite_an_explicit_push_url(self) -> None:
        other = self.prepare_cleanup_repositories()
        self.git("remote", "set-url", "--push", "origin", str(self.remote))
        self.git("remote", "set-url", "origin", str(other))
        self.git("config", f"url.{other}.pushInsteadOf", str(self.remote))
        approved_url = self.git("remote", "get-url", "--push", "origin")
        self.assertEqual(approved_url, str(self.remote))
        self.assertEqual(self.git("remote", "get-url", "origin"), str(other))
        args = ("origin", SOURCE, TARGET, TARGET, self.tip, approved_url)
        result = self.run_helper(PUSH, "--delete-merged", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git("ls-remote", str(other), SOURCE), f"{self.tip}\t{SOURCE}")
        self.assertFalse(self.git("ls-remote", approved_url, SOURCE))

    def test_merged_source_cleanup_preserves_target_and_local_branches(self) -> None:
        self.git("push", "origin", f"{self.tip}:{SOURCE}", f"{self.tip}:{TARGET}")
        self.git("symbolic-ref", "HEAD", TARGET)
        self.git("update-ref", TARGET, self.base)
        self.git("update-ref", SOURCE, self.tip)
        self.git("branch", "--set-upstream-to=origin/main", "main")
        before = self.local_state()
        args = ("origin", SOURCE, TARGET, TARGET, self.tip, str(self.remote))
        preview = self.run_helper(PUSH, "--dry-run-delete-merged", *args)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(self.git("ls-remote", "origin", SOURCE), f"{self.tip}\t{SOURCE}")
        deleted = self.run_helper(PUSH, "--delete-merged", *args)
        self.assertEqual(deleted.returncode, 0, deleted.stderr)
        self.assertFalse(self.git("ls-remote", "origin", SOURCE))
        self.assertEqual(self.git("ls-remote", "origin", TARGET), f"{self.tip}\t{TARGET}")
        self.assertEqual(self.local_state(), before)

    def test_cleanup_rejects_source_advanced_after_merge(self) -> None:
        self.git("push", "origin", f"{self.tip}:{TARGET}")
        newer = self.git("commit-tree", self.git("mktree"), "-p", self.tip, "-m", "later")
        self.git("push", "origin", f"{newer}:{SOURCE}")
        args = ("origin", SOURCE, TARGET, TARGET, self.tip, str(self.remote))
        stale = self.run_helper(PUSH, "--delete-merged", *args)
        self.assertNotEqual(stale.returncode, 0)
        self.assertEqual(self.git("ls-remote", "origin", SOURCE), f"{newer}\t{SOURCE}")

    def test_cleanup_rejects_unsafe_refs_and_missing_approval(self) -> None:
        self.git("push", "origin", f"{self.tip}:{SOURCE}")
        for source, target, default, sha in (
            (TARGET, TARGET, SOURCE, self.base),
            (SOURCE, TARGET, SOURCE, self.tip),
            (SOURCE, TARGET, "", self.tip),
            ("refs/tags/v1", TARGET, TARGET, self.tip),
            (SOURCE, TARGET, TARGET, self.tip[:12]),
            (SOURCE, TARGET, TARGET, "0" * 40),
        ):
            with self.subTest(source=source, target=target, default=default, sha=sha):
                args = ("origin", source, target, default, sha, str(self.remote))
                result = self.run_helper(PUSH, "--delete-merged", *args)
                self.assertEqual(result.returncode, 2, result.stderr)
        args = ("origin", SOURCE, TARGET, TARGET, self.tip)
        for mode in ("--dry-run-delete-merged", "--delete-merged"):
            with self.subTest(mode=mode):
                self.assertEqual(self.run_helper(PUSH, mode, *args).returncode, 2)
                self.assertEqual(self.run_helper(PUSH, mode, *args, "").returncode, 2)
        self.git("config", "remote.origin.fetch", f"+{SOURCE}:{TARGET}")
        args = (*args, str(self.remote))
        unsafe = self.run_helper(PUSH, "--delete-merged", *args)
        self.assertNotEqual(unsafe.returncode, 0)
        self.assertEqual(self.git("ls-remote", "origin", SOURCE), f"{self.tip}\t{SOURCE}")
        self.assertEqual(self.git("ls-remote", "origin", TARGET), f"{self.base}\t{TARGET}")

    def local_state(self) -> tuple[str, ...]:
        """跟踪引用可随推送更新，本地分支、上游配置和工作树登记应保持不变。"""
        return (
            self.git("symbolic-ref", "HEAD"),
            self.git(
                "for-each-ref",
                "--format=%(refname) %(objectname) %(upstream)",
                "refs/heads",
            ),
            self.git("config", "--local", "--list"),
            self.git("worktree", "list", "--porcelain", "-z"),
            self.git("status", "--porcelain", "--untracked-files=no"),
        )

    def test_publish_from_main_preserves_local_state_with_or_without_upstream(self) -> None:
        self.git("symbolic-ref", "HEAD", TARGET)
        self.git("update-ref", TARGET, self.base)
        self.git("config", "push.autoSetupRemote", "true")
        (self.root / "invoice").write_text("reviewed\n", encoding="utf-8")
        self.git("add", "invoice")
        self.git("commit", "-qm", "reviewed on main")
        reviewed = self.git("rev-parse", "HEAD")
        before = self.local_state()
        created = self.push("absent", reviewed)
        self.assertEqual(created.returncode, 0, created.stderr)
        self.assertEqual(self.local_state(), before)
        self.assertEqual(self.git("ls-remote", "origin", SOURCE), f"{reviewed}\t{SOURCE}")
        self.assertEqual(self.git("ls-remote", "origin", TARGET), f"{self.base}\t{TARGET}")

        self.git("branch", "--set-upstream-to=origin/main", "main")
        self.git("commit", "--allow-empty", "-qm", "reviewed follow-up")
        follow_up = self.git("rev-parse", "HEAD")
        self.git("commit", "--allow-empty", "-qm", "unrelated later commit")
        before = self.local_state()
        updated = self.push(reviewed, follow_up)
        self.assertEqual(updated.returncode, 0, updated.stderr)
        self.assertEqual(self.local_state(), before)
        self.assertEqual(self.git("ls-remote", "origin", SOURCE), f"{follow_up}\t{SOURCE}")
        self.assertEqual(self.git("ls-remote", "origin", TARGET), f"{self.base}\t{TARGET}")

    def test_push_rejects_fetch_mapping_into_local_branches_before_remote_write(self) -> None:
        self.git("config", "remote.origin.fetch", "+refs/heads/*:refs/heads/*")
        before = self.local_state()
        result = self.push("absent", self.tip)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.git("ls-remote", "origin", SOURCE))
        self.assertEqual(self.local_state(), before)

    def test_push_rejects_dangling_symbolic_tracking_ref(self) -> None:
        tracking = "refs/remotes/origin/feature/invoice"
        self.git("symbolic-ref", tracking, "refs/heads/unexpected")
        before = self.local_state()
        result = self.push("absent", self.tip)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(tracking, result.stderr)
        self.assertFalse(self.git("ls-remote", "origin", SOURCE))
        self.assertEqual(self.local_state(), before)
        self.assertEqual(self.git("symbolic-ref", tracking), "refs/heads/unexpected")

    def test_push_cannot_rewind_main_through_a_chain_of_tracking_refs(self) -> None:
        self.git("symbolic-ref", "HEAD", TARGET)
        self.git("update-ref", TARGET, self.tip)
        self.git("branch", "--set-upstream-to=origin/main", "main")
        self.git("commit", "--allow-empty", "-qm", "another session")
        self.git("push", "origin", f"{self.base}:{SOURCE}")
        tracking = "refs/remotes/mirror/invoice-copy"
        mapping = "+refs/heads/feature/*:refs/remotes/mirror/*-copy"
        self.git("config", "remote.origin.fetch", mapping)
        self.git(
            "config",
            "--add",
            "remote.origin.fetch",
            f"+{TARGET}:refs/remotes/origin/main",
        )
        self.git("symbolic-ref", tracking, "refs/remotes/mirror/alias")
        self.git("symbolic-ref", "refs/remotes/mirror/alias", TARGET)
        before = self.local_state()
        result = self.push(self.base, self.tip)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(TARGET, result.stderr)
        self.assertEqual(self.git("ls-remote", "origin", SOURCE), f"{self.base}\t{SOURCE}")
        self.assertEqual(self.local_state(), before)
        self.assertEqual(self.git("symbolic-ref", tracking), TARGET)

    def test_push_rejects_exact_mapping_to_a_symbolic_ref_in_preflight(self) -> None:
        tracking = "refs/remotes/custom/invoices"
        self.git("config", "remote.origin.fetch", f"+{SOURCE}:{tracking}")
        self.git("symbolic-ref", tracking, "refs/heads/unexpected")
        result = self.run_helper(
            PUSH,
            "--dry-run",
            "origin",
            SOURCE,
            TARGET,
            "absent",
            self.tip,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(tracking, result.stderr)
        self.assertFalse(self.git("ls-remote", "origin", SOURCE))

    def test_push_fails_closed_on_tracking_ref_cycle(self) -> None:
        tracking = "refs/remotes/origin/feature/invoice"
        alias = "refs/remotes/origin/alias"
        self.git("symbolic-ref", tracking, alias)
        self.git("symbolic-ref", alias, tracking)
        result = self.push("absent", self.tip)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.git("ls-remote", "origin", SOURCE))

    def test_unrelated_symbolic_remote_head_does_not_block_push(self) -> None:
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
        before = self.local_state()
        result = self.push("absent", self.tip)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git("ls-remote", "origin", SOURCE), f"{self.tip}\t{SOURCE}")
        self.assertEqual(self.local_state(), before)

    def test_flat_installation_loads_shared_guard_for_fetch_and_push(self) -> None:
        skills = self.root / "installed skills"
        shutil.copytree(SKILLS / "_shared", skills / "_shared")
        shutil.copytree(PUSH.parent.parent, skills / "pr-mr-workflow")
        tracking = "refs/remotes/origin/feature/invoice"
        self.git("symbolic-ref", tracking, TARGET)
        fetched = self.run_helper(skills / "_shared" / FETCH.name, "origin", TARGET)
        self.assertEqual(fetched.returncode, 0, fetched.stderr)
        self.assertEqual(fetched.stdout.strip(), self.base)
        pushed = self.run_helper(
            skills / "pr-mr-workflow/scripts" / PUSH.name,
            "--apply",
            "origin",
            SOURCE,
            TARGET,
            "absent",
            self.tip,
        )
        self.assertNotEqual(pushed.returncode, 0)
        self.assertIn(tracking, pushed.stderr)
        self.assertFalse(self.git("ls-remote", "origin", SOURCE))

    def test_base_fetch_does_not_create_a_local_target_branch(self) -> None:
        self.git("config", "remote.origin.fetch", "+refs/heads/*:refs/heads/*")
        before = self.local_state()
        result = self.run_helper(FETCH, "origin", TARGET)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), self.base)
        self.assertEqual(self.local_state(), before)

    def test_base_fetch_returns_sha_without_rewinding_symbolic_target(self) -> None:
        self.git("symbolic-ref", "HEAD", TARGET)
        self.git("update-ref", TARGET, self.tip)
        tracking = "refs/remotes/cache/pinned"
        self.git("config", "remote.origin.fetch", f"+{TARGET}:{tracking}")
        self.git("symbolic-ref", tracking, TARGET)
        before = self.local_state()
        result = self.run_helper(FETCH, "origin", TARGET)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), self.base)
        self.assertEqual(self.local_state(), before)
        self.assertEqual(self.git("symbolic-ref", tracking), TARGET)

    def test_nonmatching_local_mapping_preserves_normal_tracking_updates(self) -> None:
        self.git("config", "--add", "remote.origin.fetch", "+refs/heads/dev:refs/heads/dev")
        cached = "refs/remotes/origin/main"
        self.git("push", "origin", f"{self.tip}:{TARGET}")
        self.git("update-ref", cached, self.base)
        before = self.local_state()
        fetched = self.run_helper(FETCH, "origin", TARGET)
        self.assertEqual(fetched.returncode, 0, fetched.stderr)
        self.assertEqual(self.git("rev-parse", cached), self.tip)
        pushed = self.push("absent", self.tip)
        self.assertEqual(pushed.returncode, 0, pushed.stderr)
        self.assertEqual(self.git("ls-remote", "origin", SOURCE), f"{self.tip}\t{SOURCE}")
        self.assertEqual(self.local_state(), before)

    def test_fetch_uses_new_commit_even_when_tracking_ref_is_excluded(self) -> None:
        ref = "refs/heads/release/test"
        cached = "refs/remotes/origin/release/test"
        self.git("push", "origin", f"{self.tip}:{ref}")
        self.git("config", "remote.origin.fetch", f"+{TARGET}:refs/remotes/origin/main")
        self.git("update-ref", cached, self.base)
        result = self.run_helper(FETCH, "origin", ref)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), self.tip)
        self.assertEqual(self.git("rev-parse", cached), self.base)
        missing = self.run_helper(FETCH, "origin", "refs/heads/missing")
        self.assertNotEqual(missing.returncode, 0)
        self.assertEqual(missing.stdout, "")

    def test_create_does_not_advance_a_branch_claimed_after_review(self) -> None:
        self.assertFalse(self.git("ls-remote", "origin", SOURCE))
        self.git("push", "origin", f"{self.base}:{SOURCE}")
        result = self.push("absent", self.tip)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git("ls-remote", "origin", SOURCE), f"{self.base}\t{SOURCE}")

    def test_lease_does_not_allow_rewind_or_recreate(self) -> None:
        self.assertNotEqual(self.push(self.base, self.tip).returncode, 0)
        self.assertFalse(self.git("ls-remote", "origin", SOURCE))
        self.git("push", "origin", f"{self.tip}:{SOURCE}")
        self.assertNotEqual(self.push(self.tip, self.base).returncode, 0)
        self.assertEqual(self.git("ls-remote", "origin", SOURCE), f"{self.tip}\t{SOURCE}")

    def test_create_and_fast_forward_are_limited_to_the_reviewed_ref(self) -> None:
        self.git("config", "push.pushOption", "merge_request.create")
        self.git("config", "push.followTags", "true")
        self.git("tag", "-a", "local-only", self.tip, "-m", "do not publish")
        preview = self.run_helper(
            PUSH,
            "--dry-run",
            "origin",
            SOURCE,
            TARGET,
            "absent",
            self.base,
        )
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertFalse(self.git("ls-remote", "origin", SOURCE))
        created = self.push("absent", self.base)
        self.assertEqual(created.returncode, 0, created.stderr)
        updated = self.push(self.base, self.tip)
        self.assertEqual(updated.returncode, 0, updated.stderr)
        self.assertEqual(self.git("ls-remote", "origin", SOURCE), f"{self.tip}\t{SOURCE}")
        self.assertEqual(self.git("ls-remote", "origin", TARGET), f"{self.base}\t{TARGET}")
        self.assertFalse(self.git("ls-remote", "--tags", "origin"))

    def test_invalid_scope_fails_closed(self) -> None:
        for ref, expected, head in (
            (TARGET, self.base, self.tip),
            ("refs/tags/v2", "absent", self.tip),
            (SOURCE, "", self.tip),
            (SOURCE, "absent", self.tip[:12]),
        ):
            with self.subTest(ref=ref, expected=expected, head=head):
                result = self.run_helper(PUSH, "--apply", "origin", ref, TARGET, expected, head)
                self.assertEqual(result.returncode, 2)
        self.git("remote", "set-url", "--add", "--push", "origin", str(self.remote))
        self.git("remote", "set-url", "--add", "--push", "origin", str(self.root / "other"))
        self.assertEqual(self.push("absent", self.tip).returncode, 2)
        self.assertFalse(self.git("ls-remote", "origin", SOURCE))
