from __future__ import annotations

import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (
    ROOT
    / "skills"
    / "general"
    / "create-worktree"
    / "scripts"
    / "create-worktree.sh"
)


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", "-C", str(cwd), *args],
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise AssertionError(
            f"git {' '.join(args)} failed in {cwd}: {result.stderr}"
        )
    return result


def _init_repo(path: Path, branch: str = "main") -> None:
    path.mkdir(parents=True, exist_ok=True)
    _git(path, "init", "-b", branch)
    _git(path, "config", "user.name", "Test User")
    _git(path, "config", "user.email", "test@example.com")
    (path / "README.md").write_text("initial\n", encoding="utf-8")
    _git(path, "add", "README.md")
    _git(path, "commit", "-m", "initial commit")


def _commit_file(repo: Path, name: str, content: str, message: str) -> str:
    (repo / name).write_text(content, encoding="utf-8")
    _git(repo, "add", name)
    _git(repo, "commit", "-m", message)
    return _git(repo, "rev-parse", "HEAD").stdout.strip()


def _run_script(
    cwd: Path,
    *args: str,
    env_overrides: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    if env_overrides:
        env.update(env_overrides)
    return subprocess.run(
        ["bash", str(SCRIPT), *args],
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
        env=env,
        timeout=15,
    )


class CreateWorktreeScriptTest(unittest.TestCase):
    def test_list_bases_orders_main_and_master_first_and_excludes_remote_only(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            remote = base / "origin.git"
            remote.mkdir()
            _git(remote, "init", "--bare")

            repo = base / "demo-project"
            _init_repo(repo, branch="main")
            _git(repo, "remote", "add", "origin", str(remote))
            _git(repo, "push", "-u", "origin", "main")
            _git(repo, "branch", "z-branch")
            _git(repo, "branch", "a-branch")
            _git(repo, "branch", "master")
            _git(repo, "push", "origin", "main:refs/heads/remote-only")
            _git(repo, "fetch", "origin")

            result = _run_script(repo, "--list-bases")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                result.stdout.splitlines(),
                ["main", "master", "a-branch", "z-branch"],
            )

    def test_creates_worktree_with_flattened_path_and_skips_missing_init(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "my-repo"
            worktree_base = base / "worktrees"
            _init_repo(repo, branch="main")

            result = _run_script(
                repo,
                "--branch",
                "feature/ws-2280/dedup",
                "--base-dir",
                str(worktree_base),
            )
            self.assertEqual(result.returncode, 0, result.stderr)

            expected_target = worktree_base / "my-repo" / "feature-ws-2280-dedup"
            self.assertTrue(expected_target.is_dir())
            self.assertEqual(
                _git(expected_target, "branch", "--show-current").stdout.strip(),
                "feature/ws-2280/dedup",
            )
            self.assertIn("skipped（未找到", result.stdout)
            self.assertIn(str(expected_target), result.stdout)

    def test_aligns_behind_local_base_to_latest_remote_without_touching_primary(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            remote = base / "origin.git"
            remote.mkdir()
            _git(remote, "init", "--bare")

            repo = base / "demo"
            _init_repo(repo, branch="main")
            _git(repo, "remote", "add", "origin", str(remote))
            _git(repo, "push", "-u", "origin", "main")
            local_main_sha = _git(repo, "rev-parse", "main").stdout.strip()

            # Advance origin/main from a separate clone so primary stays behind.
            pusher = base / "pusher"
            _git(base, "clone", "-b", "main", str(remote), str(pusher))
            _git(pusher, "config", "user.name", "Other User")
            _git(pusher, "config", "user.email", "other@example.com")
            remote_head_sha = _commit_file(
                pusher, "remote.txt", "from remote\n", "remote update"
            )
            _git(pusher, "push", "origin", "main")

            worktree_base = base / "worktrees"
            result = _run_script(
                repo,
                "--branch",
                "feature/from-remote",
                "--base-dir",
                str(worktree_base),
            )
            self.assertEqual(result.returncode, 0, result.stderr)

            target = worktree_base / "demo" / "feature-from-remote"
            self.assertEqual(
                _git(target, "rev-parse", "HEAD").stdout.strip(),
                remote_head_sha,
            )
            # Primary worktree main must remain untouched.
            self.assertEqual(
                _git(repo, "rev-parse", "main").stdout.strip(),
                local_main_sha,
            )
            self.assertIn("自动对齐远端最新", result.stdout)

    def test_aborts_with_exit_3_when_local_base_is_ahead_and_supports_explicit_choice(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            remote = base / "origin.git"
            remote.mkdir()
            _git(remote, "init", "--bare")

            repo = base / "demo"
            _init_repo(repo, branch="main")
            _git(repo, "remote", "add", "origin", str(remote))
            _git(repo, "push", "-u", "origin", "main")
            remote_sha = _git(repo, "rev-parse", "main").stdout.strip()
            local_ahead_sha = _commit_file(
                repo, "local.txt", "local only\n", "local ahead commit"
            )

            worktree_base = base / "worktrees"
            aborted = _run_script(
                repo,
                "--branch",
                "feature/blocked",
                "--base-dir",
                str(worktree_base),
            )
            self.assertEqual(aborted.returncode, 3, aborted.stderr)
            self.assertIn("--base main --no-fetch", aborted.stderr)
            self.assertIn("--base origin/main", aborted.stderr)
            self.assertFalse((worktree_base / "demo" / "feature-blocked").exists())

            # Explicit local choice with --no-fetch.
            local_res = _run_script(
                repo,
                "--branch",
                "feature/use-local",
                "--base",
                "main",
                "--no-fetch",
                "--base-dir",
                str(worktree_base),
            )
            self.assertEqual(local_res.returncode, 0, local_res.stderr)
            self.assertEqual(
                _git(
                    worktree_base / "demo" / "feature-use-local", "rev-parse", "HEAD"
                ).stdout.strip(),
                local_ahead_sha,
            )

            # Explicit remote choice with --base origin/main.
            remote_res = _run_script(
                repo,
                "--branch",
                "feature/use-remote",
                "--base",
                "origin/main",
                "--base-dir",
                str(worktree_base),
            )
            self.assertEqual(remote_res.returncode, 0, remote_res.stderr)
            self.assertEqual(
                _git(
                    worktree_base / "demo" / "feature-use-remote", "rev-parse", "HEAD"
                ).stdout.strip(),
                remote_sha,
            )

    def test_runs_init_hook_with_env_vars_args_and_dry_run_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "demo"
            worktree_base = base / "worktrees"
            record_file = base / "init-record.json"
            _init_repo(repo, branch="main")

            init_script = worktree_base / "demo" / "init.sh"
            init_script.parent.mkdir(parents=True, exist_ok=True)
            init_script.write_text(
                """#!/usr/bin/env bash
set -euo pipefail
python3 - "$RECORD_FILE" "$@" <<'PY'
import json, os, sys
record_path = sys.argv[1]
payload = {
    "WORKTREE_PATH": os.environ.get("WORKTREE_PATH"),
    "SOURCE_WORKTREE": os.environ.get("SOURCE_WORKTREE"),
    "WORKTREE_PROJECT": os.environ.get("WORKTREE_PROJECT"),
    "WORKTREE_BRANCH": os.environ.get("WORKTREE_BRANCH"),
    "WORKTREE_DRY_RUN": os.environ.get("WORKTREE_DRY_RUN"),
    "args": sys.argv[2:],
}
with open(record_path, "w", encoding="utf-8") as fh:
    json.dump(payload, fh)
PY
""",
                encoding="utf-8",
            )
            init_script.chmod(init_script.stat().st_mode | stat.S_IXUSR)

            # 1. Dry-run invokes init.sh with WORKTREE_DRY_RUN=1 and creates nothing.
            dry = _run_script(
                repo,
                "--branch",
                "bugfix/hook-test",
                "--base-dir",
                str(worktree_base),
                "--dry-run",
                "--",
                "--with-playwright",
                "--opt=1",
                env_overrides={"RECORD_FILE": str(record_file)},
            )
            self.assertEqual(dry.returncode, 0, dry.stderr)
            target = worktree_base / "demo" / "bugfix-hook-test"
            self.assertFalse(target.exists())
            dry_payload = json.loads(record_file.read_text(encoding="utf-8"))
            self.assertEqual(dry_payload["WORKTREE_DRY_RUN"], "1")
            self.assertEqual(dry_payload["WORKTREE_PROJECT"], "demo")
            self.assertEqual(dry_payload["WORKTREE_BRANCH"], "bugfix/hook-test")
            self.assertEqual(dry_payload["args"], ["--with-playwright", "--opt=1"])
            self.assertEqual(
                os.path.realpath(dry_payload["SOURCE_WORKTREE"]),
                os.path.realpath(repo),
            )
            self.assertEqual(
                os.path.realpath(dry_payload["WORKTREE_PATH"]),
                os.path.realpath(target),
            )

            # 2. Real run invokes init.sh with WORKTREE_DRY_RUN=0 and creates worktree.
            real = _run_script(
                repo,
                "--branch",
                "bugfix/hook-test",
                "--base-dir",
                str(worktree_base),
                "--",
                "--with-playwright",
                env_overrides={"RECORD_FILE": str(record_file)},
            )
            self.assertEqual(real.returncode, 0, real.stderr)
            self.assertTrue(target.is_dir())
            real_payload = json.loads(record_file.read_text(encoding="utf-8"))
            self.assertEqual(real_payload["WORKTREE_DRY_RUN"], "0")
            self.assertEqual(real_payload["args"], ["--with-playwright"])

    def test_rejects_existing_branch_or_existing_target_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "demo"
            worktree_base = base / "worktrees"
            _init_repo(repo, branch="main")
            _git(repo, "branch", "feature/taken")

            existing_branch = _run_script(
                repo,
                "--branch",
                "feature/taken",
                "--base-dir",
                str(worktree_base),
            )
            self.assertEqual(existing_branch.returncode, 1)
            self.assertIn("目标分支已存在", existing_branch.stderr)

            occupied = worktree_base / "demo" / "feature-occupied"
            occupied.mkdir(parents=True)
            existing_path = _run_script(
                repo,
                "--branch",
                "feature/occupied",
                "--base-dir",
                str(worktree_base),
            )
            self.assertEqual(existing_path.returncode, 1)
            self.assertIn("目标路径已存在", existing_path.stderr)


if __name__ == "__main__":
    unittest.main()
