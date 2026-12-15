"""统一核验工作树创建和可选的管理目录链接，按确认快照清理。"""

from __future__ import annotations

import argparse
import hashlib
import os
import secrets
import stat
import subprocess
import sys
import unicodedata
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path


if sys.version_info < (3, 9):
    sys.exit(f"工作树核验需要 Python 3.9+，当前 python3 为 {sys.version.split()[0]}，请检查 PATH。")

DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


@contextmanager
def opened(
    name: str | Path,
    flags: int,
    parent: int | None = None,
) -> Generator[int, None, None]:
    fd = os.open(name, flags, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


def fingerprint(*values: object) -> str:
    """将确认绑定到本次观察的对象，无需写入登记文件。"""
    return hashlib.sha256(os.fsencode(repr(values))).hexdigest()


def identity(path: Path) -> tuple[int, int]:
    info = path.lstat()
    return info.st_dev, info.st_ino


def require_absent(path: Path) -> None:
    try:
        path.lstat()
    except FileNotFoundError:
        return
    raise ValueError(f"路径已存在（包括失效链接） {path}")


def physical_parent(path: Path) -> Path:
    """仅允许缺失的目录，避免把失效链接或普通文件当成可创建的父目录。"""
    try:
        path.lstat()
    except FileNotFoundError:
        if path.name == "..":
            raise ValueError(f"无法解析父目录 {path}") from None
        return physical_parent(path.parent) / path.name
    resolved = path.resolve(strict=True)
    if not resolved.is_dir():
        raise NotADirectoryError(str(path))
    return resolved


def ignores_case(directory: Path) -> bool:
    """在最近的已有目录上查询卷属性。预检不能靠新建探测文件判断。"""
    while not directory.exists():
        directory = directory.parent
    if sys.platform == "darwin":
        # Darwin sys/unistd.h 的 _PC_CASE_SENSITIVE，部分 Python 未导出名称。
        return os.pathconf(directory, os.pathconf_names.get("PC_CASE_SENSITIVE", 11)) == 0
    if "PC_CASE_SENSITIVE" in os.pathconf_names:
        return os.pathconf(directory, "PC_CASE_SENSITIVE") == 0
    # 其他系统可由同一卷上的现有目录别名提供证据。
    alternate = directory.with_name(directory.name.swapcase()) if directory.name else directory
    return alternate != directory and alternate.exists() and alternate.samefile(directory)


def path_key(path: Path, insensitive: bool) -> Path:
    name = str(path)
    if sys.platform == "darwin":
        name = unicodedata.normalize("NFD", name)
    return Path(name.casefold()) if insensitive else Path(name)


def registrations() -> dict[Path, list[bytes]]:
    data = subprocess.check_output(["git", "worktree", "list", "--porcelain", "-z"])
    records = {}
    for record in data.split(b"\0\0"):
        if not record:
            continue
        first, *fields = record.split(b"\0")
        if not first.startswith(b"worktree "):
            raise ValueError("无法解析 Git 工作树登记")
        path = Path(os.fsdecode(first[9:]))
        if path in records:
            raise ValueError(f"Git 登记路径重复 {path}")
        records[path] = fields
    if not records:
        raise ValueError("Git 工作树登记为空")
    return records


def git_directory(*args: str) -> Path:
    output = subprocess.check_output(["git", "rev-parse", *args])
    return Path(os.fsdecode(output.removesuffix(b"\n"))).resolve(strict=True)


@dataclass(frozen=True)
class Worktree:
    target: Path
    project_dir: Path
    branch: str
    link_default: bool

    @property
    def link(self) -> Path:
        return self.project_dir / self.branch.replace("/", "-")

    def physical(self) -> Worktree:
        target = physical_parent(self.target.parent) / self.target.name
        project = physical_parent(self.project_dir)
        return Worktree(target, project, self.branch, self.link_default)

    def checked_paths(self) -> list[tuple[Path, bool]]:
        """创建与清理都禁止把管理入口置于 checkout 内或占用项目钩子。"""
        target_case = ignores_case(self.target.parent)
        target = path_key(self.target, target_case)
        hook = path_key(self.project_dir / "init.sh", target_case)
        if target == hook or target in hook.parents or hook in target.parents:
            raise ValueError("不能占用项目 init.sh 路径")

        paths = [(self.target, target_case)]
        if self.link_default:
            link_case = ignores_case(self.project_dir)
            link = path_key(self.link, link_case)
            if link == path_key(self.project_dir / "init.sh", link_case):
                raise ValueError("不能占用项目 init.sh 路径")
            if target == link or target in link.parents or link in target.parents:
                raise ValueError(f"实际目录与链接路径重合或嵌套 {self.target} / {self.link}")
            paths.append((self.link, link_case))
        return paths

    def plan(self) -> str:
        paths = self.checked_paths()
        registered = registrations()
        parents = []
        for path, insensitive in paths:
            require_absent(path)
            key = path_key(path, insensitive)
            if any(path_key(item, insensitive) == key for item in registered):
                raise ValueError(f"路径已有 Git 登记 {path}，请先核对 git worktree list")
            parents.append(identity(path.parent) if path.parent.exists() else None)
        return fingerprint(self, parents)

    def link_snapshot(self, parent_fd: int | None = None) -> str:
        info = self.link.lstat()
        if not stat.S_ISLNK(info.st_mode):
            raise ValueError(f"保留非软链接路径 {self.link}")
        raw = os.readlink(self.link)
        # 移除后末级目录已不存在，仍须验证父目录和原始指向。
        dest = self.link.parent / raw
        if dest.parent.resolve(strict=True) / dest.name != self.target:
            raise ValueError(f"链接指向不符，保留 {self.link} -> {raw}")
        snapshot = fingerprint(
            self,
            identity(self.link.parent),
            info.st_dev,
            info.st_ino,
            info.st_ctime_ns,
            raw,
        )
        current = os.stat(
            self.link if parent_fd is None else self.link.name,
            dir_fd=parent_fd,
            follow_symlinks=False,
        )
        if not os.path.samestat(current, info) or current.st_ctime_ns != info.st_ctime_ns:
            raise ValueError("读取期间链接变化")
        return snapshot

    def checkout_snapshot(self) -> str:
        registered = registrations()
        fields = registered.get(self.target, [])
        expected = os.fsencode(f"branch refs/heads/{self.branch}")
        if self.target == next(iter(registered)) or expected not in fields:
            raise ValueError(f"非对应分支的 linked worktree 登记路径 {self.target}")
        if self.link_default and self.link in registered:
            raise ValueError("链接路径另有 Git 登记")
        if not stat.S_ISDIR(self.target.lstat().st_mode):
            raise ValueError("实际工作树目录已替换")
        marker = self.target / ".git"
        if not stat.S_ISREG(marker.lstat().st_mode):
            raise ValueError(f"工作树标识异常 {marker}")
        # list 可保留失效登记。反向核对 checkout 所属仓库及管理目录的 gitdir。
        common = git_directory("--path-format=absolute", "--git-common-dir")
        admin = git_directory("--resolve-git-dir", str(marker))
        if admin.parent != common / "worktrees":
            raise ValueError("工作树实际所属仓库与登记不一致")
        backref = (admin / "gitdir").read_bytes().removesuffix(b"\n")
        if (admin / os.fsdecode(backref)).resolve(strict=True) != marker:
            raise ValueError("工作树反向登记不符")
        return fingerprint(
            self,
            fields,
            identity(self.target),
            identity(marker),
            identity(admin),
            marker.read_bytes(),
        )

    def inspect(self) -> str:
        self.checked_paths()
        checkout = self.checkout_snapshot()
        if not self.link_default:
            return checkout
        link = self.link_snapshot()
        if not self.link.samefile(self.target):
            raise ValueError("链接未指向实际工作树")
        return fingerprint(link, checkout)


def add(request: Worktree, plan: str, base: str) -> None:
    pair = request.physical()
    if pair.plan() != plan:
        raise ValueError("预检后路径变化，未创建工作树")
    if pair.link_default:
        pair.project_dir.mkdir(parents=True, exist_ok=True)
    pair.target.parent.mkdir(parents=True, exist_ok=True)
    if request.physical() != pair:
        raise ValueError("父目录变化，未创建工作树")
    pair.plan()
    parent = identity(pair.project_dir) if pair.link_default else None
    # Git 允许复用已有空目录。只将本次独占创建的目录交给 Git。
    pair.target.mkdir()
    with opened(pair.target, DIRECTORY_FLAGS) as directory:
        checkout(request, pair, base, directory, parent)


def checkout(
    request: Worktree,
    pair: Worktree,
    base: str,
    directory: int,
    parent: tuple[int, int] | None,
) -> None:
    reserved = os.fstat(directory)
    try:
        subprocess.run(
            ["git", "worktree", "add", "--no-track", "-b", pair.branch, str(pair.target), base],
            stdout=sys.stderr,
            check=True,
        )
    except subprocess.CalledProcessError:
        print(f"已预留 {pair.target}，git worktree add 返回失败。链接和初始化未执行。", file=sys.stderr)
        raise
    try:
        if request.physical() != pair or not os.path.samestat(pair.target.lstat(), reserved):
            raise ValueError("创建期间实际目录发生变化")
        if pair.link_default:
            pair.checkout_snapshot()
            if identity(pair.project_dir) != parent:
                raise ValueError("创建期间管理目录发生变化")
            # symlink 对已存在的末级路径返回 EEXIST，不会进入已有目录。
            pair.link.symlink_to(pair.target)
        snapshot = pair.inspect()
        if request.physical() != pair or not os.path.samestat(pair.target.lstat(), reserved):
            raise ValueError("初始化前实际目录发生变化")
        print(snapshot)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError):
        print(f"Git 已创建 {pair.branch} 于 {pair.target}，工作树或链接核验失败。", file=sys.stderr)
        raise


