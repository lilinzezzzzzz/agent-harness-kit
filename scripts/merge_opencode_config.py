#!/usr/bin/env python3
"""将 OpenCode 模板按键合入本机 JSONC，保留未受管内容及其注释。"""

import argparse
import codecs
import fcntl
import json
import os
import re
import stat
import sys
import tempfile
from pathlib import Path
from typing import Any


STRING = r'"(?:[^"\\]|\\.)*"'
COMMENTS = re.compile(STRING + r"|//[^\r\n]*|/\*.*?\*/", re.DOTALL)
TRAILING_COMMAS = re.compile(STRING + r"|,(?=[ \t\r\n]*[}\]])")


def _mask(match: re.Match[str]) -> str:
    """跳过字符串，将注释和尾逗号替换成等长空白，保留原文索引。"""
    token = match.group()
    if token.startswith('"'):
        return token
    if token == "," and match.string[:match.start()].rstrip().endswith(("{", "[")):
        raise ValueError("空对象或数组中不能只有逗号")
    return re.sub(r"[^\r\n]", " ", token)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("配置含重复键，无法确定覆盖范围")
        result[key] = value
    return result


def _parse(text: str) -> tuple[str, dict[str, Any]]:
    masked = TRAILING_COMMAS.sub(_mask, COMMENTS.sub(_mask, text))
    data = json.loads(masked, object_pairs_hook=_unique_object)
    if not isinstance(data, dict):
        raise ValueError("OpenCode 配置顶层必须是对象")
    # Python 默认接受 NaN 和 Infinity，JSONC 不能保存这些数值。
    json.dumps(data, allow_nan=False)
    return masked, data


def _merge_object(
    text: str,
    masked: str,
    managed: dict[str, Any],
    indent: str,
) -> str:
    """仅改写受管值，新键插在对象开头，避免破坏末项的尾注或尾逗号。"""
    decoder = json.JSONDecoder()
    missing = managed.copy()
    pieces: list[str] = []
    cursor = 1
    pos = 1
    # 只遍历已由 json.loads 校验过的对象，字符串、数组和值的边界交给 JSON 解码器。
    while True:
        while masked[pos] in " \t\r\n,":
            pos += 1
        if masked[pos] == "}":
            break
        key, end = decoder.raw_decode(masked, pos)
        start = masked.index(":", end) + 1
        while masked[start].isspace():
            start += 1
        current, pos = decoder.raw_decode(masked, start)
        if key not in managed:
            continue
        new = missing.pop(key)
        if isinstance(current, dict) and isinstance(new, dict):
            replacement = _merge_object(
                text[start:pos],
                masked[start:pos],
                new,
                indent + "  ",
            )
        elif json.dumps(current) == json.dumps(new):
            continue
        else:
            replacement = json.dumps(new, ensure_ascii=False, indent=2)
            replacement = replacement.replace("\n", "\n" + indent + "  ")
        pieces.extend([text[cursor:start], replacement])
        cursor = pos

    additions = ""
    if missing:
        block = json.dumps(missing, ensure_ascii=False, indent=2).removeprefix("{").removesuffix("\n}")
        additions = block.replace("\n", "\n" + indent)
        additions += "," if masked[1:pos].strip() else "\n" + indent
    return "{" + additions + "".join(pieces) + text[cursor:]


def _expected_values(local: dict[str, Any], managed: dict[str, Any]) -> dict[str, Any]:
    """独立计算合并语义，避免文本编辑意外改动非受管键。"""
    result = local.copy()
    for key, value in managed.items():
        existing = local.get(key)
        if isinstance(existing, dict) and isinstance(value, dict):
            result[key] = _expected_values(existing, value)
        else:
            result[key] = value
    return result


def merge_text(source: str, target: str) -> str:
    """递归合并对象，数组和标量按整项替换，写入前校验完整结果。"""
    _, managed = _parse(source)
    masked, local = _parse(target)
    start = masked.index("{")
    end = masked.rindex("}") + 1
    body = _merge_object(target[start:end], masked[start:end], managed, "")
    merged = target[:start] + body + target[end:]
    _, actual = _parse(merged)

    expected = _expected_values(local, managed)
    if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError("合并结果与预期受管键或本机设置不符")
    return merged


