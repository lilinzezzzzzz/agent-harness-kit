from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_create_worktree import ROOT, _git, _init_repo, _run_script


HELPER = ROOT / "skills/_shared/worktree-link.py"


class WorktreeLinkTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.repo = self.root / "项目 demo"
        _init_repo(self.repo)
        self.target = self.root / "host space/demo"
        self.base = self.root / "managed"
        self.project = self.base / self.repo.name
        self.branch = "feature/a/b"
        self.link = self.project / "feature-a-b"
        self.hook = self.project / "init.sh"
        self.env = {"WORKTREE_BASE": str(self.base)}

    def create(self, *args: str) -> subprocess.CompletedProcess[str]:
        return _run_script(
            self.repo,
            "--branch",
            self.branch,
            "--path",
            str(self.target),
            "--link-default",
            *args,
            env_overrides=self.env,
        )

    def cleanup_link(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                "-I",
                str(HELPER),
                "remove" if args else "inspect",
                str(self.target),
                str(self.project),
                self.branch,
                *args,
            ],
            cwd=self.repo,
            text=True,
            capture_output=True,
            env={**os.environ, **self.env},
            timeout=15,
        )

    def snapshot(self) -> str:
        result = self.cleanup_link()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"{self.link} -> {self.target}", result.stdout)
        return result.stdout.split("snapshot=")[1].strip()

    def assert_no_creation(self) -> None:
        self.assertEqual(_git(self.repo, "branch", "--list", self.branch).stdout, "")
        self.assertEqual(_git(self.repo, "worktree", "list").stdout.count("\n"), 1)

    def test_missing_runtime_stops_before_creation_but_keeps_read_only_commands(self) -> None:
        tools = self.root / "tools"
        tools.mkdir()
        self.env["PATH"] = str(tools)
        for command in ("bash", "dirname", "cat", "awk", "grep", "basename"):
            path = shutil.which(command)
            if path is None:
                self.fail(f"missing test tool {command}")
            (tools / command).symlink_to(path)
        help_result = _run_script(self.repo, "--help", env_overrides=self.env)
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("Bash + Git + Python 3.9+", help_result.stdout)
        missing_git = _run_script(self.repo, "--list-bases", env_overrides=self.env)
        self.assertEqual(missing_git.returncode, 127)
        self.assertIn("未找到 git", missing_git.stderr)

        git = shutil.which("git")
        if git is None:
            self.fail("missing test tool git")
        (tools / "git").symlink_to(git)
        listing = _run_script(self.repo, "--list-bases", env_overrides=self.env)
        self.assertEqual(listing.returncode, 0, listing.stderr)
        self.assertEqual(listing.stdout.splitlines(), ["main"])
        for flags in ([], ["--dry-run"], ["--link-default"]):
            with self.subTest(flags=flags):
                result = _run_script(
                    self.repo,
                    "--branch",
                    self.branch,
                    "--path",
                    str(self.target),
                    *flags,
                    env_overrides=self.env,
                )
                self.assertEqual(result.returncode, 127, result.stderr)
                self.assertIn("未找到 python3", result.stderr)
                self.assertIn("Python 3.9+", result.stderr)
        self.assertFalse(self.target.parent.exists())
        self.assertFalse(self.base.exists())
        self.assert_no_creation()

    def test_path_alone_does_not_create_a_link(self) -> None:
        result = _run_script(
            self.repo,
            "--branch",
            self.branch,
            "--path",
            str(self.target),
            env_overrides=self.env,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.target.is_dir())
        self.assertFalse(self.base.exists())

    def test_stale_registration_without_link_blocks_preview_and_creation(self) -> None:
        _git(self.repo, "worktree", "add", "-b", "old", str(self.target))
        self.target.rename(self.root / "moved")
        self.project.mkdir(parents=True)
        self.hook.write_text("echo unexpected-hook\n", encoding="utf-8")
        for flags in (["--dry-run"], []):
            with self.subTest(flags=flags):
                result = _run_script(
                    self.repo,
                    "--branch",
                    self.branch,
                    "--path",
                    str(self.target),
                    *flags,
                    env_overrides=self.env,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("已有 Git 登记", result.stderr)
                self.assertNotIn("unexpected-hook", result.stdout)
                self.assertFalse(os.path.lexists(self.target))
                self.assertEqual(_git(self.repo, "branch", "--list", self.branch).stdout, "")

    def test_checkout_swapped_by_post_checkout_never_runs_init(self) -> None:
        self.project.mkdir(parents=True)
        self.hook.write_text('echo unexpected-hook > "$WORKTREE_PATH/marker"\n', encoding="utf-8")
        hook = self.repo / ".git/hooks/post-checkout"
        hook.write_text(
            '#!/bin/sh\nset -e\nhere=$(pwd -P)\n'
            'mv "$here" "$here.moved"\nln -s "$OTHER" "$here"\n',
            encoding="utf-8",
        )
        hook.chmod(0o755)
        for flags in ([], ["--link-default"]):
            with self.subTest(flags=flags):
                target = self.root / f"checkout-{len(flags)}"
                other = self.root / f"other-{len(flags)}"
                other.mkdir()
                result = _run_script(
                    self.repo,
                    "--branch",
                    f"test/swap-{len(flags)}",
                    "--path",
                    str(target),
                    *flags,
                    env_overrides={**self.env, "OTHER": str(other)},
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("未执行 init", result.stderr)
                self.assertTrue(target.is_symlink())
                self.assertEqual(list(other.iterdir()), [])

    def test_plain_checkout_is_verified_again_after_init(self) -> None:
        self.project.mkdir(parents=True)
        self.hook.write_text('mv "$WORKTREE_PATH" "$WORKTREE_PATH.moved"\n', encoding="utf-8")
        result = _run_script(
            self.repo,
            "--branch",
            self.branch,
            "--path",
            str(self.target),
            env_overrides=self.env,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("勿重复创建", result.stderr)
        self.assertTrue(self.target.with_suffix(".moved").is_dir())

    def test_case_alias_uses_actual_volume_semantics(self) -> None:
        self.target = self.link.with_name(self.link.name.upper())
        probe = self.root / "case-probe"
        probe.touch()
        insensitive = (self.root / "CASE-PROBE").exists()
        for flags in (["--dry-run"], []):
            with self.subTest(flags=flags):
                result = self.create(*flags)
                if insensitive:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("重合或嵌套", result.stderr)
                    self.assert_no_creation()
                    self.assertFalse(self.base.exists())
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(self.link.is_symlink(), not flags)

    def test_flat_install_resolves_shared_script_from_outside_skill(self) -> None:
        installed = self.root / "assistant root/skills"
        for name, helper in (
            ("create-worktree", "create-worktree.sh"),
            ("cleanup-worktree", "worktree-link.py"),
        ):
            source = ROOT / "skills/general" / name
            shutil.copytree(source, installed / name)
            doc = (source / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(f"`../../_shared/{helper}`", doc)
            self.assertIn(f"`../_shared/{helper}`", doc)
        shutil.copytree(HELPER.parent, installed / "_shared")
        script = installed / "create-worktree/scripts/create-worktree.sh"
        result = subprocess.run(
            [
                "bash",
                os.path.relpath(script, self.repo),
                "--branch",
                self.branch,
                "--path",
                "../host space/demo",
                "--link-default",
            ],
            cwd=self.repo,
            env={**os.environ, **self.env},
            text=True,
            capture_output=True,
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.link.samefile(self.target))
        self.snapshot()

    def test_codex_skill_alone_uses_project_hook_without_default_link(self) -> None:
        home = self.root / "test home"
        codex = home / ".codex"
        target = codex / "worktrees/task" / self.repo.name
        project = home / "Developer/.worktrees" / self.repo.name
        project.mkdir(parents=True)
        (project / "init.sh").write_text(
            'printf "%s|%s|%s\\n" "$SOURCE_WORKTREE" "$WORKTREE_PATH" "$WORKTREE_DRY_RUN"\n',
            encoding="utf-8",
        )
        env = {**os.environ, "HOME": str(home), "CODEX_ROOT": str(codex), "LC_ALL": "C"}
        env.pop("WORKTREE_BASE", None)
        name = "codex-create-worktree"
        names = sorted(
            entry.parent.name
            for group in ("codex", "general")
            for entry in (ROOT / "skills" / group).glob("*/SKILL.md")
            if entry.parent.name != "create-worktree"
        )
        sync = subprocess.run(
            ["bash", str(ROOT / "sync-agents.sh")],
            input=f"skills\n1\n{names.index(name) + 2}\n",
            env=env,
            text=True,
            capture_output=True,
            timeout=15,
        )
        self.assertEqual(sync.returncode, 0, sync.stderr)
        installed = codex / "skills"
        self.assertEqual({p.name for p in installed.iterdir()}, {name, "_shared"})
        doc = (installed / name / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`../../_shared/create-worktree.sh`", doc)
        self.assertIn("`../_shared/create-worktree.sh`", doc)
        script = installed / "_shared/create-worktree.sh"
        for preview in (True, False):
            command = [
                "bash",
                str(script),
                "--branch",
                self.branch,
                "--path",
                str(target),
            ]
            if preview:
                command.append("--dry-run")
            result = subprocess.run(
                command,
                cwd=self.repo,
                env=env,
                text=True,
                capture_output=True,
                timeout=15,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(f"{self.repo}|{target}|{int(preview)}", result.stdout)
            self.assertEqual(target.is_dir(), not preview)
            self.assertEqual(list(project.iterdir()), [project / "init.sh"])
        listing = _git(self.repo, "worktree", "list", "--porcelain", "-z").stdout
        self.assertIn(f"worktree {target}\0", listing)

    def test_dry_run_and_base_override_keep_init_at_management_path(self) -> None:
        dry = self.create("--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertIn(f"{self.link} -> {self.target}", dry.stdout)
        self.assertFalse(self.target.parent.exists())
        self.assertFalse(self.base.exists())
        self.assert_no_creation()

        project = self.root / "other/custom"
        project.mkdir(parents=True)
        hook = project / "init.sh"
        hook.write_text(
            'printf "%s|%s|%s|%s\\n" "$WORKTREE_PATH" "$WORKTREE_DRY_RUN" "$WORKTREE_PROJECT" "$1"\n',
            encoding="utf-8",
        )
        args = ["--base-dir", "../other", "--project", "custom"]
        for preview in (True, False):
            flags = ["--dry-run"] if preview else []
            result = self.create(*args, *flags, "--", "two words")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(f"{self.target}|{int(preview)}|custom|two words", result.stdout)
            self.assertEqual((project / self.link.name).is_symlink(), not preview)
            self.assertEqual(self.target.exists(), not preview)
        self.assertFalse(self.base.exists())

    def test_rejects_missing_path_self_alias_and_nested_paths(self) -> None:
        result = _run_script(self.repo, "--branch", self.branch, "--link-default")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--path", result.stderr)
        for option in ("--path", "--base-dir", "--project"):
            with self.subTest(option=option):
                result = self.create(option, "--dry-run")
                self.assertEqual(result.returncode, 2)
                self.assertIn(option, result.stderr)
                self.assertFalse(self.target.exists())
        self.project.mkdir(parents=True)
        alias = self.root / "alias"
        alias.symlink_to(self.project)
        for path in (self.link, alias / self.link.name, self.link / "child", self.hook):
            with self.subTest(path=path):
                result = self.create("--path", str(path), "--dry-run")
                self.assertNotEqual(result.returncode, 0)
                self.assertRegex(result.stderr, "重合或嵌套|init.sh")
        self.assert_no_creation()

    def test_stale_registration_blocks_create_and_foreign_checkout_blocks_removal(self) -> None:
        _git(self.repo, "worktree", "add", "-b", "old", str(self.target))
        self.target.rename(self.root / "moved")
        result = self.create("--dry-run")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("已有 Git 登记", result.stderr)
        other = self.root / "other"
        _init_repo(other)
        _git(other, "worktree", "add", "-b", "old", str(self.target))
        self.project.mkdir(parents=True)
        self.branch = "old"
        (self.project / "old").symlink_to(self.target)
        result = self.cleanup_link()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("所属仓库", result.stderr)
        self.assertTrue(self.target.is_dir())

    def test_conflicts_precede_git_and_hook(self) -> None:
        self.project.mkdir(parents=True)
        self.hook.write_text("echo unexpected-hook\n", encoding="utf-8")
        self.target.parent.mkdir()
        for path in (self.target, self.link):
            for kind in ("dangling", "directory", "file", "valid"):
                with self.subTest(path=path, kind=kind):
                    if kind == "directory":
                        path.mkdir()
                    elif kind == "file":
                        path.touch()
                    else:
                        path.symlink_to(self.repo if kind == "valid" else self.root / "missing")
                    for flags in ([], ["--dry-run"]):
                        result = self.create(*flags)
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn("已存在", result.stderr)
                        self.assertNotIn("unexpected-hook", result.stdout)
                        self.assertTrue(os.path.lexists(path))
                    if kind == "directory":
                        path.rmdir()
                    else:
                        path.unlink()
        self.assert_no_creation()

    def test_concurrent_directory_creation_never_nests_link(self) -> None:
        self.project.mkdir(parents=True)
        self.hook.write_text("echo unexpected-hook\n", encoding="utf-8")
        hook = self.repo / ".git/hooks/post-checkout"
        hook.write_text('#!/bin/sh\nmkdir "$OCCUPY"\n', encoding="utf-8")
        hook.chmod(0o755)
        self.env["OCCUPY"] = str(self.link)
        result = self.create()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Git 已创建", result.stderr)
        self.assertIn("未执行 init", result.stderr)
        self.assertNotIn("unexpected-hook", result.stdout)
        self.assertEqual(list(self.link.iterdir()), [])
        self.assertEqual(_git(self.target, "branch", "--show-current").stdout.strip(), self.branch)

    def test_git_hook_failure_reports_registered_checkout_and_skips_init(self) -> None:
        self.project.mkdir(parents=True)
        self.hook.write_text("echo unexpected-hook\n", encoding="utf-8")
        hook = self.repo / ".git/hooks/post-checkout"
        hook.write_text("#!/bin/sh\nexit 19\n", encoding="utf-8")
        hook.chmod(0o755)
        result = self.create()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"已核实 Git 登记 {self.target}，分支 {self.branch}", result.stderr)
        self.assertIn("未执行 init", result.stderr)
        self.assertNotIn("unexpected-hook", result.stdout)
        self.assertFalse(os.path.lexists(self.link))
        self.assertEqual(_git(self.target, "branch", "--show-current").stdout.strip(), self.branch)

    def test_initialization_failure_and_post_hook_replacement(self) -> None:
        self.project.mkdir(parents=True)
        self.hook.write_text("exit 7\n", encoding="utf-8")
        dry = self.create("--dry-run")
        self.assertEqual(dry.returncode, 7)
        self.assert_no_creation()
        result = self.create()
        self.assertEqual(result.returncode, 7)
        self.assertIn("仅补做初始化", result.stderr)
        self.assertTrue(self.link.samefile(self.target))
        self.hook.write_text('unlink "$LINK" && mkdir "$LINK"\n', encoding="utf-8")
        self.target = self.root / "second"
        self.env["LINK"] = str(self.project / "second")
        result = self.create("--branch", "second")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("保留非软链接路径", result.stderr)
        self.assertTrue(self.target.is_dir())

    def test_real_registration_and_cleanup_preserve_branch_and_other_links(self) -> None:
        result = self.create()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.link.readlink(), self.target)
        listing = _git(self.repo, "worktree", "list", "--porcelain", "-z").stdout
        self.assertIn(f"worktree {self.target}\0", listing)
        self.assertNotIn(str(self.link), listing)
        unrelated = self.project / "other"
        unrelated.symlink_to(self.target)
        removed = self.cleanup_link("--snapshot", self.snapshot())
        self.assertEqual(removed.returncode, 0, removed.stderr)
        self.assertFalse(os.path.lexists(self.link))
        self.assertFalse(self.target.exists())
        self.assertTrue(unrelated.is_symlink())
        self.assertEqual(list(self.project.iterdir()), [unrelated])
        _git(self.repo, "show-ref", "--verify", f"refs/heads/{self.branch}")

    def test_manual_relative_link_and_git_refusal(self) -> None:
        _git(self.repo, "worktree", "add", "-b", self.branch, str(self.target))
        self.project.mkdir(parents=True)
        self.link.symlink_to(os.path.relpath(self.target, self.project))
        approved = self.snapshot()
        (self.target / "unsaved").touch()
        result = self.cleanup_link("--snapshot", approved)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("worktree", result.stderr)
        self.assertTrue(self.link.is_symlink())
        self.assertTrue((self.target / "unsaved").exists())

    def test_changed_head_requires_new_confirmation(self) -> None:
        self.assertEqual(self.create().returncode, 0)
        approved = self.snapshot()
        _git(self.target, "commit", "--allow-empty", "-m", "changed")
        result = self.cleanup_link("--snapshot", approved)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("确认后", result.stderr)
        self.assertTrue(self.link.samefile(self.target))

    def test_rejects_replaced_link_checkout_or_unrelated_entry_before_git(self) -> None:
        self.assertEqual(self.create().returncode, 0)
        approved = self.snapshot()
        self.link.rename(self.project / "original")
        for replacement in (self.repo, self.target, None):
            with self.subTest(replacement=replacement):
                if replacement is None:
                    self.link.mkdir()
                else:
                    self.link.symlink_to(replacement)
                result = self.cleanup_link("--snapshot", approved)
                self.assertNotEqual(result.returncode, 0)
                self.assertTrue(self.target.is_dir())
                if replacement is None:
                    self.link.rmdir()
                else:
                    self.link.unlink()
        self.link.symlink_to(self.target)
        approved = self.snapshot()
        original = self.root / "previous"
        self.target.rename(original)
        shutil.copytree(original, self.target)
        result = self.cleanup_link("--snapshot", approved)
        self.assertIn("确认后", result.stderr)
        self.assertTrue(self.target.is_dir())
        self.assertTrue(self.link.is_symlink())

    def test_swap_at_public_name_boundary_preserves_file_and_concurrent_entry(self) -> None:
        self.assertEqual(self.create().returncode, 0)
        # 在公开路径最后一次变更前替换入口，随后再次占用原名。审计钩子只存在于子进程。
        race = """
import os
import runpy
import sys
from pathlib import Path

link = Path(sys.argv[1])
sys.argv = sys.argv[2:]
if sys.platform == "darwin" and hasattr(os, "O_SYMLINK"):
    del os.O_SYMLINK  # 模拟系统 Python 3.9 未导出该常量
swapped = False

def swap(event, args):
    global swapped
    if not swapped and event in ("os.rename", "os.remove") and args[0] == link.name:
        swapped = True
        link.rename(link.with_suffix(".original"))
        link.write_text("replacement")

rename = os.rename

def rename_and_reoccupy(src, dst, **kwargs):
    rename(src, dst, **kwargs)
    if src == link.name:
        link.write_text("new owner")

sys.addaudithook(swap)
os.rename = rename_and_reoccupy
runpy.run_path(sys.argv[0], run_name="__main__")
"""
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-c",
                race,
                str(self.link),
                str(HELPER),
                "remove",
                str(self.target),
                str(self.project),
                self.branch,
                "--snapshot",
                self.snapshot(),
            ],
            cwd=self.repo,
            text=True,
            capture_output=True,
            timeout=15,
        )
        self.assertFalse(self.target.exists())
        self.assertTrue(self.link.with_suffix(".original").is_symlink())
        self.assertNotEqual(result.returncode, 0)
        saved = list(self.project.glob(".worktree-recovery-*/entry"))
        self.assertEqual(len(saved), 1, result.stderr)
        self.assertIn(str(saved[0]), result.stderr)
        self.assertEqual(saved[0].read_text(), "replacement")
        self.assertEqual(self.link.read_text(), "new owner")

    def test_recheck_after_git_removal_preserves_replacements(self) -> None:
        git = shutil.which("git")
        self.assertIsNotNone(git)
        wrapper = self.root / "git"
        wrapper.write_text(
            '#!/bin/sh\n"$GIT_REAL" "$@" || exit $?\n'
            'if [ "$1 $2" = "worktree remove" ]; then\n'
            '  if [ "$REPLACE" = link ]; then mv "$LINK" "$LINK.old" && ln -s "$3" "$LINK"\n'
            '  else mkdir "$3"\n'
            '  fi\nfi\n',
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        for kind in ("link", "target"):
            with self.subTest(kind=kind):
                self.branch = kind
                self.target = self.root / kind
                self.link = self.project / kind
                self.env.update(
                    PATH=f"{self.root}:{os.environ['PATH']}",
                    GIT_REAL=str(git),
                    LINK=str(self.link),
                    REPLACE=kind,
                )
                self.assertEqual(self.create().returncode, 0)
                result = self.cleanup_link("--snapshot", self.snapshot())
                self.assertNotEqual(result.returncode, 0)
                self.assertTrue(self.link.is_symlink())
                self.assertEqual(self.target.is_dir(), kind == "target")
                self.assertNotIn(str(self.target), _git(self.repo, "worktree", "list").stdout)