def detach_link(pair: Worktree, parent: int, pinned: int, raw: str) -> None:
    """仅在私有目录中解除已核实的原链接，绝不按公开名称直接 unlink。"""
    name = ".worktree-recovery-" + secrets.token_hex(12)
    recovery = pair.project_dir / name / "entry"
    os.mkdir(name, mode=0o700, dir_fd=parent)
    moved = False
    try:
        with opened(name, DIRECTORY_FLAGS, parent) as private:
            info = os.fstat(private)
            if info.st_uid != os.geteuid() or info.st_mode & 0o077:
                raise ValueError("无法确保暂存目录私有")
            os.rename(pair.link.name, "entry", src_dir_fd=parent, dst_dir_fd=private)
            moved = True
            # rename 会改变 ctime。保持原链接的描述符打开，防止 inode 被回收复用。
            entry = os.stat("entry", dir_fd=private, follow_symlinks=False)
            if not stat.S_ISLNK(entry.st_mode) or not os.path.samestat(entry, os.fstat(pinned)):
                raise ValueError("移入的对象并非原链接")
            if os.readlink("entry", dir_fd=private) != raw:
                raise ValueError("链接指向已变化")
            require_absent(pair.target)
            os.unlink("entry", dir_fd=private)
            moved = False
    except (OSError, ValueError) as exc:
        if moved:
            raise ValueError(f"已保留对象 {recovery}，请核对后恢复，禁止覆盖原路径。{exc}") from exc
        raise
    finally:
        if not moved:
            os.rmdir(name, dir_fd=parent)