def _stage(path: Path, content: bytes) -> None:
    """先在目标文件系统内写完临时文件，缩短检查与发布之间的间隔。"""
    with path.open("xb") as file:
        os.fchmod(file.fileno(), 0o600)
        file.write(content)
        file.flush()
        os.fsync(file.fileno())


def _check_snapshot(target: Path, snapshot: os.stat_result, original: bytes) -> None:
    current = target.lstat()
    if (
        not os.path.samestat(current, snapshot)
        or current.st_mtime_ns != snapshot.st_mtime_ns
        or target.read_bytes() != original
        or not os.path.samestat(target.lstat(), snapshot)
    ):
        raise ValueError("本机配置在合并期间发生变化，已取消写入")


def _publish_update(
    target: Path,
    snapshot: os.stat_result,
    original: bytes,
    merged: bytes,
) -> Path:
    backup = target.with_name(target.name + ".backup")
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        staged = Path(temp) / "updated"
        saved = Path(temp) / "original"
        previous = Path(temp) / "previous"
        _stage(staged, merged)
        _stage(saved, original)
        _check_snapshot(target, snapshot, original)

        # 发布备份后仍可能检测到客户端保存。保留前次备份，取消时恢复。
        if backup.is_symlink():
            raise ValueError("拒绝替换符号链接备份")
        if backup.exists():
            os.link(backup, previous)
        saved_stat = saved.stat()
        os.replace(saved, backup)
        try:
            _check_snapshot(target, snapshot, original)
            os.replace(staged, target)
        except (OSError, ValueError):
            if backup.exists() and os.path.samestat(backup.lstat(), saved_stat):
                if previous.exists():
                    os.replace(previous, backup)
                else:
                    backup.unlink()
            raise
    return backup


def _sync_locked(template: bytes, target: Path) -> Path | None:
    try:
        snapshot = target.lstat()
    except FileNotFoundError:
        _parse(template.decode("utf-8-sig"))
        with tempfile.TemporaryDirectory(dir=target.parent) as temp:
            staged = Path(temp) / "initial"
            _stage(staged, template)
            # 硬链接仅在目标仍不存在时创建，读者不会看到未写完的内容。
            os.link(staged, target)
        print(f"Installed config -> {target}")
        return None

    if not stat.S_ISREG(snapshot.st_mode):
        raise ValueError("目标必须是普通文件，不能是符号链接")
    original = target.read_bytes()
    text = merge_text(template.decode("utf-8-sig"), original.decode("utf-8-sig"))
    encoding = "utf-8-sig" if original.startswith(codecs.BOM_UTF8) else "utf-8"
    merged = text.encode(encoding)
    if merged == original:
        _check_snapshot(target, snapshot, original)
        print(f"Config unchanged -> {target}")
        return None
    return _publish_update(target, snapshot, original, merged)


def merge_config(source: Path, target: Path) -> Path | None:
    """互斥执行同步。只有实际更新已有配置时才返回备份路径。"""
    backup = target.with_name(target.name + ".backup")
    if source.resolve() in {target.resolve(), backup.resolve()}:
        raise ValueError("源文件不能与目标或备份重合")
    template = source.read_bytes()
    target.parent.mkdir(parents=True, exist_ok=True)
    # 目标会被原子替换，锁定稳定的父目录，避免两个同步进程锁到不同的文件。
    fd = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("配置目录正在同步，请稍后重试") from error
        return _sync_locked(template, target)
    finally:
        os.close(fd)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    try:
        saved = merge_config(args.source, args.target)
    except (OSError, ValueError) as error:
        sys.exit(f"OpenCode config sync failed: {error}")
    if saved:
        print(f"Backed up file -> {saved}")
        print(f"Merged managed config -> {args.target}")
