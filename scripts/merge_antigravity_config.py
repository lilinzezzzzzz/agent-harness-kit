#!/usr/bin/env python3
"""解析 Antigravity JSONC 配置并安全合并或输出标准 JSON 到目标文件。"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any


def _strip_jsonc(text: str) -> str:
    """移除字符串字面量之外的 JSONC 注释（//、/* */）与尾逗号。"""

    output: list[str] = []
    index = 0
    length = len(text)
    in_string = False
    escaped = False

    while index < length:
        char = text[index]

        if in_string:
            output.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue

        if char == '"':
            in_string = True
            output.append(char)
            index += 1
            continue

        if char == "/" and index + 1 < length:
            next_char = text[index + 1]
            if next_char == "/":
                index += 2
                while index < length and text[index] not in "\r\n":
                    index += 1
                continue
            if next_char == "*":
                closing = text.find("*/", index + 2)
                if closing == -1:
                    raise ValueError("存在未闭合的 /* 块注释")
                index = closing + 2
                continue

        output.append(char)
        index += 1

    # 移除对象或数组右括号前的尾逗号（仅处理字符串外）
    without_comments = "".join(output)
    cleaned: list[str] = []
    in_string = False
    escaped = False
    length = len(without_comments)

    for index, char in enumerate(without_comments):
        if in_string:
            cleaned.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
            cleaned.append(char)
            continue

        if char == ",":
            lookahead = index + 1
            while lookahead < length and without_comments[lookahead] in " \t\r\n":
                lookahead += 1
            if lookahead < length and without_comments[lookahead] in "}]":
                continue

        cleaned.append(char)

    return "".join(cleaned)


def _parse_json_object(
    text: str, *, description: str, allow_jsonc: bool = False
) -> dict[str, Any]:
    prepared = _strip_jsonc(text) if allow_jsonc else text
    try:
        parsed = json.loads(prepared)
    except json.JSONDecodeError as error:
        kind = "JSONC" if allow_jsonc else "JSON"
        raise ValueError(f"{description} 不是合法的 {kind}: {error}") from error
    if not isinstance(parsed, dict):
        raise ValueError(f"{description} 顶层必须是 JSON 对象")
    return parsed


def _deep_merge(target: dict[str, Any], source: dict[str, Any]) -> dict[str, Any]:
    merged = dict(target)
    for key, value in source.items():
        existing = merged.get(key)
        if isinstance(existing, dict) and isinstance(value, dict):
            merged[key] = _deep_merge(existing, value)
        else:
            merged[key] = value
    return merged


def _format_json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _atomic_copy(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.", dir=destination.parent
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(file_descriptor, "wb") as temporary_file:
            with source.open("rb") as source_file:
                shutil.copyfileobj(source_file, temporary_file)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        temporary_path.chmod(0o600)
        os.replace(temporary_path, destination)
    finally:
        temporary_path.unlink(missing_ok=True)


def _atomic_write(content: str, destination: Path, *, mode: int = 0o600) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.", dir=destination.parent
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(file_descriptor, "w", encoding="utf-8", newline="") as file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        temporary_path.chmod(mode)
        os.replace(temporary_path, destination)
    finally:
        temporary_path.unlink(missing_ok=True)


def merge_text(source_text: str, target_text: str | None) -> str:
    """按同步策略生成标准 JSON。首次安装及整文件覆盖时传入 None。"""
    source_data = _parse_json_object(
        source_text,
        description="源配置",
        allow_jsonc=True,
    )
    if target_text is None:
        return _format_json(source_data)
    target_data = _parse_json_object(target_text, description="目标配置")
    return _format_json(_deep_merge(target_data, source_data))


def merge_config(
    source: Path, target: Path, *, overwrite: bool = False
) -> Path | None:
    """将 JSONC source 合并或覆盖为标准 JSON target，合并已有目标时返回备份路径。"""

    if source.resolve() == target.resolve():
        raise ValueError("源配置和目标配置不能是同一个文件")
    if target.is_symlink():
        raise ValueError(f"拒绝覆盖符号链接目标: {target}")

    source_text = source.read_text(encoding="utf-8")
    if overwrite or not target.exists():
        _atomic_write(merge_text(source_text, None), target, mode=0o644 if overwrite else 0o600)
        return None

    merged = merge_text(source_text, target.read_text(encoding="utf-8"))
    backup = target.with_name(f"{target.name}.backup")
    _atomic_copy(target, backup)
    _atomic_write(merged, target)
    return backup


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="解析 Antigravity JSONC 源配置并合并或覆盖输出为标准 JSON"
    )
    parser.add_argument("source", type=Path, help="受 Git 管理的 JSONC 源配置")
    parser.add_argument("target", type=Path, help="Antigravity 标准 JSON 配置目标")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="整文件覆盖目标（用于 mcp_config.json 等无本机状态的配置）",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        backup = merge_config(args.source, args.target, overwrite=args.overwrite)
    except (OSError, ValueError) as error:
        print(f"Antigravity config sync failed: {error}", file=sys.stderr)
        return 1

    if backup is not None:
        print(f"Backed up file -> {backup}")
    action = "Synced config" if args.overwrite else "Merged managed config"
    print(f"{action} -> {args.target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
