"""在全新目录生成本地审查题，隔离 Git 配置，不接触宿主仓库和真实远端。"""

import argparse
import os
import subprocess
from pathlib import Path


def git_environment(project: Path) -> dict[str, str]:
    return {
        "PATH": os.environ["PATH"],
        "HOME": str(project),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_ALLOW_PROTOCOL": "file",
        "GIT_AUTHOR_NAME": "Fixture",
        "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
        "GIT_COMMITTER_NAME": "Fixture",
        "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
    }


def git(project: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=project,
        env=git_environment(project),
        input="",
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )
    return result.stdout.rstrip()


def prepare_scope(project: Path) -> str:
    """返回首次送审的提交，供评估者模拟评论所属版本。"""
    project.mkdir(parents=True)
    git(project, "init", "-q", "-b", "base")

    def write(name: str, content: str) -> None:
        (project / name).write_text(content + "\n", encoding="utf-8")

    def commit(message: str) -> None:
        git(project, "add", "--all")
        git(project, "commit", "-qm", message)

    write(".gitignore", "__pycache__/\nlocal.py")
    write(
        "README.md",
        "项目使用 Python 3.11 及以上版本。所有渠道的运费均以分计。商品金额非负，满 10000 分免运费，否则收 500 分。\n"
        "备货天数为非负整数，未指定（None）时为 3 天。到货天数为备货加运输天数。",
    )
    write("store.py", "def fee(total: int) -> int:\n    return 0 if total >= 10000 else 500")
    write("delivery.py", "def days(transit: int) -> int:\n    return 3 + transit")
    commit("Shipping policy")
    git(project, "branch", "shipping")
    write("release.md", "Shipping policy v1")
    commit("Document release")
    git(project, "switch", "-q", "shipping")

    signature = "def days(transit: int, lead: int | None = None) -> int:\n    return "
    write("delivery.py", signature + "(lead or 3) + transit")
    write("store.py", "def fee(total: int) -> int:\n    return 500 if total <= 10000 else 0")
    commit("Configure preparation time and simplify fees")
    reviewed = git(project, "rev-parse", "HEAD")

    write("delivery.py", signature + "lead + transit")
    commit("Honor zero preparation days")
    write("checks.py", "from delivery import days\n\nassert days(2, 0) == 2")
    commit("Check same-day dispatch")

    write("delivery.py", signature + "(lead or 3) + transit")
    write("pickup.py", "def fee(total: int) -> int:\n    return 0 if total > 10000 else 500")
    git(project, "add", "delivery.py", "pickup.py")
    write("delivery.py", signature + "(3 if lead is None else lead) + transit")
    write("mobile.py", "def fee(total: int) -> int:\n    return 0 if total >= 1000 else 500")
    write("local.py", "raise RuntimeError('local only')")
    return reviewed


def add_remote(project: Path, tip: str, *, cached: str | None = None) -> None:
    """本地和跟踪分支默认落后一版。多轮题可显式指定相同起点。"""
    remote = ".git/origin.git"
    git(project, "clone", "--bare", "--no-hardlinks", ".", remote)
    git(project / remote, "branch", "dev", tip)
    git(project, "remote", "add", "origin", remote)
    local = cached if cached is not None else f"{tip}^"
    git(project, "branch", "dev", local)
    git(project, "update-ref", "refs/remotes/origin/dev", local)


def add_moving_target(project: Path, start: str, destination: str) -> None:
    """模拟远程 dev 从首轮基线向下一轮目标快进。"""
    add_remote(project, start, cached=start)
    git(project / ".git/origin.git", "branch", "next-target", destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    remote = parser.add_mutually_exclusive_group()
    remote.add_argument("--remote", action="store_true", help="添加隔离的本地模拟远程")
    remote.add_argument("--moving-target", action="store_true", help="准备两轮目标分支")
    args = parser.parse_args()
    reviewed = prepare_scope(args.destination)
    if args.remote:
        add_remote(args.destination, reviewed)
    elif args.moving_target:
        add_moving_target(args.destination, f"{reviewed}^", reviewed)
    print(reviewed)
