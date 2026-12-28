"""在隔离安装中对照只读预检和实际同步结果。"""

import json
import os
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "sync-agents.sh"


class PreviewTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        self.codex = self.home / "codex with spaces"
        self.agy = self.home / "agy"

    def sync(
        self,
        *args: str,
        menu: str = "",
        expected: int = 0,
    ) -> str:
        result = subprocess.run(
            ["bash", str(SCRIPT), *args],
            cwd=self.home,
            input=menu,
            capture_output=True,
            text=True,
            timeout=30,
            env={
                **os.environ,
                "CODEX_ROOT": str(self.codex),
                "ANTIGRAVITY_ROOT": str(self.agy),
                "LC_ALL": "C",
            },
        )
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, expected, output)
        return output

    def snapshot(self) -> dict[Path, tuple[int, int, bytes]]:
        result = {}
        for root in (self.codex, self.agy):
            for path in (root, *root.rglob("*")):
                if not path.exists():
                    continue
                info = path.lstat()
                contents = path.read_bytes() if path.is_file() else b""
                result[path] = (info.st_ino, info.st_mtime_ns, contents)
        return result

    def test_missing_roots_no_creation_and_real_sync_converges(self) -> None:
        summary = self.sync("--check", expected=1)
        self.assertIn("codex", summary)
        self.assertIn("antigravity", summary)
        actions = self.sync("--dry-run")
        self.assertIn("'AGENTS.md'", actions)
        self.assertIn("'references/workflow/git.md'", actions)
        self.assertIn("'skills/_references/workflow/git.md'", actions)
        self.assertIn("skills/rename-conversation/SKILL.md", actions)
        self.assertIn("skills/rename-chat/SKILL.md", actions)
        self.assertFalse(self.codex.exists())
        self.assertFalse(self.agy.exists())

        for host in ("1", "2"):
            self.sync(menu=f"1\n{host}\n")
            self.sync(menu=f"2\n{host}\n1\n")
        for host in ("1", "3"):
            self.sync(menu=f"3\n{host}\n")
        before = self.snapshot()
        self.sync("--check")
        self.assertIn("BACKUP", self.sync("--dry-run"))
        self.assertEqual(self.snapshot(), before)

    def test_drift_retirement_and_custom_skills(self) -> None:
        self.sync(menu="1\n1\n")
        self.sync(menu="2\n1\n1\n")
        refs = self.codex / "references"
        skills = self.codex / "skills"
        (refs / "workflow/git.md").write_text("custom", encoding="utf-8")
        (refs / ".local").write_text("private", encoding="utf-8")
        obsolete = skills / "code-review/references/obsolete-checklist.md"
        obsolete.write_text("obsolete", encoding="utf-8")
        (skills / "commit-helper/SKILL.md").unlink()
        (skills / "_shared/local").mkdir()
        for name in ("my-tool", "create-pr-or-mr", "pr-workflow"):
            (skills / name).mkdir()
            (skills / name / "SKILL.md").write_text("local", encoding="utf-8")
        before = self.snapshot()
        self.sync("--check", "codex", "rules", expected=1)
        detail = self.sync("--dry-run", "codex")
        self.assertIn("UPDATE    'references/workflow/git.md'", detail)
        self.assertIn("DELETE    'references/.local'", detail)
        self.assertIn(f"DELETE    '{obsolete.relative_to(self.codex)}'", detail)
        self.assertIn("ADD       'skills/commit-helper/SKILL.md'", detail)
        self.assertIn("DELETE    'skills/_shared/local'", detail)
        self.assertIn("RETIRED   'skills/create-pr-or-mr'", detail)
        self.assertIn("RETIRED   'skills/pr-workflow'", detail)
        self.assertIn("KEEP      'skills/my-tool'", detail)
        single = self.sync("--dry-run", "codex", "skills", "pr-mr-workflow")
        self.assertIn("skills/_shared/local", single)
        self.assertNotIn("commit-helper", single)
        self.assertNotIn("RETIRED", single)
        self.assertEqual(self.snapshot(), before)

        self.sync(menu="1\n1\n")
        self.sync(menu="2\n1\n1\n")
        self.sync("--check", "codex", "rules")
        self.assertIn("RETIRED=2", self.sync("--check", "codex", "skills", expected=1))
        self.assertTrue((skills / "my-tool/SKILL.md").exists())
        self.assertTrue((skills / "create-pr-or-mr/SKILL.md").exists())
        self.assertEqual((skills / "pr-workflow/SKILL.md").read_text(encoding="utf-8"), "local")
        self.assertFalse((refs / ".local").exists())
        self.assertFalse(obsolete.exists())

    def test_skill_renames_preserve_retired_and_custom_skills(self) -> None:
        renames = {
            "cleanup-project-worktree": "cleanup-worktree",
            "code-changes-review": "code-review",
            "code-quality-review": "code-maintainability-review",
            "create-worktree-init": "create-worktree-init-script",
            "worktree-environment-setup": "create-worktree-init-script",
        }
        for host, target, number in (
            ("codex", self.codex, "1"),
            ("agy", self.agy, "2"),
        ):
            with self.subTest(host=host):
                creation = "codex-create-worktree" if host == "codex" else "create-worktree"
                renames["create-project-worktree"] = creation
                renames["git-create-worktree"] = creation
                skills = target / "skills"
                for name in (*renames, "my-review"):
                    directory = skills / name
                    directory.mkdir(parents=True)
                    (directory / "SKILL.md").write_text(name, encoding="utf-8")
                    (directory / "local.txt").write_bytes(b"private")

                before = self.snapshot()
                preview = self.sync("--dry-run", host, "skills")
                self.assertEqual(self.snapshot(), before)
                for old, new in renames.items():
                    self.assertIn(f"RETIRED   'skills/{old}'", preview)
                    self.assertIn(f"ADD       'skills/{new}/SKILL.md'", preview)
                self.assertIn("KEEP      'skills/my-review'", preview)

                self.sync(menu=f"skills\n{number}\n1\n")
                summary = self.sync("--check", host, "skills", expected=1)
                self.assertIn(f"RETIRED={len(renames)}", summary)
                for name in sorted(set(renames.values())):
                    self.sync("--check", host, "skills", name)
                for name in (*renames, "my-review"):
                    entry = skills / name / "SKILL.md"
                    self.assertEqual(entry.read_text(encoding="utf-8"), name)
                    self.assertEqual((entry.parent / "local.txt").read_bytes(), b"private")

    def test_creation_skill_is_target_specific_and_legacy_codex_copy_is_preserved(self) -> None:
        legacy = self.codex / "skills/create-worktree/SKILL.md"
        legacy.parent.mkdir(parents=True)
        legacy.write_text("personal changes", encoding="utf-8")
        before = self.snapshot()
        codex = self.sync("--dry-run", "codex", "skills")
        self.assertIn("RETIRED   'skills/create-worktree'", codex)
        self.assertIn("ADD       'skills/codex-create-worktree/SKILL.md'", codex)
        self.assertNotIn("skills/create-worktree/SKILL.md", codex)
        agy = self.sync("--dry-run", "agy", "skills")
        self.assertIn("ADD       'skills/create-worktree/SKILL.md'", agy)
        self.assertNotIn("skills/codex-create-worktree", agy)
        self.sync("--check", "codex", "skills", "create-worktree", expected=2)
        self.sync("--dry-run", "agy", "skills", "codex-create-worktree", expected=2)
        self.assertEqual(self.snapshot(), before)

        self.sync(menu="skills\n1\n1\n")
        self.assertEqual(legacy.read_text(encoding="utf-8"), "personal changes")
        self.sync("--check", "codex", "skills", "codex-create-worktree")
        self.assertIn("RETIRED=1", self.sync("--check", "codex", "skills", expected=1))

    def test_config_merge_and_overwrite_are_private_and_match_real_results(self) -> None:
        self.codex.mkdir()
        self.agy.mkdir()
        toml_path = self.codex / "config.toml"
        json_path = self.agy / "config.json"
        mcp_path = self.agy / "mcp_config.json"
        toml_path.write_text('model = "old"\nservice_tier = "PRIVATE"\n', encoding="utf-8")
        json_path.write_text('{"plugins":{"local":"PRIVATE"}}', encoding="utf-8")
        mcp_path.write_text('{"local":"PRIVATE"}', encoding="utf-8")
        before = self.snapshot()
        output = self.sync("--dry-run", "both", "config")
        self.assertIn("MERGE     'config.toml'", output)
        self.assertIn("'model'", output)
        self.assertNotIn("service_tier", output)
        self.assertIn("MERGE     'config.json'", output)
        self.assertIn("REPLACE   'mcp_config.json'", output)
        self.assertNotIn("mcp_config.json.backup", output)
        self.assertNotIn("PRIVATE", output)
        self.assertNotIn("plugins.local", output)
        self.assertEqual(self.snapshot(), before)

        self.sync(menu="3\n1\n")
        self.sync(menu="3\n3\n")
        self.assertEqual(tomllib.loads(toml_path.read_text())["service_tier"], "PRIVATE")
        self.assertEqual(json.loads(json_path.read_text())["plugins"]["local"], "PRIVATE")
        self.assertNotIn("PRIVATE", mcp_path.read_text())
        self.sync("--check", "both", "config")
        toml_path.write_text(
            toml_path.read_text(encoding="utf-8").replace("PRIVATE", "local"),
            encoding="utf-8",
        )
        self.sync("--check", "codex", "config")

    def test_errors_do_not_expose_values_or_fall_through_to_sync(self) -> None:
        self.agy.mkdir()
        (self.agy / "config.json").write_text('{"PRIVATE":', encoding="utf-8")
        before = self.snapshot()
        for args in (
            ("--dry-run", "agy", "config"),
            ("--check", "both"),
            ("--check", "agy", "skills", "rename-chat"),
            ("--dry-run", "codex", "rules", "irrelevant"),
            ("--check", "unknown"),
            ("--unexpected",),
        ):
            with self.subTest(args=args):
                output = self.sync(*args, menu="1\n1\n", expected=2)
                self.assertNotIn("PRIVATE", output)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.codex.exists())

    def test_root_alias_supported_but_config_link_refused(self) -> None:
        self.codex.symlink_to(self.agy, target_is_directory=True)
        self.sync("--check", "codex", expected=2)
        self.assertFalse(self.agy.exists())
        self.agy.mkdir()
        self.sync(menu="1\n1\n")
        self.sync("--check", "codex", "rules")
        (self.agy / "config.toml").symlink_to(self.home / "missing")
        self.assertIn("ERROR", self.sync("--dry-run", "codex", "config", expected=2))
        self.assertFalse((self.home / "missing").exists())
