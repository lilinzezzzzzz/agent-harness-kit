"""仅在一次性本地裸仓库中验证授权快照与删除条件。"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/general/cleanup-worktree/scripts/delete-remote-branch.sh"
REF = "refs/heads/task/example"


class RemoteBranchDeletionTest(unittest.TestCase):
    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.env = {
            "HOME": workspace.name,
            "PATH": os.environ["PATH"],
            "GIT_ALLOW_PROTOCOL": "file",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Fixture",
            "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
            "GIT_COMMITTER_NAME": "Fixture",
            "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
        }
        self.git("init", "--bare", "--quiet")
        self.git("remote", "add", "origin", str(self.root))
        tree = self.git("mktree")
        self.approved = self.git("commit-tree", tree, "-m", "approved")
        self.new = self.git("commit-tree", tree, "-p", self.approved, "-m", "new")
        self.git("update-ref", REF, self.approved)

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args],
            cwd=self.root,
            env=self.env,
            input="",
            text=True,
            capture_output=True,
            check=True,
        ).stdout.strip()

    def delete(self, mode: str, ref: str, sha: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(SCRIPT), mode, "origin", ref, sha],
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_approved_snapshot_only(self) -> None:
        preview = self.delete("--dry-run", REF, self.approved)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(self.git("rev-parse", REF), self.approved)
        self.git("update-ref", REF, self.new)
        stale = self.delete("--apply", REF, self.approved)
        self.assertNotEqual(stale.returncode, 0)
        self.assertEqual(self.git("rev-parse", REF), self.new)
        confirmed = self.delete("--apply", REF, self.new)
        self.assertEqual(confirmed.returncode, 0, confirmed.stderr)
        self.assertEqual(self.git("for-each-ref", REF), "")

    def test_invalid_scope_or_missing_snapshot_never_deletes(self) -> None:
        for mode, ref, sha in (
            ("--unknown", REF, self.approved),
            ("--apply", "refs/tags/example", self.approved),
            ("--apply", REF, ""),
            ("--apply", REF, self.approved[:12]),
            ("--apply", REF, "0" * 40),
        ):
            with self.subTest(mode=mode, ref=ref, sha=sha):
                self.assertEqual(self.delete(mode, ref, sha).returncode, 2)
                self.assertEqual(self.git("rev-parse", REF), self.approved)
        self.git("remote", "set-url", "--add", "--push", "origin", str(self.root))
        self.git("remote", "set-url", "--add", "--push", "origin", str(self.root / "other"))
        self.assertEqual(self.delete("--apply", REF, self.approved).returncode, 2)
        self.assertEqual(self.git("rev-parse", REF), self.approved)
