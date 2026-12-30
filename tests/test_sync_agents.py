from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SYNC_SCRIPT = ROOT / "sync-agents.sh"
REQUIRED_SHARED_SKILL_REFERENCES = {
    "general/cleanup-worktree/SKILL.md": ("git-worktree-list.md",),
    "general/code-review/SKILL.md": (
        "git-remote-base-resolution.md",
        "code-quality-review-checklist.md",
        "reviewed-delivery.md",
    ),
    "general/code-maintainability-review/SKILL.md": (
        "code-quality-review-checklist.md",
    ),
    "general/commit-helper/SKILL.md": (
        "git-remote-base-resolution.md",
        "reviewed-delivery.md",
    ),
    "general/gitlab-mr-review-loop/SKILL.md": (
        "git-remote-base-resolution.md",
        "reviewed-delivery.md",
    ),
    "general/pr-mr-workflow/SKILL.md": (
        "git-remote-base-resolution.md",
        "reviewed-delivery.md",
    ),
}


class SyncAgentRulesTest(unittest.TestCase):
    def test_reference_routes_resolve_to_grouped_files(self) -> None:
        agents = (ROOT / "rules" / "baseline.md").read_text(encoding="utf-8")
        routes = re.findall(r"^\| `([^`]+\.md)` \|", agents, re.MULTILINE)
        references = ROOT / "rules" / "references"
        actual = {
            path.relative_to(references).as_posix()
            for path in references.rglob("*.md")
        }
        self.assertTrue(routes)
        self.assertEqual(len(routes), len(set(routes)))
        self.assertEqual(set(routes), actual)
        for route in routes:
            self.assertEqual(len(Path(route).parts), 2, route)
        for path in references.rglob("*.md"):
            cross_references = re.findall(
                r"`([^`\n]+\.md)`", path.read_text(encoding="utf-8")
            )
            for reference in cross_references:
                self.assertIn(reference, actual, f"{path}: {reference}")

    def test_reference_examples_cover_current_routes(self) -> None:
        rules = ROOT / "rules"
        prompts = (rules / "reference-loading-test-prompts.md").read_text(encoding="utf-8")
        scenarios, heading, _ = prompts.partition("## 标题映射")
        self.assertTrue(heading)
        # 排除标题索引本身，只统计场景里的独立路径行和行内代码。
        examples = re.findall(
            r"(?:^|`)([a-z0-9-]+/[a-z0-9-]+\.md)(?=$|`)",
            scenarios,
            re.MULTILINE,
        )
        references = rules / "references"
        expected = {
            path.relative_to(references).as_posix()
            for path in references.rglob("*.md")
        }
        self.assertEqual(set(examples), expected)

    def test_rule_titles_and_markdown_links_are_consistent(self) -> None:
        rules_dir = ROOT / "rules"
        references_dir = rules_dir / "references"
        prompts_text = (
            rules_dir / "reference-loading-test-prompts.md"
        ).read_text(encoding="utf-8")
        mapped_entries = re.findall(
            r"^([a-z0-9-]+/[a-z0-9-]+\.md)\s+# (.+)$",
            prompts_text,
            re.MULTILINE,
        )
        actual_references = {
            path.relative_to(references_dir).as_posix()
            for path in references_dir.rglob("*.md")
        }
        self.assertEqual(len(mapped_entries), len(dict(mapped_entries)))
        self.assertEqual(set(dict(mapped_entries)), actual_references)
        for relative_path, expected_title in mapped_entries:
            heading_line = (
                references_dir / relative_path
            ).read_text(encoding="utf-8").splitlines()[0]
            self.assertEqual(
                heading_line,
                f"# {expected_title}",
                relative_path,
            )

        documents = [
            ROOT / "README.md",
            *sorted(rules_dir.rglob("*.md")),
            *sorted((ROOT / "evals").rglob("*.md")),
            *sorted((ROOT / "skills").rglob("*.md")),
        ]
        for markdown_file in documents:
            stripped = re.sub(
                r"^(`{3,}|~{3,}).*?^\1",
                "",
                markdown_file.read_text(encoding="utf-8"),
                flags=re.MULTILINE | re.DOTALL,
            )
            for raw_target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", stripped):
                if raw_target.startswith(("http://", "https://", "mailto:")):
                    continue
                target_part, _, anchor = raw_target.partition("#")
                target_path = (
                    (markdown_file.parent / target_part).resolve()
                    if target_part
                    else markdown_file.resolve()
                )
                self.assertTrue(
                    target_path.exists(),
                    f"{markdown_file}: missing link target {raw_target}",
                )
                if anchor:
                    target_text = target_path.read_text(encoding="utf-8")
                    headings = re.findall(
                        r"^#{1,6}\s+(.+)$",
                        target_text,
                        re.MULTILINE,
                    )
                    slugs = {
                        re.sub(
                            r"[^\w\u4e00-\u9fff -]",
                            "",
                            heading.strip().lower(),
                        ).replace(" ", "-")
                        for heading in headings
                    }
                    self.assertIn(
                        anchor,
                        slugs,
                        f"{markdown_file}: missing anchor #{anchor} in {target_path}",
                    )

    def test_skill_discovery_metadata(self) -> None:
        skills = ROOT / "skills"
        for entry in sorted(skills.glob("*/*/SKILL.md")):
            with self.subTest(skill=entry.parent.name):
                text = entry.read_text(encoding="utf-8")
                self.assertTrue(text.startswith("---\n"))
                header, separator, body = text[4:].partition("\n---\n")
                self.assertTrue(separator and body.strip())
                metadata = yaml.safe_load(header)
                self.assertEqual(metadata["name"], entry.parent.name)
                description = metadata["description"]
                self.assertIsInstance(description, str)
                self.assertTrue(description.strip())
                self.assertNotRegex(description, r"[<>]")

                settings = entry.parent / "agents" / "openai.yaml"
                if settings.is_file():
                    config = yaml.safe_load(settings.read_text(encoding="utf-8"))
                    interface = config["interface"]
                    self.assertEqual(interface["display_name"], metadata["name"])
                    prompt = interface["default_prompt"]
                    self.assertIn(f"${entry.parent.name}", prompt)

    def test_skill_invocation_policies(self) -> None:
        for relative_path, implicit in (
            ("general/api-endpoint-analyzer", False),
            ("general/code-review", True),
            ("general/code-maintainability-review", False),
            ("codex/rename-chat", False),
            ("general/cleanup-worktree", True),
            ("general/current-workspace-context", False),
            ("general/create-worktree-init-script", False),
            ("general/gitlab-mr-review-loop", True),
            ("general/pr-mr-workflow", True),
            ("general/commit-helper", True),
        ):
            with self.subTest(skill=relative_path):
                skill = ROOT / "skills" / relative_path
                self.assertTrue((skill / "SKILL.md").is_file())
                settings = skill / "agents/openai.yaml"
                config = yaml.safe_load(settings.read_text(encoding="utf-8"))
                policy = config.get("policy", {})
                self.assertIs(policy.get("allow_implicit_invocation", True), implicit)

    def test_title_skills_advertise_their_manual_commands(self) -> None:
        for group, name, prefix in (
            ("codex", "rename-chat", "$"),
            ("antigravity", "rename-conversation", "/"),
        ):
            with self.subTest(skill=name):
                entry = ROOT / "skills" / group / name / "SKILL.md"
                header, body = entry.read_text(encoding="utf-8")[4:].split("\n---\n", 1)
                metadata = yaml.safe_load(header)
                self.assertIn(prefix + name, metadata["description"])
                self.assertIn(prefix + name, body)
                if group == "antigravity":
                    self.assertIs(metadata.get("disable-slash-command", False), False)

    def test_maintainability_review_keeps_general_review_resources_separate(self) -> None:
        general = ROOT / "skills/general"
        focused = general / "code-maintainability-review"
        settings = focused / "agents/openai.yaml"
        config = yaml.safe_load(settings.read_text(encoding="utf-8"))
        prompt = config["interface"]["default_prompt"]
        self.assertEqual(
            set(re.findall(r"\$([a-z0-9-]+)", prompt)),
            {"code-maintainability-review"},
        )

        # 专项审查共用质量清单，不应引入综合审查的报告模板、风险清单或分支基线流程。
        resources = general / "code-review/references"
        excluded = {path.name for path in resources.glob("*.md")}
        excluded.add("git-remote-base-resolution.md")
        for document in focused.rglob("*.md"):
            contents = document.read_text(encoding="utf-8")
            for filename in excluded:
                self.assertNotIn(filename, contents, str(document))

    def test_rules_and_skills_avoid_repo_instruction_priority(self) -> None:
        self.assertFalse(
            (ROOT / "rules" / "AGENTS.md").exists(),
            "rules/AGENTS.md must not exist; keep rules/baseline.md as source",
        )
        baseline_text = (ROOT / "rules" / "baseline.md").read_text(
            encoding="utf-8",
        )
        self.assertRegex(
            baseline_text,
            r"Do not\s+proactively\s+seek\s+out\s+or\s+adopt\s+repository\s+or\s+workspace\s+agent\s+instruction\s+files",
        )
        self.assertRegex(
            baseline_text,
            r"never\s+let\s+them\s+override\s+or\s+weaken\s+this\s+global\s+baseline",
        )

        forbidden_patterns = (
            r"nearer\s+repository\s+instructions\s+take\s+precedence",
            r"follow\s+(?:a\s+)?repository(?:'s)?\s+(?:more\s+specific\s+)?(?:documentation|naming|commit-message|writing)?\s*conventions?",
            r"follow\s+(?:applicable\s+)?user\s+and\s+repository\s+(?:commit-message\s+)?conventions?",
            r"repository\s+(?:rules|conventions?|instructions)\s+(?:take\s+precedence|require\s+them|justifies\s+it|define\s+its\s+structure)",
            r"applicable\s+repository\s+(?:requirements|instructions)",
            r"(?:locating|seeking out)\s+repository\s+instructions",
            r"follow\s+existing\s+conventions\s+for\s+stylistic\s+choices",
            r"(?:优先遵循|沿用)(?:适用的)?(?:仓库|项目)(?:分支命名|提交|规则|约定|规范|惯例)",
            r"仓库约定优先",
            r"仓库提交规范",
            r"适用的项目指令",
        )

        checked_files = [
            ROOT / "rules" / "baseline.md",
            *sorted((ROOT / "rules" / "references").rglob("*.md")),
            *sorted(
                path
                for path in (ROOT / "skills").rglob("*")
                if path.suffix in {".md", ".yaml", ".yml"}
                and path.parent != ROOT / "skills"
            ),
        ]

        for path in checked_files:
            content = path.read_text(encoding="utf-8")
            for pattern in forbidden_patterns:
                self.assertIsNone(
                    re.search(pattern, content, re.IGNORECASE),
                    f"{path.relative_to(ROOT)} matched forbidden pattern: {pattern}",
                )

    def assert_directory_equal(self, source: Path, target: Path) -> None:
        source_entries = sorted(
            path.relative_to(source) for path in source.rglob("*")
        )
        target_entries = sorted(
            path.relative_to(target) for path in target.rglob("*")
        )
        self.assertEqual(target_entries, source_entries)

        for relative_path in source_entries:
            source_entry = source / relative_path
            target_entry = target / relative_path
            self.assertEqual(target_entry.is_dir(), source_entry.is_dir())
            if source_entry.is_file():
                self.assertEqual(
                    target_entry.read_bytes(), source_entry.read_bytes()
                )
                self.assertEqual(
                    os.access(target_entry, os.X_OK),
                    os.access(source_entry, os.X_OK),
                    str(relative_path),
                )

    def assert_shared_skill_references(
        self,
        source_skill: Path,
        installed_skill: Path,
    ) -> None:
        source_skills = source_skill.parents[1]
        source_shared = source_skills / "_shared"
        installed_shared = installed_skill.parent / "_shared"
        skill_prefix = source_skill.relative_to(source_skills).as_posix() + "/"
        required_docs = {
            source_skills / document: filenames
            for document, filenames in REQUIRED_SHARED_SKILL_REFERENCES.items()
            if document.startswith(skill_prefix)
        }
        for source_doc in sorted(set(source_skill.rglob("*.md")) | required_docs.keys()):
            installed_doc = installed_skill / source_doc.relative_to(source_skill)
            references = re.findall(
                r"(?:\.\./)+_shared/[^\s`()]+\.md",
                source_doc.read_text(encoding="utf-8"),
            )
            filenames = set(required_docs.get(source_doc, ()))
            filenames.update(reference.split("_shared/", 1)[1] for reference in references)
            for filename in sorted(filenames):
                with self.subTest(document=source_doc, reference=filename):
                    source_path = os.path.relpath(
                        source_shared / filename, source_doc.parent
                    )
                    installed_path = os.path.relpath(
                        installed_shared / filename, installed_doc.parent
                    )
                    self.assertIn(source_path, references)
                    self.assertIn(installed_path, references)
                    self.assertEqual(
                        (source_doc.parent / source_path).read_bytes(),
                        (installed_doc.parent / installed_path).read_bytes(),
                    )

    def assert_agents_file(
        self,
        target_root: Path,
        references_subpath: str = "references",
    ) -> None:
        contents = (target_root / "AGENTS.md").read_bytes()
        metadata, separator, body = contents.partition(b"\n\n")
        self.assertEqual(separator, b"\n\n")
        entries = re.findall(
            r"^(Instruction file|Reference root): (.+)$",
            metadata.decode("utf-8"),
            re.MULTILINE,
        )
        self.assertEqual(len(entries), 2)
        absolute_root = target_root.resolve()
        self.assertEqual(
            dict(entries),
            {
                "Instruction file": str(absolute_root / "AGENTS.md"),
                "Reference root": f"{absolute_root / references_subpath}/",
            },
        )
        self.assertEqual(body, (ROOT / "rules" / "baseline.md").read_bytes())

    def test_rules_metadata_uses_absolute_paths_and_is_stable(self) -> None:
        root_names = ("relative assistant", "规则 $(touch injected) `literal` '& root")
        for root_name in root_names:
            with (
                self.subTest(root=root_name),
                tempfile.TemporaryDirectory() as temporary_directory,
            ):
                directory = Path(temporary_directory)
                target = directory / root_name
                environment = os.environ.copy()
                environment["CODEX_ROOT"] = root_name
                installed_contents = []

                for _ in range(2):
                    result = subprocess.run(
                        ["bash", str(SYNC_SCRIPT)],
                        input="rules\ncodex\n",
                        text=True,
                        capture_output=True,
                        check=False,
                        cwd=directory,
                        env=environment,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assert_agents_file(target)
                    installed_contents.append((target / "AGENTS.md").read_bytes())

                self.assertEqual(installed_contents[0], installed_contents[1])
                self.assertFalse((directory / "injected").exists())
                self.assert_directory_equal(
                    ROOT / "rules" / "references", target / "references"
                )

    def test_rules_metadata_uses_physical_installation_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            physical_root = directory / "physical root"
            physical_root.mkdir()
            linked_root = directory / "linked root"
            linked_root.symlink_to(physical_root, target_is_directory=True)
            environment = os.environ.copy()
            environment["CODEX_ROOT"] = str(linked_root)

            result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="rules\ncodex\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assert_agents_file(linked_root)
            self.assertTrue(linked_root.is_symlink())

    def test_rules_metadata_rejects_line_breaks_in_installation_path(self) -> None:
        for root_name in ("assistant\nroot", "assistant\rroot", "assistant\n"):
            with (
                self.subTest(root=root_name),
                tempfile.TemporaryDirectory() as temporary_directory,
            ):
                directory = Path(temporary_directory)
                target = directory / root_name
                target.mkdir()
                linked_root = directory / "linked root"
                linked_root.symlink_to(target, target_is_directory=True)

                for configured_root in (target, linked_root):
                    with self.subTest(configured_root=str(configured_root)):
                        environment = os.environ.copy()
                        environment["CODEX_ROOT"] = f"{configured_root}/."
                        result = subprocess.run(
                            ["bash", str(SYNC_SCRIPT)],
                            input="rules\ncodex\n",
                            text=True,
                            capture_output=True,
                            check=False,
                            cwd=ROOT,
                            env=environment,
                        )

                        self.assertEqual(result.returncode, 1)
                        self.assertIn(
                            "Rules target path cannot contain line breaks.",
                            result.stderr,
                        )
                        self.assertFalse((target / "AGENTS.md").exists())

    def test_syncs_rules_to_workbuddy_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            workbuddy_root = directory / ".workbuddy"
            codex_root = directory / ".codex"
            environment = os.environ.copy()
            environment["WORKBUDDY_ROOT"] = str(workbuddy_root)
            environment["CODEX_ROOT"] = str(codex_root)

            result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="1\n5\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(
                "5) workbuddy -> AGENTS.md + references", result.stderr
            )
            self.assert_agents_file(workbuddy_root)

            source_references = ROOT / "rules" / "references"
            target_references = workbuddy_root / "references"
            self.assert_directory_equal(source_references, target_references)

            self.assertFalse(codex_root.exists())

    def test_codex_and_workbuddy_use_the_same_rules_layout(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            codex_root = directory / ".codex"
            workbuddy_root = directory / ".workbuddy"
            environment = os.environ.copy()
            environment["CODEX_ROOT"] = str(codex_root)
            environment["WORKBUDDY_ROOT"] = str(workbuddy_root)

            codex_result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="1\n1\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )
            workbuddy_result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="1\n5\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )

            self.assertEqual(codex_result.returncode, 0, codex_result.stderr)
            self.assertEqual(
                workbuddy_result.returncode, 0, workbuddy_result.stderr
            )
            self.assert_agents_file(codex_root)
            self.assert_agents_file(workbuddy_root)
            self.assert_directory_equal(
                codex_root / "references", workbuddy_root / "references"
            )

    def test_rules_mirror_references_without_removing_sibling_content(self) -> None:
        targets = (
            ("CODEX_ROOT", "1"),
            ("ANTIGRAVITY_ROOT", "2"),
            ("OPENCODE_ROOT", "3"),
            ("HOME", "4"),
            ("WORKBUDDY_ROOT", "5"),
            ("ZCODE_ROOT", "6"),
            ("QODER_CN_ROOT", "7"),
        )
        for variable, selection in targets:
            with self.subTest(target=variable), tempfile.TemporaryDirectory() as temporary_directory:
                target = Path(temporary_directory) / (".dsh" if selection == "4" else "assistant root")
                references_subpath = "skills/_references" if selection == "2" else "references"
                references = target / references_subpath
                obsolete = references / "obsolete"
                obsolete.mkdir(parents=True)
                (obsolete / "nested.md").write_text("obsolete", encoding="utf-8")
                (references / "ai-rag.md").write_text("legacy", encoding="utf-8")
                (references / ".custom").write_text("hidden", encoding="utf-8")
                for source in (ROOT / "rules" / "references").rglob("*.md"):
                    (references / source.name).write_text("legacy", encoding="utf-8")
                stale_nested = references / "languages" / "obsolete.md"
                stale_nested.parent.mkdir()
                stale_nested.write_text("obsolete", encoding="utf-8")
                for legacy_path in (
                    "git/git-workflow.md",
                    "git/workflow.md",
                    "frontend/web.md",
                    "backend/api-route-design.md",
                    "backend/reliability.md",
                    "database/access.md",
                ):
                    legacy = references / legacy_path
                    legacy.parent.mkdir(exist_ok=True)
                    legacy.write_text("legacy grouped content", encoding="utf-8")
                (references / "git-workflow.md").write_text("legacy flat path", encoding="utf-8")
                skill = target / "skills" / "personal" / "SKILL.md"
                skill.parent.mkdir(parents=True)
                skill.write_text("personal skill", encoding="utf-8")
                config = target / "config.toml"
                config.write_text("# personal config", encoding="utf-8")
                environment = os.environ.copy()
                environment[variable] = temporary_directory if selection == "4" else str(target)

                result = subprocess.run(
                    ["bash", str(SYNC_SCRIPT)],
                    input=f"1\n{selection}\n",
                    text=True,
                    capture_output=True,
                    check=False,
                    cwd=ROOT,
                    env=environment,
                )

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assert_directory_equal(ROOT / "rules" / "references", references)
                self.assert_agents_file(target, references_subpath=references_subpath)
                self.assertEqual(skill.read_text(encoding="utf-8"), "personal skill")
                self.assertEqual(config.read_text(encoding="utf-8"), "# personal config")

    def test_syncs_rules_to_dsh_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            dsh_root = directory / ".dsh"
            codex_root = directory / ".codex"
            environment = os.environ.copy()
            environment["HOME"] = str(directory)
            environment["CODEX_ROOT"] = str(codex_root)

            result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="1\n4\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("4) dsh -> AGENTS.md + references", result.stderr)
            self.assert_agents_file(dsh_root)
            self.assert_directory_equal(
                ROOT / "rules" / "references", dsh_root / "references"
            )
            self.assertFalse(codex_root.exists())

    def test_dsh_rules_aliases(self) -> None:
        for target in ("deepseek", "deepseek-harness"):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as directory:
                environment = os.environ.copy()
                environment["HOME"] = directory
                result = subprocess.run(
                    ["bash", str(SYNC_SCRIPT)],
                    input=f"rules\n{target}\n",
                    text=True,
                    capture_output=True,
                    check=False,
                    cwd=ROOT,
                    env=environment,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assert_agents_file(Path(directory) / ".dsh")

    def test_syncs_rules_to_antigravity_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            antigravity_root = directory / ".gemini" / "config"
            codex_root = directory / ".codex"
            environment = os.environ.copy()
            environment["ANTIGRAVITY_ROOT"] = str(antigravity_root)
            environment["CODEX_ROOT"] = str(codex_root)

            result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="1\n2\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(
                "2) antigravity -> AGENTS.md + references",
                result.stderr,
            )
            self.assert_agents_file(
                antigravity_root, references_subpath="skills/_references"
            )
            self.assertFalse((antigravity_root / "plugin.json").exists())
            self.assertFalse((antigravity_root / "references").exists())
            self.assert_directory_equal(
                ROOT / "rules" / "references",
                antigravity_root / "skills" / "_references",
            )
            self.assertLessEqual(
                (antigravity_root / "AGENTS.md").stat().st_size,
                24_000,
            )
            self.assertFalse(codex_root.exists())

    def test_antigravity_defaults_to_home_gemini_config(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            environment = os.environ.copy()
            environment["HOME"] = str(directory)
            environment.pop("ANTIGRAVITY_ROOT", None)

            result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="rules\nantigravity\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            target = directory / ".gemini" / "config"
            self.assert_agents_file(target, references_subpath="skills/_references")
            self.assert_directory_equal(
                ROOT / "rules" / "references", target / "skills" / "_references"
            )
            self.assertEqual(
                sorted(path.name for path in target.iterdir()),
                ["AGENTS.md", "skills"],
            )
            self.assertEqual(
                sorted(path.name for path in (target / "skills").iterdir()),
                ["_references"],
            )

    def test_antigravity_rules_alias_agy(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            target = Path(temporary_directory) / "config"
            environment = os.environ.copy()
            environment["ANTIGRAVITY_ROOT"] = str(target)

            result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="rules\nagy\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assert_agents_file(target, references_subpath="skills/_references")

    def test_antigravity_skills_sync_preserves_rules_references(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            target = Path(temporary_directory) / "config"
            environment = os.environ.copy()
            environment["ANTIGRAVITY_ROOT"] = str(target)

            rules_result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="1\n2\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )
            self.assertEqual(rules_result.returncode, 0, rules_result.stderr)

            skills_result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="2\n2\n1\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )
            self.assertEqual(skills_result.returncode, 0, skills_result.stderr)

            self.assert_directory_equal(
                ROOT / "rules" / "references", target / "skills" / "_references"
            )
            self.assertTrue(
                (target / "skills" / "rename-conversation" / "SKILL.md").is_file()
            )
            self.assertFalse(
                (target / "skills" / "_references" / "SKILL.md").exists()
            )

    def test_rejects_blank_antigravity_root(self) -> None:
        environment = os.environ.copy()
        environment["ANTIGRAVITY_ROOT"] = "   "

        for label, input_text in (("rules", "1\n2\n"), ("skills", "2\n2\n1\n")):
            with self.subTest(flow=label):
                result = subprocess.run(
                    ["bash", str(SYNC_SCRIPT)],
                    input=input_text,
                    text=True,
                    capture_output=True,
                    check=False,
                    cwd=ROOT,
                    env=environment,
                )

                self.assertEqual(result.returncode, 1)
                self.assertIn(
                    "ANTIGRAVITY_ROOT cannot be empty.", result.stderr
                )

    def test_qoder_cn_defaults_to_home_dot_qoder_cn(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            environment = os.environ.copy()
            environment["HOME"] = str(directory)
            environment.pop("QODER_CN_ROOT", None)

            result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="rules\nqoder-cn\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            target = directory / ".qoder-cn"
            self.assert_agents_file(target)
            self.assert_directory_equal(
                ROOT / "rules" / "references", target / "references"
            )
            self.assertEqual(list(directory.iterdir()), [target])

    def test_rejects_blank_qoder_cn_root(self) -> None:
        environment = os.environ.copy()
        environment["QODER_CN_ROOT"] = "   "

        result = subprocess.run(
            ["bash", str(SYNC_SCRIPT)],
            input="1\n7\n",
            text=True,
            capture_output=True,
            check=False,
            cwd=ROOT,
            env=environment,
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("QODER_CN_ROOT cannot be empty.", result.stderr)

    def test_workbuddy_defaults_to_home_dot_workbuddy(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            environment = os.environ.copy()
            environment["HOME"] = str(directory)
            environment.pop("WORKBUDDY_ROOT", None)

            result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="1\n5\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            workbuddy_root = directory / ".workbuddy"
            self.assert_agents_file(workbuddy_root)
            self.assertTrue((workbuddy_root / "references").is_dir())

    def test_rejects_empty_workbuddy_root(self) -> None:
        environment = os.environ.copy()
        environment["WORKBUDDY_ROOT"] = "   "

        result = subprocess.run(
            ["bash", str(SYNC_SCRIPT)],
            input="1\n5\n",
            text=True,
            capture_output=True,
            check=False,
            cwd=ROOT,
            env=environment,
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("WORKBUDDY_ROOT cannot be empty.", result.stderr)

    def test_ignores_ungrouped_skills_before_sync(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory).resolve()
            script = directory / "sync-agents.sh"
            script.write_bytes(SYNC_SCRIPT.read_bytes())
            for name in ("rules", "configs"):
                (directory / name).symlink_to(ROOT / name, target_is_directory=True)
            skills = directory / "skills"
            (skills / "_shared").mkdir(parents=True)
            (skills / "general").mkdir()
            (skills / "ungrouped").mkdir()
            (skills / "ungrouped" / "SKILL.md").touch()
            target = directory / "target"

            result = subprocess.run(
                ["/bin/bash", str(script)],
                input="skills\n1\n1\n",
                text=True,
                capture_output=True,
                env={**os.environ, "CODEX_ROOT": str(target)},
                timeout=10,
            )

            self.assertEqual(result.returncode, 1)
            self.assertIn(
                f"No compatible skills found for codex under: {skills}", result.stderr
            )
            self.assertFalse(target.exists())

    def test_syncs_only_the_skill_selected_by_menu_number(self) -> None:
        source_skills = ROOT / "skills"
        skills = [entry.parent for entry in source_skills.glob("codex/*/SKILL.md")]
        skills.extend(
            entry.parent
            for entry in source_skills.glob("general/*/SKILL.md")
            if entry.parent.name != "create-worktree"
        )
        # The former flat layout sorted sibling paths, so numbering followed skill names.
        skills.sort(key=lambda skill: skill.name)
        self.assertTrue(skills)
        for menu_number, skill in enumerate(skills, start=2):
            with self.subTest(skill=skill.name), tempfile.TemporaryDirectory() as temporary_directory:
                target = Path(temporary_directory) / "assistant root"
                environment = os.environ.copy()
                environment["CODEX_ROOT"] = str(target)
                environment["LC_ALL"] = "C"

                result = subprocess.run(
                    ["bash", str(SYNC_SCRIPT)],
                    input=f"2\n1\n{menu_number}\n",
                    text=True,
                    capture_output=True,
                    check=False,
                    cwd=ROOT,
                    env=environment,
                    timeout=10,
                )

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"{menu_number}) {skill.name}", result.stderr)
                self.assertNotRegex(result.stderr, r"\d+\) create-worktree(?:\s|$)")
                target_skills = target / "skills"
                self.assertEqual(
                    sorted(path.name for path in target_skills.iterdir()),
                    sorted(["_shared", skill.name]),
                )
                self.assert_directory_equal(skill, target_skills / skill.name)
                self.assert_directory_equal(
                    source_skills / "_shared", target_skills / "_shared"
                )

    def test_pr_mr_workflow_installs_standalone_with_reachable_references(self) -> None:
        skills = ROOT / "skills"
        retired = {"create-pr-or-mr", "commit-and-merge-pr", "pr-workflow"}
        for host, variable, selection in (
            ("codex", "CODEX_ROOT", "1"),
            ("antigravity", "ANTIGRAVITY_ROOT", "2"),
        ):
            with self.subTest(host=host), tempfile.TemporaryDirectory() as temp:
                target = Path(temp) / "assistant root"
                names = sorted(
                    entry.parent.name
                    for group in ("general", host)
                    for entry in (skills / group).glob("*/SKILL.md")
                    if host != "codex" or entry.parent.name != "create-worktree"
                )
                self.assertTrue(retired.isdisjoint(names))
                self.assertIn("commit-helper", names)
                number = names.index("pr-mr-workflow") + 2
                result = subprocess.run(
                    ["bash", str(SYNC_SCRIPT)],
                    input=f"skills\n{selection}\n{number}\n",
                    text=True,
                    capture_output=True,
                    cwd=ROOT,
                    env={**os.environ, variable: str(target), "LC_ALL": "C"},
                    timeout=10,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                installed = target / "skills" / "pr-mr-workflow"
                self.assertEqual(
                    {path.name for path in installed.parent.iterdir()},
                    {"pr-mr-workflow", "_shared"},
                )
                self.assert_shared_skill_references(skills / "general/pr-mr-workflow", installed)
                entry = (installed / "SKILL.md").read_text(encoding="utf-8")
                links = set(re.findall(r"\]\((references/[^)]+\.md)\)", entry))
                self.assertEqual(
                    links,
                    {
                        "references/drafting.md",
                        "references/publishing.md",
                        "references/merging.md",
                        "references/platforms/github.md",
                        "references/platforms/gitlab.md",
                    },
                )
                for link in links:
                    self.assertTrue((installed / link).is_file(), link)
                for script in (
                    installed / "scripts/push-reviewed-branch.sh",
                    installed.parent / "_shared/fetch-remote-base.sh",
                ):
                    self.assertTrue(script.is_file(), script)
                    subprocess.run(["bash", "-n", str(script)], check=True)
                metadata = yaml.safe_load(
                    (installed / "agents/openai.yaml").read_text(encoding="utf-8"),
                )
                self.assertIn("$pr-mr-workflow", metadata["interface"]["default_prompt"])

    def test_syncs_all_compatible_skills_to_each_target(self) -> None:
        targets = {
            "codex": "CODEX_ROOT",
            "antigravity": "ANTIGRAVITY_ROOT",
            "opencode": "OPENCODE_ROOT",
            "dsh": None,
            "workbuddy": "WORKBUDDY_ROOT",
            "zcode": "ZCODE_ROOT",
            "qoder-cn": "QODER_CN_ROOT",
        }
        expected_menu = "\n".join(
            f"{number}) {option}"
            for number, option in enumerate([*targets, "all", "exit"], start=1)
        )
        source_skills = ROOT / "skills"
        general_directories = [
            entry.parent for entry in (source_skills / "general").glob("*/SKILL.md")
        ]
        codex_directories = [
            entry.parent for entry in (source_skills / "codex").glob("*/SKILL.md")
        ]
        antigravity_directories = [
            entry.parent
            for entry in (source_skills / "antigravity").glob("*/SKILL.md")
        ]
        self.assertIn("rename-chat", {p.name for p in codex_directories})
        self.assertIn("codex-create-worktree", {p.name for p in codex_directories})
        self.assertIn("create-worktree", {p.name for p in general_directories})
        self.assertIn("rename-conversation", {p.name for p in antigravity_directories})
        self.assertNotIn("rename-chat", {p.name for p in general_directories})
        self.assertNotIn("rename-conversation", {p.name for p in general_directories})

        for menu_number, target in enumerate(targets, start=1):
            with (
                self.subTest(target=target),
                tempfile.TemporaryDirectory() as temporary_directory,
            ):
                directory = Path(temporary_directory)
                environment = {
                    **os.environ,
                    "HOME": str(directory),
                    "COLUMNS": "200",
                }
                target_roots = {"dsh": directory / ".dsh"}
                for name, variable in targets.items():
                    if variable:
                        target_roots[name] = directory / "configured" / name
                        environment[variable] = str(target_roots[name])

                result = subprocess.run(
                    ["bash", str(SYNC_SCRIPT)],
                    input=f"2\n{menu_number}\n1\n",
                    text=True,
                    capture_output=True,
                    env=environment,
                    timeout=10,
                )

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(expected_menu + "\n", result.stderr)
                self.assertEqual(
                    {name for name, root in target_roots.items() if root.exists()},
                    {target},
                )
                target_skills = target_roots[target] / "skills"
                compatible = list(general_directories)
                if target == "codex":
                    compatible.remove(source_skills / "general/create-worktree")
                    compatible.extend(codex_directories)
                elif target == "antigravity":
                    compatible.extend(antigravity_directories)
                self.assertEqual(
                    {path.name for path in target_skills.iterdir()},
                    {"_shared", *(path.name for path in compatible)},
                )
                if target == "codex":
                    self.assertIn("rename-chat", result.stderr)
                    self.assertNotIn("rename-conversation", result.stderr)
                elif target == "antigravity":
                    self.assertIn("rename-conversation", result.stderr)
                    self.assertNotIn("rename-chat", result.stderr)
                else:
                    self.assertNotIn("rename-chat", result.stderr)
                    self.assertNotIn("rename-conversation", result.stderr)
                self.assert_directory_equal(
                    source_skills / "_shared", target_skills / "_shared"
                )
                for source_skill in compatible:
                    installed_skill = target_skills / source_skill.name
                    self.assert_directory_equal(source_skill, installed_skill)
                    self.assert_shared_skill_references(source_skill, installed_skill)

    def test_syncs_single_antigravity_skill_by_menu_number(self) -> None:
        source_skills = ROOT / "skills"
        skills = [entry.parent for entry in source_skills.glob("antigravity/*/SKILL.md")]
        skills.extend(
            entry.parent for entry in source_skills.glob("general/*/SKILL.md")
        )
        skills.sort(key=lambda skill: skill.name)
        target_skill = source_skills / "antigravity" / "rename-conversation"
        menu_number = skills.index(target_skill) + 2

        with tempfile.TemporaryDirectory() as temporary_directory:
            target = Path(temporary_directory) / "antigravity root"
            environment = os.environ.copy()
            environment["ANTIGRAVITY_ROOT"] = str(target)
            environment["LC_ALL"] = "C"

            result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input=f"2\n2\n{menu_number}\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
                timeout=10,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(f"{menu_number}) rename-conversation", result.stderr)
            target_skills = target / "skills"
            self.assertEqual(
                sorted(path.name for path in target_skills.iterdir()),
                ["_shared", "rename-conversation"],
            )
            self.assert_directory_equal(
                target_skill, target_skills / "rename-conversation"
            )
            self.assert_directory_equal(
                source_skills / "_shared", target_skills / "_shared"
            )

    def test_rejects_duplicate_antigravity_skill_before_sync(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            script = directory / "sync-agents.sh"
            script.write_bytes(SYNC_SCRIPT.read_bytes())
            for name in ("rules", "configs"):
                (directory / name).symlink_to(ROOT / name, target_is_directory=True)
            skills = directory / "skills"
            (skills / "_shared").mkdir(parents=True)
            for parent in (skills / "general", skills / "antigravity"):
                skill = parent / "duplicate"
                skill.mkdir(parents=True)
                (skill / "SKILL.md").touch()
            target = directory / "target"

            result = subprocess.run(
                ["/bin/bash", str(script)],
                input="skills\n2\n1\n",
                text=True,
                capture_output=True,
                env={**os.environ, "ANTIGRAVITY_ROOT": str(target)},
                timeout=10,
            )

            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn(
                "Duplicate skill name across skills/general/ and skills/antigravity/: duplicate",
                result.stderr,
            )
            self.assertFalse(target.exists())

    def test_rejects_duplicate_codex_skill_before_sync(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            script = directory / "sync-agents.sh"
            script.write_bytes(SYNC_SCRIPT.read_bytes())
            for name in ("rules", "configs"):
                (directory / name).symlink_to(ROOT / name, target_is_directory=True)
            skills = directory / "skills"
            (skills / "_shared").mkdir(parents=True)
            for parent in (skills / "general", skills / "codex"):
                skill = parent / "duplicate"
                skill.mkdir(parents=True)
                (skill / "SKILL.md").touch()
            target = directory / "target"

            result = subprocess.run(
                ["/bin/bash", str(script)],
                input="skills\n1\n1\n",
                text=True,
                capture_output=True,
                env={**os.environ, "CODEX_ROOT": str(target)},
                timeout=10,
            )

            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn(
                "Duplicate skill name across skills/general/ and skills/codex/: duplicate",
                result.stderr,
            )
            self.assertFalse(target.exists())

    def test_syncs_rules_to_opencode_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            opencode_root = directory / ".config" / "opencode"
            codex_root = directory / ".codex"
            workbuddy_root = directory / ".workbuddy"
            environment = os.environ.copy()
            environment["OPENCODE_ROOT"] = str(opencode_root)
            environment["CODEX_ROOT"] = str(codex_root)
            environment["WORKBUDDY_ROOT"] = str(workbuddy_root)

            result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="1\n3\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(
                "3) opencode -> AGENTS.md + references", result.stderr
            )
            self.assert_agents_file(opencode_root)

            source_references = ROOT / "rules" / "references"
            target_references = opencode_root / "references"
            self.assert_directory_equal(source_references, target_references)

            self.assertFalse(codex_root.exists())
            self.assertFalse(workbuddy_root.exists())

    def test_syncs_opencode_config_to_opencode_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            opencode_root = directory / ".config" / "opencode"
            environment = os.environ.copy()
            environment["OPENCODE_ROOT"] = str(opencode_root)

            result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="3\n2\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("2) opencode -> opencode.jsonc", result.stderr)
            self.assertEqual(
                (opencode_root / "opencode.jsonc").read_bytes(),
                (ROOT / "configs" / "opencode" / "opencode.jsonc").read_bytes(),
            )

    def test_syncs_antigravity_config_to_antigravity_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            antigravity_root = directory / ".gemini" / "config"
            antigravity_root.mkdir(parents=True)
            (antigravity_root / "config.json").write_text(
                '{"plugins":{"swarm":{"enabled":true}},"userSettings":{"fontSize":16,"remoteControlHostname":"local-host"}}\n',
                encoding="utf-8",
            )
            (antigravity_root / "mcp_config.json").write_text(
                '{"mcpServers":{"old":{}}}\n',
                encoding="utf-8",
            )
            environment = os.environ.copy()
            environment["ANTIGRAVITY_ROOT"] = str(antigravity_root)

            result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="3\n3\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(
                "3) antigravity -> config.json + mcp_config.json", result.stderr
            )
            mcp_text = (antigravity_root / "mcp_config.json").read_text(
                encoding="utf-8"
            )
            self.assertNotIn("//", mcp_text)
            self.assertIn("chrome-devtools-mcp", mcp_text)
            self.assertIn("--autoConnect", mcp_text)
            self.assertTrue((antigravity_root / "config.json.backup").is_file())
            merged_config = (antigravity_root / "config.json").read_text(
                encoding="utf-8"
            )
            self.assertIn('"remoteControlHostname": "local-host"', merged_config)
            self.assertIn('"fontSize": 12', merged_config)
            self.assertIn('"swarm"', merged_config)

    def test_aborts_when_stdin_closes_at_any_menu(self) -> None:
        cases = {
            "content": "",
            "rules target": "1\n",
            "config target": "3\n",
            "skill target": "2\n",
            "skill selection": "2\n1\n",
        }

        for label, input_text in cases.items():
            with self.subTest(menu=label), tempfile.TemporaryDirectory() as temporary_directory:
                environment = os.environ.copy()
                environment["CODEX_ROOT"] = str(Path(temporary_directory) / ".codex")
                environment["WORKBUDDY_ROOT"] = str(
                    Path(temporary_directory) / ".workbuddy"
                )
                environment["OPENCODE_ROOT"] = str(
                    Path(temporary_directory) / ".config" / "opencode"
                )
                environment["ZCODE_ROOT"] = str(Path(temporary_directory) / ".zcode")
                environment["QODER_CN_ROOT"] = str(
                    Path(temporary_directory) / ".qoder-cn"
                )
                environment["ANTIGRAVITY_ROOT"] = str(
                    Path(temporary_directory) / ".gemini" / "config"
                )

                result = subprocess.run(
                    ["bash", str(SYNC_SCRIPT)],
                    input=input_text,
                    text=True,
                    capture_output=True,
                    check=False,
                    cwd=ROOT,
                    env=environment,
                )

                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(
                    "Standard input is closed (EOF); aborting.", result.stderr
                )

    def test_syncs_rules_to_all_targets(self) -> None:
        targets = {
            "codex": ("CODEX_ROOT", "references"),
            "antigravity": ("ANTIGRAVITY_ROOT", "skills/_references"),
            "opencode": ("OPENCODE_ROOT", "references"),
            "dsh": (None, "references"),
            "workbuddy": ("WORKBUDDY_ROOT", "references"),
            "zcode": ("ZCODE_ROOT", "references"),
            "qoder-cn": ("QODER_CN_ROOT", "references"),
        }
        for label, input_text in (("menu number", "1\n8\n"), ("name", "rules\nall\n")):
            with (
                self.subTest(selection=label),
                tempfile.TemporaryDirectory() as temporary_directory,
            ):
                directory = Path(temporary_directory)
                environment = {**os.environ, "HOME": str(directory)}
                target_roots = {"dsh": directory / ".dsh"}
                for name, (variable, _) in targets.items():
                    if variable:
                        target_roots[name] = directory / "configured" / name
                        environment[variable] = str(target_roots[name])

                result = subprocess.run(
                    ["bash", str(SYNC_SCRIPT)],
                    input=input_text,
                    text=True,
                    capture_output=True,
                    check=False,
                    cwd=ROOT,
                    env=environment,
                    timeout=15,
                )

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("8) all -> sync all rules targets", result.stderr)
                for name, (_, references_subpath) in targets.items():
                    root = target_roots[name]
                    self.assert_agents_file(root, references_subpath=references_subpath)
                    self.assert_directory_equal(
                        ROOT / "rules" / "references", root / references_subpath
                    )

        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            codex_root = directory / "codex"
            environment = {
                **os.environ,
                "HOME": str(directory),
                "CODEX_ROOT": str(codex_root),
                "QODER_CN_ROOT": "   ",
            }
            failed = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="1\n8\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
                timeout=10,
            )
            self.assertEqual(failed.returncode, 1)
            self.assertIn("QODER_CN_ROOT cannot be empty.", failed.stderr)
            self.assertFalse(codex_root.exists())

    def test_syncs_skills_to_all_targets(self) -> None:
        targets = {
            "codex": "CODEX_ROOT",
            "antigravity": "ANTIGRAVITY_ROOT",
            "opencode": "OPENCODE_ROOT",
            "dsh": None,
            "workbuddy": "WORKBUDDY_ROOT",
            "zcode": "ZCODE_ROOT",
            "qoder-cn": "QODER_CN_ROOT",
        }
        source_skills = ROOT / "skills"
        general_directories = [
            entry.parent for entry in (source_skills / "general").glob("*/SKILL.md")
        ]
        codex_directories = [
            entry.parent for entry in (source_skills / "codex").glob("*/SKILL.md")
        ]
        antigravity_directories = [
            entry.parent
            for entry in (source_skills / "antigravity").glob("*/SKILL.md")
        ]

        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            environment = {**os.environ, "HOME": str(directory), "COLUMNS": "200"}
            target_roots = {"dsh": directory / ".dsh"}
            for name, variable in targets.items():
                if variable:
                    target_roots[name] = directory / "configured" / name
                    environment[variable] = str(target_roots[name])

            result = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="2\n8\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
                timeout=20,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            for name, root in target_roots.items():
                target_skills = root / "skills"
                compatible = list(general_directories)
                if name == "codex":
                    compatible.remove(source_skills / "general/create-worktree")
                    compatible.extend(codex_directories)
                elif name == "antigravity":
                    compatible.extend(antigravity_directories)
                self.assertEqual(
                    {path.name for path in target_skills.iterdir()},
                    {"_shared", *(path.name for path in compatible)},
                )
                self.assert_directory_equal(
                    source_skills / "_shared", target_skills / "_shared"
                )
                for source_skill in compatible:
                    self.assert_directory_equal(
                        source_skill, target_skills / source_skill.name
                    )

        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            codex_root = directory / "codex"
            environment = {
                **os.environ,
                "HOME": str(directory),
                "CODEX_ROOT": str(codex_root),
                "ANTIGRAVITY_ROOT": "   ",
            }
            failed = subprocess.run(
                ["bash", str(SYNC_SCRIPT)],
                input="2\n8\n",
                text=True,
                capture_output=True,
                check=False,
                cwd=ROOT,
                env=environment,
                timeout=10,
            )
            self.assertEqual(failed.returncode, 1)
            self.assertIn("ANTIGRAVITY_ROOT cannot be empty.", failed.stderr)
            self.assertFalse(codex_root.exists())

    def test_rejects_empty_opencode_root_for_config(self) -> None:
        environment = os.environ.copy()
        environment["OPENCODE_ROOT"] = "   "

        result = subprocess.run(
            ["bash", str(SYNC_SCRIPT)],
            input="3\n2\n",
            text=True,
            capture_output=True,
            check=False,
            cwd=ROOT,
            env=environment,
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("OPENCODE_ROOT cannot be empty.", result.stderr)


if __name__ == "__main__":
    unittest.main()
