from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import merge_antigravity_config  # noqa: E402


class MergeAntigravityConfigTest(unittest.TestCase):
    def test_writes_standard_json_from_jsonc_when_target_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            source = directory / "source.jsonc"
            target = directory / "nested" / "config.json"
            source.write_text(
                (
                    "// 顶层注释\n"
                    "{\n"
                    '  "userSettings": {\n'
                    "    /* 块注释 */\n"
                    '    "fontSize": 12,\n'
                    '    "url": "http://127.0.0.1:9222",\n'
                    "  },\n"
                    "}\n"
                ),
                encoding="utf-8",
            )

            backup = merge_antigravity_config.merge_config(source, target)

            self.assertIsNone(backup)
            self.assertEqual(
                json.loads(target.read_text(encoding="utf-8")),
                {
                    "userSettings": {
                        "fontSize": 12,
                        "url": "http://127.0.0.1:9222",
                    }
                },
            )
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)

    def test_overwrite_mode_strips_comments_and_replaces_target(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            source = directory / "mcp_config.jsonc"
            target = directory / "mcp_config.json"
            source.write_text(
                (
                    "// MCP 配置\n"
                    "{\n"
                    '  "mcpServers": {\n'
                    '    "chrome-devtools-mcp": {\n'
                    '      "args": ["--browser-url=http://127.0.0.1:9222"],\n'
                    "    },\n"
                    "  },\n"
                    "}\n"
                ),
                encoding="utf-8",
            )
            target.write_text('{"mcpServers": {"old": {}}}\n', encoding="utf-8")

            backup = merge_antigravity_config.merge_config(
                source, target, overwrite=True
            )

            self.assertIsNone(backup)
            self.assertFalse((directory / "mcp_config.json.backup").exists())
            self.assertEqual(
                json.loads(target.read_text(encoding="utf-8")),
                {
                    "mcpServers": {
                        "chrome-devtools-mcp": {
                            "args": ["--browser-url=http://127.0.0.1:9222"]
                        }
                    }
                },
            )

    def test_merges_managed_keys_and_preserves_local_state_with_backup(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            source = directory / "source.jsonc"
            target = directory / "config.json"

            source.write_text(
                (
                    "// 受管配置\n"
                    "{\n"
                    '  "userSettings": {\n'
                    '    "fontSize": 12,\n'
                    '    "voiceName": "Tari",\n'
                    '    "customThemeSeedsDark": {\n'
                    '      "preset": "Monokai",\n'
                    '      "primary": "#0F8B2E",\n'
                    "    },\n"
                    "  },\n"
                    "}\n"
                ),
                encoding="utf-8",
            )
            original_target = {
                "plugins": {
                    "context7": {
                        "installProvenance": {"installedAt": "2026-12-09T07:33:54Z"}
                    }
                },
                "sidecars": {"swarm/swarm_board": {"projectId": "local-id"}},
                "userSettings": {
                    "fontSize": 14,
                    "remoteControlHostname": "my-mac-local",
                    "globalPermissionGrants": {"allow": ["command(git status)"]},
                    "customThemeSeedsDark": {
                        "preset": "OldTheme",
                        "localOnlyFlag": True,
                    },
                },
            }
            target.write_text(json.dumps(original_target, indent=2), encoding="utf-8")

            backup = merge_antigravity_config.merge_config(source, target)

            self.assertEqual(backup, directory / "config.json.backup")
            self.assertEqual(
                json.loads(backup.read_text(encoding="utf-8")),
                original_target,
            )
            self.assertEqual(backup.stat().st_mode & 0o777, 0o600)

            merged = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(merged["plugins"], original_target["plugins"])
            self.assertEqual(merged["sidecars"], original_target["sidecars"])
            self.assertEqual(merged["userSettings"]["fontSize"], 12)
            self.assertEqual(merged["userSettings"]["voiceName"], "Tari")
            self.assertEqual(
                merged["userSettings"]["remoteControlHostname"], "my-mac-local"
            )
            self.assertEqual(
                merged["userSettings"]["globalPermissionGrants"],
                {"allow": ["command(git status)"]},
            )
            self.assertEqual(
                merged["userSettings"]["customThemeSeedsDark"],
                {
                    "preset": "Monokai",
                    "primary": "#0F8B2E",
                    "localOnlyFlag": True,
                },
            )

    def test_rejects_symlink_target_and_invalid_jsonc(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            source = directory / "source.jsonc"
            real_target = directory / "real.json"
            symlink_target = directory / "link.json"

            source.write_text('{"userSettings": {"fontSize": 12}}\n', encoding="utf-8")
            real_target.write_text("{}", encoding="utf-8")
            symlink_target.symlink_to(real_target)

            with self.assertRaisesRegex(ValueError, "符号链接"):
                merge_antigravity_config.merge_config(source, symlink_target)

            unclosed_comment = directory / "unclosed.jsonc"
            unclosed_comment.write_text("/* 未闭合", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "未闭合"):
                merge_antigravity_config.merge_config(unclosed_comment, real_target)

            bad_source = directory / "bad.jsonc"
            bad_source.write_text("{not json", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "合法的 JSONC"):
                merge_antigravity_config.merge_config(bad_source, real_target)
