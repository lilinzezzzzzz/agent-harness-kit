from __future__ import annotations

import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
import urllib.error
from pathlib import Path
from typing import Any
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = (
    ROOT
    / "skills"
    / "antigravity"
    / "rename-worktree-chat"
    / "scripts"
    / "conversation_title.py"
)


def _load_module():
    spec = importlib.util.spec_from_file_location("conversation_title", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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


def _init_repo_with_commit(path: Path, branch: str = "main") -> None:
    path.mkdir(parents=True, exist_ok=True)
    _git(path, "init", "-b", branch)
    _git(path, "config", "user.name", "Test User")
    _git(path, "config", "user.email", "test@example.com")
    (path / "README.md").write_text("hello\n", encoding="utf-8")
    _git(path, "add", "README.md")
    _git(path, "commit", "-m", "initial commit")


class _FakeHTTPResponse:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> _FakeHTTPResponse:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        return None


class ConversationTitleInspectTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()

    def test_inspect_primary_and_linked_worktrees(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            primary = base / "repo"
            _init_repo_with_commit(primary, branch="main")
            nested = primary / "sub" / "dir"
            nested.mkdir(parents=True)

            primary_info = self.mod.inspect_workspace(nested)
            self.assertTrue(primary_info["is_git_repo"])
            self.assertEqual(primary_info["worktree_type"], "primary")
            self.assertEqual(primary_info["worktree_root"], os.path.realpath(primary))
            self.assertEqual(primary_info["branch"], "main")
            self.assertEqual(primary_info["tag"], "primary")
            self.assertFalse(primary_info["is_detached"])
            self.assertTrue(primary_info["has_commits"])

            linked = base / "wt-feature"
            _git(primary, "worktree", "add", "-b", "feat/worktree-tag", str(linked))
            linked_sub = linked / "nested"
            linked_sub.mkdir()

            linked_info = self.mod.inspect_workspace(linked_sub)
            self.assertTrue(linked_info["is_git_repo"])
            self.assertEqual(linked_info["worktree_type"], "linked")
            self.assertEqual(linked_info["worktree_root"], os.path.realpath(linked))
            self.assertEqual(linked_info["branch"], "feat/worktree-tag")
            self.assertEqual(linked_info["tag"], "feat/worktree-tag")
            self.assertFalse(linked_info["is_detached"])

            detached = base / "wt-detached"
            _git(primary, "worktree", "add", "--detach", str(detached))

            detached_info = self.mod.inspect_workspace(detached)
            self.assertEqual(detached_info["worktree_type"], "linked")
            self.assertIsNone(detached_info["branch"])
            self.assertTrue(detached_info["is_detached"])
            self.assertIsNone(detached_info["tag"])
            self.assertEqual(detached_info["tag_reason"], "detached_head")
            self.assertTrue(
                str(detached_info["suggested_fallback_tag"]).startswith("detached-")
            )

    def test_inspect_non_git_and_bare_repository(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            non_git = base / "plain-folder"
            non_git.mkdir()

            non_git_info = self.mod.inspect_workspace(non_git)
            self.assertFalse(non_git_info["is_git_repo"])
            self.assertEqual(non_git_info["worktree_type"], "not_git")
            self.assertIsNone(non_git_info["tag"])
            self.assertEqual(non_git_info["tag_reason"], "not_a_git_repository")
            self.assertEqual(non_git_info["suggested_fallback_tag"], "plain-folder")

            bare = base / "bare.git"
            bare.mkdir()
            _git(bare, "init", "--bare")

            bare_info = self.mod.inspect_workspace(bare)
            self.assertTrue(bare_info["is_git_repo"])
            self.assertEqual(bare_info["worktree_type"], "bare")
            self.assertIsNone(bare_info["tag"])
            self.assertEqual(bare_info["tag_reason"], "bare_repository")

    def test_inspect_unborn_linked_worktree_preserves_branch_tag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            primary = base / "repo"
            _init_repo_with_commit(primary, branch="main")
            orphan_wt = base / "wt-orphan"
            _git(primary, "worktree", "add", "--orphan", "-b", "docs/orphan", str(orphan_wt))

            info = self.mod.inspect_workspace(orphan_wt)
            self.assertEqual(info["worktree_type"], "linked")
            self.assertEqual(info["branch"], "docs/orphan")
            self.assertEqual(info["tag"], "docs/orphan")
            self.assertFalse(info["has_commits"])
            self.assertFalse(info["is_detached"])


class ConversationTitleServiceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()

    def _base_env(self) -> dict[str, str]:
        return {
            "ANTIGRAVITY_LS_ADDRESS": "localhost:59306",
            "ANTIGRAVITY_CSRF_TOKEN": "csrf-secret-token",
            "ANTIGRAVITY_CONVERSATION_ID": "conv-123",
            "ANTIGRAVITY_PROJECT_ID": "proj-456",
        }

    def test_get_and_root_resolution(self) -> None:
        calls: list[tuple[str, dict[str, str], dict[str, Any]]] = []

        def fake_urlopen(request: Any, timeout: int = 15) -> _FakeHTTPResponse:
            body = json.loads(request.data.decode("utf-8"))
            calls.append((request.full_url, dict(request.header_items()), body))
            cid = body["conversationId"]
            if cid == "conv-123":
                return _FakeHTTPResponse(
                    {
                        "id": "conv-123",
                        "metadata": {
                            "projectId": "proj-456",
                            "parentConversationId": "conv-root",
                            "rootConversationId": "conv-root",
                        },
                        "annotations": {"title": "Child"},
                        "state": {"summary": "Child summary"},
                    }
                )
            return _FakeHTTPResponse(
                {
                    "id": "conv-root",
                    "metadata": {
                        "projectId": "proj-456",
                        "rootConversationId": "conv-root",
                    },
                    "annotations": {"title": "[primary] 原标题"},
                    "state": {"summary": "Root summary"},
                }
            )

        with (
            mock.patch.dict(os.environ, self._base_env(), clear=False),
            mock.patch.object(self.mod.urllib.request, "urlopen", side_effect=fake_urlopen),
        ):
            stdout = io.StringIO()
            with mock.patch("sys.stdout", stdout):
                code = self.mod.main(["get", "--root"])

        self.assertEqual(code, 0)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result["conversation_id"], "conv-root")
        self.assertEqual(result["title"], "[primary] 原标题")
        self.assertEqual(result["resolved_from_child"], "conv-123")
        self.assertEqual(len(calls), 2)
        self.assertEqual(
            calls[0][0],
            "http://localhost:59306/product.v1.ConversationService/GetConversation",
        )
        headers = {k.lower(): v for k, v in calls[0][1].items()}
        self.assertEqual(headers["connect-protocol-version"], "1")
        self.assertEqual(headers["x-antigravity-csrf-token"], "csrf-secret-token")

    def test_set_updates_title_and_is_idempotent_when_unchanged(self) -> None:
        current_title = "旧标题"
        update_calls = 0

        def fake_urlopen(request: Any, timeout: int = 15) -> _FakeHTTPResponse:
            nonlocal current_title, update_calls
            body = json.loads(request.data.decode("utf-8"))
            if request.full_url.endswith("/GetConversation"):
                return _FakeHTTPResponse(
                    {
                        "id": body["conversationId"],
                        "annotations": {"title": current_title},
                        "state": {"summary": "Summary"},
                    }
                )
            if request.full_url.endswith("/UpdateConversation"):
                update_calls += 1
                current_title = body["annotations"]["title"]
                return _FakeHTTPResponse(
                    {
                        "id": body["conversationId"],
                        "annotations": {"title": current_title},
                    }
                )
            raise AssertionError(f"Unexpected URL: {request.full_url}")

        with (
            mock.patch.dict(os.environ, self._base_env(), clear=False),
            mock.patch.object(self.mod.urllib.request, "urlopen", side_effect=fake_urlopen),
        ):
            out1 = io.StringIO()
            with mock.patch("sys.stdout", out1):
                code1 = self.mod.main(["set", "--title", "[feat/login] 修复登录校验"])
            self.assertEqual(code1, 0)
            res1 = json.loads(out1.getvalue())
            self.assertTrue(res1["changed"])
            self.assertTrue(res1["verified"])
            self.assertEqual(res1["previous_title"], "旧标题")
            self.assertEqual(res1["title"], "[feat/login] 修复登录校验")
            self.assertEqual(update_calls, 1)

            out2 = io.StringIO()
            with mock.patch("sys.stdout", out2):
                code2 = self.mod.main(["set", "--title", "[feat/login] 修复登录校验"])
            self.assertEqual(code2, 0)
            res2 = json.loads(out2.getvalue())
            self.assertFalse(res2["changed"])
            self.assertTrue(res2["verified"])
            self.assertEqual(update_calls, 1)

    def test_sandbox_403_reports_clear_guidance(self) -> None:
        err = urllib.error.HTTPError(
            url="http://localhost:59306/product.v1.ConversationService/GetConversation",
            code=403,
            msg="Forbidden",
            hdrs={},  # type: ignore[arg-type]
            fp=io.BytesIO(b"Port 59306 not allowed for HTTP"),
        )
        with (
            mock.patch.dict(os.environ, self._base_env(), clear=False),
            mock.patch.object(self.mod.urllib.request, "urlopen", side_effect=err),
        ):
            stderr = io.StringIO()
            with mock.patch("sys.stderr", stderr):
                code = self.mod.main(["get"])

        self.assertEqual(code, 1)
        self.assertIn("blocked by terminal sandbox", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
