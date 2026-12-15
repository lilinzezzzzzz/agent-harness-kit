"""只读比较同步产物。入口、目标路径和技能发现由 sync-agents.sh 提供。"""

import filecmp
import json
import stat
import sys
import tomllib
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import merge_antigravity_config
import merge_codex_config


ROOT = Path(__file__).resolve().parents[1]


class PreviewError(Exception):
    """仅携带可公开的诊断信息。"""


@dataclass(frozen=True)
class Change:
    action: str
    path: Path
    detail: str = ""


def mode_of(path: Path) -> int | None:
    """区分缺失和无权读取，保留链接自身的类型。"""
    try:
        return path.lstat().st_mode
    except FileNotFoundError:
        return None


def read_file(path: Path) -> bytes | None:
    mode = mode_of(path)
    if mode is None:
        return None
    if not stat.S_ISREG(mode):
        raise PreviewError(f"目标不是普通文件或为链接 {str(path)!r}")
    return path.read_bytes()


def compare_tree(source: Path, target: Path) -> list[Change]:
    """完整镜像范围内独有的目录整体删除，不进入目标符号链接。"""
    changes: list[Change] = []
    mode = mode_of(target)
    if mode is not None and not stat.S_ISDIR(mode):
        raise PreviewError(f"受管目录不是普通目录 {str(target)!r}")
    desired = {p.name: p for p in source.iterdir()}
    existing = {p.name for p in target.iterdir()} if mode is not None else set()
    for name in sorted(existing - desired.keys()):
        changes.append(Change("DELETE", target / name, "仅本机存在，镜像会移除"))
    if mode is None and not desired:
        changes.append(Change("ADD", target))
    for name, src in sorted(desired.items()):
        dst = target / name
        src_mode = src.lstat().st_mode
        dst_mode = mode_of(dst)
        if not (stat.S_ISREG(src_mode) or stat.S_ISDIR(src_mode)):
            raise PreviewError(f"源目录包含链接或特殊文件 {str(src)!r}")
        if dst_mode is not None and stat.S_IFMT(src_mode) != stat.S_IFMT(dst_mode):
            changes.append(Change("REPLACE", dst, "类型不同，替换原项及其内容"))
        elif stat.S_ISDIR(src_mode):
            changes.extend(compare_tree(src, dst))
        elif dst_mode is None:
            changes.append(Change("ADD", dst))
        elif (src_mode ^ dst_mode) & 0o111 or not filecmp.cmp(src, dst, shallow=False):
            changes.append(Change("UPDATE", dst, "覆盖同名文件"))
    return changes


def compare_skills(
    host: str,
    root: Path,
    sources: list[Path],
    selected: str,
) -> list[Change]:
    dest = root / "skills"
    if dest.is_symlink():
        raise PreviewError("skills 目录是符号链接")
    names = {p.name for p in sources}
    if not names or (selected != "all" and selected not in names):
        raise PreviewError(f"没有匹配的技能 {selected!r}")
    changes = compare_tree(ROOT / "skills/_shared", dest / "_shared")
    for source in sources:
        if selected in ("all", source.name):
            changes.extend(compare_tree(source, dest / source.name))
    if selected != "all" or mode_of(dest) is None:
        return changes
    retired = (ROOT / "skills/retired.txt").read_text(encoding="utf-8").splitlines()
    for entry in sorted(dest.iterdir()):
        if entry.name in names or entry.name in {"_shared", "_references"}:
            continue
        if entry.name in retired or f"{host}/{entry.name}" in retired:
            changes.append(Change("RETIRED", entry, "旧技能，仅提示，保留"))
        elif not entry.name.startswith("."):
            changes.append(Change("KEEP", entry, "不在同步范围"))
    return changes


def changed_keys(before: dict[str, object], after: dict[str, object]) -> list[str]:
    """仅列出合并后有变化的键名。数组等整体替换项不展开。"""
    keys: list[str] = []
    for key, value in after.items():
        existing = before.get(key)
        if isinstance(existing, dict) and isinstance(value, dict):
            keys.extend(f"{key}.{child}" for child in changed_keys(existing, value))
        elif key not in before or type(existing) is not type(value) or existing != value:
            keys.append(key)
    return keys


