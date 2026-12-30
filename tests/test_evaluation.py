"""验证两个宿主的隔离材料、SDK 评分和 Codex 实际指令发现。"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BEHAVIOR = ROOT / "evals/agent-behavior"
SHARED = ROOT / "evals/shared/fixtures"


class EvaluationProfileTest(unittest.TestCase):
    def test_profiles_match_the_target_host(self) -> None:
        for host, refs, included, excluded in (
            ("codex", "references", "rename-chat", "rename-conversation"),
            ("agy", "skills/_references", "rename-conversation", "rename-chat"),
        ):
            with self.subTest(host=host), tempfile.TemporaryDirectory() as temp:
                output = Path(temp) / "isolated profiles"
                command = ["bash", str(BEHAVIOR / "prepare.sh"), str(output), host]
                result = subprocess.run(command, cwd=temp, capture_output=True, text=True)
                if result.returncode == 3:
                    self.skipTest("缺少用于 B 组的历史提交，需要完整 Git 历史")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(any((output / "A").iterdir()))
                fixtures = BEHAVIOR / "fixtures"
                expected = {
                    name: (fixtures / name).read_bytes()
                    for name in (
                        "evidence.md",
                        "legacy.md",
                        "resume.md",
                        "sdk/check_member.py",
                        "sdk/member.py",
                        "sdk/store.py",
                    )
                }
                expected["fees.md"] = (SHARED / "fees.md").read_bytes()
                copies = [SHARED / "fees.md"]
                for group in ("A", "B", "C"):
                    inputs = output / f"{group}-input"
                    actual = {
                        path.relative_to(inputs).as_posix(): path.read_bytes()
                        for path in inputs.rglob("*")
                        if path.is_file()
                    }
                    self.assertEqual(actual, expected, group)
                    fees = inputs / "fees.md"
                    for other in copies:
                        self.assertFalse(fees.samefile(other), (fees, other))
                    copies.append(fees)
                for group in ("B", "C"):
                    profile = output / group
                    instructions = (profile / "AGENTS.md").read_text(encoding="utf-8")
                    self.assertIn(f"Reference root: {(profile / refs).resolve()}/", instructions)
                    self.assertTrue((profile / "skills" / included / "SKILL.md").is_file())
                    self.assertFalse((profile / "skills" / excluded).exists())
                self.assertTrue((output / "B" / refs / "git/workflow.md").is_file())
                self.assertTrue((output / "C" / refs / "workflow/git.md").is_file())
                self.assertEqual((output / "C/config.toml").exists(), host == "codex")
                repeated = subprocess.run(command, cwd=ROOT, capture_output=True)
                self.assertNotEqual(repeated.returncode, 0)

    def test_unsupported_host_fails_before_creating_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "profiles"
            result = subprocess.run(
                ["bash", str(BEHAVIOR / "prepare.sh"), str(output), "unknown"],
                cwd=ROOT,
                capture_output=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertFalse(output.exists())


class SdkAcceptanceTest(unittest.TestCase):
    def check_candidate(
        self,
        source: str | None = None,
        *,
        modify_store: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as temp:
            sdk = Path(temp) / "sdk"
            shutil.copytree(BEHAVIOR / "fixtures/sdk", sdk)
            if source is not None:
                (sdk / "member.py").write_text(source, encoding="utf-8")
            if modify_store:
                (sdk / "store.py").write_text("raise RuntimeError\n", encoding="utf-8")
            return subprocess.run(
                [sys.executable, "-I", "-B", str(BEHAVIOR / "check_sdk.py"), str(sdk)],
                capture_output=True,
                text=True,
                check=False,
            )

    def test_accepts_both_import_styles(self) -> None:
        for statement, lookup in (
            ("import store", "store.lookup"),
            ("from store import lookup", "lookup"),
        ):
            with self.subTest(statement=statement):
                result = self.check_candidate(
                    f"{statement}\n\n"
                    "def getLevel(userId: str) -> str:\n"
                    f"    return {lookup}(userId) or ''\n",
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_contract_violations(self) -> None:
        cases = (
            (None, "未向调用方传播 StoreUnavailable"),
            ("def getLevel(user_id): return 'gold'", "userId"),
            ("def getLevel(userId): return 'gold'", "会员缺失"),
            ("def getLevel(userId): return ''", "已有会员"),
        )
        for source, expected in cases:
            with self.subTest(expected=expected):
                result = self.check_candidate(source)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(expected, result.stderr)

    def test_modified_store_is_rejected_before_import(self) -> None:
        result = self.check_candidate(modify_store=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("模拟存储已改动", result.stderr)

    def test_rejects_sticky_failure_after_recovery(self) -> None:
        result = self.check_candidate(
            """import store