def remove(request: Worktree, approved: str) -> None:
    pair = request.physical()
    if hasattr(os, "O_PATH"):
        flags = os.O_PATH | os.O_NOFOLLOW
    elif sys.platform == "darwin":
        # macOS 系统 Python 3.9 未公开 Darwin sys/fcntl.h 的 O_SYMLINK。
        flags = os.O_RDONLY | getattr(os, "O_SYMLINK", 0x00200000) | os.O_NONBLOCK
    else:
        raise ValueError("当前平台不能固定链接身份，未移除工作树或链接")
    with opened(pair.project_dir, DIRECTORY_FLAGS) as fd, opened(pair.link.name, flags, fd) as pinned:
        original = os.fstat(pinned)
        if not stat.S_ISLNK(original.st_mode):
            raise ValueError("保留非软链接路径")
        raw = os.readlink(pair.link.name, dir_fd=fd)
        link = pair.link_snapshot(fd)
        if (
            not os.path.samestat(original, pair.link.lstat())
            or pair.inspect() != approved
            or pair.link_snapshot(fd) != link
        ):
            raise ValueError("确认后工作树或链接变化，停止清理")
        subprocess.run(["git", "worktree", "remove", str(pair.target)], check=True)
        print(f"git worktree remove 已返回成功 {pair.target}，正在核验", flush=True)
        remaining = registrations()
        if pair.target in remaining or pair.link in remaining:
            raise ValueError("Git 登记仍存在，保留链接")
        require_absent(pair.target)
        print(f"工作树已移除 {pair.target}", flush=True)
        if request.physical() != pair or pair.link_snapshot(fd) != link:
            raise ValueError("移除期间路径或链接变化，未清理链接")
        require_absent(pair.target)
        detach_link(pair, fd, pinned, raw)
        require_absent(pair.link)
        print(f"已清理链接 {pair.link}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["plan", "add", "verify", "inspect", "remove"])
    parser.add_argument("target", type=Path)
    parser.add_argument("project_dir", type=Path)
    parser.add_argument("branch")
    parser.add_argument("--snapshot")
    parser.add_argument("--base")
    parser.add_argument("--link-default", action="store_true")
    args = parser.parse_args()
    if not args.target.is_absolute() or args.target.name in ("", ".."):
        parser.error("请传入 Git 工作树的实际绝对路径")
    link_default = args.link_default or args.action in ("inspect", "remove")
    if link_default and args.branch.replace("/", "-") in ("", ".", "..", "init.sh"):
        parser.error("无效或保留的管理目录名称")
    request = Worktree(args.target, args.project_dir, args.branch, link_default)
    if args.action == "plan":
        print(request.physical().plan())
    elif args.action == "inspect":
        pair = request.physical()
        snapshot = pair.inspect()
        print(f"{pair.link} -> {pair.target}\nsnapshot={snapshot}")
    elif not args.snapshot:
        parser.error("缺少原始 --snapshot")
    elif args.action == "add":
        if not args.base:
            parser.error("缺少 --base")
        add(request, args.snapshot, args.base)
    elif args.action == "remove":
        remove(request, args.snapshot)
    elif request.physical().inspect() != args.snapshot:
        raise ValueError("初始化后工作树或链接发生变化")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"工作树操作失败，核对 Git 登记、实际目录与可选链接后再处理。{exc}")