def compare_config(host: str, root: Path) -> list[Change]:
    """仅比较合并后的字节。错误、差异和备份提示均不输出配置值。"""
    config = ROOT / "configs" / host
    changes: list[Change] = []
    files = ("config.toml",) if host == "codex" else ("config.json", "mcp_config.json")
    for name in files:
        target = root / name
        overwrite = name == "mcp_config.json"
        source = config / (name if host == "codex" else name + "c")
        if target.resolve() == source.resolve():
            raise PreviewError("配置源与目标重合")
        template = source.read_text(encoding="utf-8")
        current = read_file(target)
        previous = None
        if current is not None and not overwrite:
            previous = current.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
        if host == "codex":
            if previous is None:
                merge_codex_config.parse_document(template, description="源配置")
                rendered = template
            else:
                rendered = merge_codex_config.merge_text(template, previous)
        else:
            rendered = merge_antigravity_config.merge_text(template, previous)
        if current is None:
            changes.append(Change("ADD", target))
            continue
        identical = current == rendered.encode("utf-8")
        if overwrite:
            if not identical:
                changes.append(Change("REPLACE", target, "整文件覆盖，无备份"))
            continue
        if identical:
            changes.append(Change("KEEP", target, "合并结果相同，保留非受管配置"))
        else:
            assert previous is not None
            parse = tomllib.loads if host == "codex" else json.loads
            keys = changed_keys(parse(previous), parse(rendered))
            detail = f"受管键 {sorted(keys)!r}" if keys else "仅文本格式变化"
            changes.append(Change("MERGE", target, detail))
        backup = root / (name + ".backup")
        if backup.is_dir():
            raise PreviewError(f"备份位置被目录占用 {backup.name!r}")
        changes.append(Change("BACKUP", backup, "实际同步会写入或替换备份"))
    return changes


def report(label: str, root: Path, changes: list[Change], verbose: bool) -> bool:
    counts = Counter(change.action for change in changes if change.action not in {"BACKUP", "KEEP"})
    summary = " ".join(f"{action}={count}" for action, count in sorted(counts.items()))
    print(f"  {label:<12} {summary or 'OK'}")
    if verbose:
        for change in changes:
            path = change.path.relative_to(root)
            print(f"    {change.action:<9} {str(path)!r}  {change.detail}".rstrip())
    return bool(counts)


def main() -> int:
    mode, host, destination, refs, scope, skill, sources = sys.argv[1:]
    verbose = mode == "--dry-run"
    changed = False
    section = "root"
    try:
        root = Path(destination).resolve()
        print(f"{host}  {str(root)!r}")
        if root.exists() and not root.is_dir():
            raise PreviewError("目标根路径不是目录")
        if host == "antigravity" and scope in ("all", "rules") and (root / "skills").is_symlink():
            raise PreviewError("skills 目录是符号链接")
        if scope in ("all", "rules"):
            section = "rules"
            entry = root / "AGENTS.md"
            current = read_file(entry)
            changes = []
            if current != sys.stdin.buffer.read():
                changes.append(Change("ADD" if current is None else "UPDATE", entry))
            changed |= report("rules", root, changes, verbose)
            section = "references"
            changes = compare_tree(ROOT / "rules/references", root / refs)
            changed |= report(section, root, changes, verbose)
        if scope in ("all", "skills"):
            section = "skills"
            changes = compare_skills(host, root, [Path(s) for s in sources.splitlines()], skill)
            changed |= report(section, root, changes, verbose)
        if scope in ("all", "config"):
            section = "config"
            changed |= report(section, root, compare_config(host, root), verbose)
    except PreviewError as error:
        print(f"{host} {section} ERROR {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError, RuntimeError) as error:
        # TOML、JSON 解析错误可能含有本机配置片段。
        print(f"{host} {section} ERROR ({type(error).__name__})，请检查路径、内容和权限", file=sys.stderr)
        return 2
    # 保留 1 给解释器或 uv 启动失败，入口将此内部状态映射到 check 的退出码 1。
    return 3 if changed and not verbose else 0


if __name__ == "__main__":
    sys.exit(main())
