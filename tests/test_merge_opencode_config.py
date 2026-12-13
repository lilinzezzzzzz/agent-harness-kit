"""通过真实同步入口验证 OpenCode 的受管边界。"""

import fcntl
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from merge_antigravity_config import _parse_json_object  # noqa: E402
from merge_opencode_config import merge_config  # noqa: E402


class OpenCodeSyncTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.target = self.root / "opencode.jsonc"
        self.backup = self.root / "opencode.jsonc.backup"

    def sync(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(ROOT / "sync-agents.sh")],
            cwd=ROOT,
            env={**os.environ, "OPENCODE_ROOT": str(self.root)},
            input="config\nopencode\n",
            text=True,
            capture_output=True,
            timeout=30,
            check=False,
        )

    def test_repeated_sync_keeps_local_keys_and_replaces_managed_values(self) -> None:
        original = r'''{
  // local comment
  "formatter": true,
  "permissions": ["stale"],
  "model": "local/demo",
  "agents": {"reviewer": {"mode":"old", "model":"local/review"}},
  "mcp": {
    "servers": {
      /* local MCP */
      "browse": {"type":"local","command":["/local/browse","mcp"],},
      "context7": {"url":"old", "headers":{"label":"https://local/*a*/,}"}},
    },
  },
}
'''
        self.target.write_text(original, encoding="utf-8")
        result = self.sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.target.read_text(encoding="utf-8")
        data = _parse_json_object(text, description="merged", allow_jsonc=True)
        self.assertEqual(data["model"], "local/demo")
        self.assertNotIn("title", data["agents"])
        self.assertEqual(data["agents"]["reviewer"]["model"], "local/review")
        self.assertEqual(data["agents"]["reviewer"]["mode"], "subagent")
        self.assertIs(data["formatter"], False)
        servers = data["mcp"]["servers"]
        self.assertEqual(servers["browse"]["command"], ["/local/browse", "mcp"])
        self.assertEqual(servers["context7"]["headers"]["label"], "https://local/*a*/,}")
        template = _parse_json_object(
            (ROOT / "configs/opencode/opencode.jsonc").read_text(encoding="utf-8"),
            description="template",
            allow_jsonc=True,
        )
        self.assertEqual(
            servers["context7"]["url"],
            template["mcp"]["servers"]["context7"]["url"],
        )
        self.assertEqual(data["permissions"], template["permissions"])
        self.assertEqual(data["plugins"], template["plugins"])
        self.assertIn("// local comment", text)
        self.assertIn("/* local MCP */", text)
        self.assertEqual(self.backup.read_text(encoding="utf-8"), original)
        for path in [self.target, self.backup]:
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        before = [p.stat() for p in (self.target, self.backup)]
        result = self.sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.target.read_text(encoding="utf-8"), text)
        self.assertEqual(self.backup.read_text(encoding="utf-8"), original)
        self.assertIn("unchanged", result.stdout.lower())
        for path, previous in zip((self.target, self.backup), before, strict=True):
            self.assertEqual(path.stat().st_ino, previous.st_ino)
            self.assertEqual(path.stat().st_mtime_ns, previous.st_mtime_ns)

    def test_noop_keeps_custom_header_and_does_not_create_backup(self) -> None:
        source = self.root / "source.jsonc"
        source.write_bytes(b'{"shell":"zsh"}')
        original = b'\xef\xbb\xbf{\r\n// custom header\r\n"shell":"zsh","local":true\r\n}'
        self.target.write_bytes(original)
        merge_config(source, self.target)
        self.assertEqual(self.target.read_bytes(), original)
        self.assertFalse(self.backup.exists())

    def test_first_install_does_not_clobber_new_client_file(self) -> None:
        source = self.root / "source.jsonc"
        source.write_bytes(b'{"shell":"zsh"}')
        client = b'{"local":"client"}'
        fsync = os.fsync

        def save_during_flush(fd: int) -> None:
            fsync(fd)
            self.target.write_bytes(client)

        with patch("os.fsync", save_during_flush), self.assertRaises(FileExistsError):
            merge_config(source, self.target)
        self.assertEqual(self.target.read_bytes(), client)
        self.assertFalse(self.backup.exists())

    def test_change_during_backup_aborts_and_preserves_prior_backup(self) -> None:
        source = self.root / "source.jsonc"
        source.write_bytes(b'{"shell":"zsh"}')
        original = b'{"shell":"bash"}'
        self.backup.write_bytes(b"older")
        replace = os.replace
        for client in (b'{"local":"new"}', original):
            with self.subTest(client=client):
                self.target.write_bytes(original)
                incoming = self.root / "client.jsonc"
                incoming.write_bytes(client)
                identity = incoming.stat().st_ino

                def save_after_backup(src: str | Path, dst: str | Path) -> None:
                    replace(src, dst)
                    if Path(dst) == self.backup and incoming.exists():
                        replace(incoming, self.target)

                with patch("os.replace", save_after_backup), self.assertRaises(ValueError):
                    merge_config(source, self.target)
                self.assertEqual(self.target.stat().st_ino, identity)
                self.assertEqual(self.target.read_bytes(), client)
                self.assertEqual(self.backup.read_bytes(), b"older")

    def test_competing_sync_cannot_publish_while_directory_locked(self) -> None:
        fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            result = self.sync()
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("同步", result.stderr)
            self.assertFalse(self.target.exists())
        finally:
            os.close(fd)
        self.assertEqual(self.sync().returncode, 0)

    def test_edit_in_place_during_staging_preserves_client_and_backup(self) -> None:
        source = self.root / "template.jsonc"
        source.write_bytes(b'{"shell":"zsh"}')
        self.target.write_bytes(b'{"shell":"bash"}')
        self.backup.write_bytes(b"older")
        client = b'{"shell":"fish"}'
        fsync = os.fsync

        def save_during_flush(fd: int) -> None:
            fsync(fd)
            self.target.write_bytes(client)

        with patch("os.fsync", save_during_flush), self.assertRaises(ValueError):
            merge_config(source, self.target)
        self.assertEqual(self.target.read_bytes(), client)
        self.assertEqual(self.backup.read_bytes(), b"older")

    def test_publish_failure_does_not_rotate_backup(self) -> None:
        source = self.root / "template.jsonc"
        source.write_bytes(b'{"shell":"zsh"}')
        original = b'{"shell":"bash"}'
        self.target.write_bytes(original)
        replace = os.replace

        def fail_target_only(src: str | Path, dst: str | Path) -> None:
            if Path(dst) == self.target:
                raise OSError("simulated publish failure")
            replace(src, dst)

        for previous in (None, b"older"):
            with self.subTest(previous=previous):
                if previous is not None:
                    self.backup.write_bytes(previous)
                with patch("os.replace", fail_target_only):
                    with self.assertRaisesRegex(OSError, "simulated publish failure"):
                        merge_config(source, self.target)
                self.assertEqual(self.target.read_bytes(), original)
                if previous is None:
                    self.assertFalse(self.backup.exists())
                else:
                    self.assertEqual(self.backup.read_bytes(), previous)

    def test_invalid_local_document_preserves_original_and_prior_backup(self) -> None:
        self.backup.write_bytes(b"older")
        for invalid in [b'{"x":', b'{"x":1,"x":2}', b'[]', b'{"a":1/* gap */2}', b'{,}']:
            with self.subTest(invalid=invalid):
                self.target.write_bytes(invalid)
                self.assertNotEqual(self.sync().returncode, 0)
                self.assertEqual(self.target.read_bytes(), invalid)
                self.assertEqual(self.backup.read_bytes(), b"older")

    def test_empty_object_and_retired_keys(self) -> None:
        source = self.root / "template.jsonc"
        source.write_text('{"agents":{"reviewer":{"enabled":true}}}', encoding="utf-8")
        self.target.write_text('{"agents":{/*留存*/},"local":1,}', encoding="utf-8")
        merge_config(source, self.target)
        source.write_text('{"local":false}', encoding="utf-8")
        merge_config(source, self.target)
        text = self.target.read_text(encoding="utf-8")
        self.assertIn("/*留存*/", text)
        data = _parse_json_object(text, description="merged", allow_jsonc=True)
        self.assertIs(data["agents"]["reviewer"]["enabled"], True)
        self.assertIs(data["local"], False)

    def test_invalid_template_or_symlink_never_overwrites_local_file(self) -> None:
        source = self.root / "template.jsonc"
        source.write_bytes(b'{"shell":"zsh" /* unfinished')
        self.target.write_bytes(b'{"local":true}')
        with self.assertRaises(ValueError):
            merge_config(source, self.target)
        self.assertEqual(self.target.read_bytes(), b'{"local":true}')
        source.write_bytes(b'{"shell":"zsh"}')
        link = self.root / "alias.jsonc"
        link.symlink_to(self.target)
        with self.assertRaises(ValueError):
            merge_config(source, link)
        self.assertTrue(link.is_symlink())
        self.assertFalse(self.backup.exists())
        self.assertEqual(self.target.read_bytes(), b'{"local":true}')