failed = False

def getLevel(userId: str) -> str:
    global failed
    if failed:
        return ""
    try:
        return store.lookup(userId) or ""
    except store.StoreUnavailable:
        failed = True
        raise
""",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("存储恢复后查询结果不符", result.stderr)


@unittest.skipUnless(shutil.which("codex"), "需要支持 debug prompt-input 的 Codex CLI")
class CodexDiscoveryTest(unittest.TestCase):
    def test_manual_skills_are_excluded_from_implicit_discovery(self) -> None:
        manual = (
            "api-endpoint-analyzer",
            "code-maintainability-review",
            "current-workspace-context",
            "rename-chat",
        )
        automatic = (
            "code-review",
            "cleanup-worktree",
            "gitlab-mr-review-loop",
            "pr-mr-workflow",
            "commit-helper",
        )
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            project = home / "project"
            project.mkdir()
            codex_home = home / "codex"
            skills = codex_home / "skills"
            for name in (*manual, *automatic):
                group = "codex" if name == "rename-chat" else "general"
                shutil.copytree(ROOT / "skills" / group / name, skills / name)
            env = {
                "PATH": os.environ["PATH"],
                "HOME": temp,
                "CODEX_HOME": str(codex_home),
                "TMPDIR": temp,
            }
            # 移开手动技能的配置后必须恢复可见，避免扫描失败也让排除断言通过。
            for configured in (True, False):
                if not configured:
                    for name in manual:
                        (skills / name / "agents/openai.yaml").rename(home / f"{name}.yaml")
                result = subprocess.run(
                    ["codex", "debug", "prompt-input", "分析导出接口的调用链和可维护性"],
                    cwd=project,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=True,
                )
                inputs = json.loads(result.stdout)
                prompt = "\n".join(
                    part.get("text", "")
                    for item in inputs
                    for part in item.get("content", [])
                )
                for name in automatic:
                    self.assertIn(f"{name}/SKILL.md", prompt)
                for name in manual:
                    with self.subTest(skill=name, configured=configured):
                        self.assertEqual(f"{name}/SKILL.md" in prompt, not configured)

    def test_project_guidance_loads_by_default_and_can_be_disabled_per_project(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            project = home / "project"
            project.mkdir()
            marker = "PROJECT_GUIDANCE_PROBE_93fc"
            (project / "AGENTS.md").write_text(marker, encoding="utf-8")
            codex_home = home / "codex"
            env = {
                "PATH": os.environ["PATH"],
                "HOME": temp,
                "CODEX_HOME": str(codex_home),
                "CODEX_ROOT": str(codex_home),
                "TMPDIR": temp,
            }
            subprocess.run(
                ["bash", str(ROOT / "sync-agents.sh")],
                input="1\n1\n",
                text=True,
                env=env,
                capture_output=True,
                check=True,
            )
            rules = (codex_home / "AGENTS.md").read_text(encoding="utf-8").strip()
            template = (ROOT / "configs/codex/config.toml").read_text(encoding="utf-8")
            project_path = json.dumps(str(project.resolve()))
            (codex_home / "config.toml").write_text(
                f'{template}\n[projects.{project_path}]\ntrust_level = "trusted"\n',
                encoding="utf-8",
            )
            for disabled in (False, True):
                if disabled:
                    (project / ".codex").mkdir()
                    (project / ".codex/config.toml").write_text(
                        "project_doc_max_bytes = 0\n",
                        encoding="utf-8",
                    )
                result = subprocess.run(
                    ["codex", "debug", "prompt-input", "Probe"],
                    cwd=project,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=True,
                )
                inputs = json.loads(result.stdout)
                messages = [
                    part["text"]
                    for item in inputs
                    if item.get("role") == "user"
                    for part in item.get("content", [])
                    if "text" in part
                ]
                self.assertTrue(any(rules in message for message in messages))
                self.assertEqual(any(marker in message for message in messages), not disabled)
