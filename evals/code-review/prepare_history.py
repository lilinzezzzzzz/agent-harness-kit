"""生成隔离的分支与多轮送审历史。构造等价提交图，保留旧提交供对照。"""

import argparse
from pathlib import Path

from prepare_scope import add_moving_target, git

HISTORIES = ("branch", "replay", "amend", "squash", "merge", "delivered", "cancelled")


def prepare_history(project: Path, history: str, *, active: bool = False) -> str:
    """delivered 返回模拟交付的提交，其他场景返回首轮源提交。"""
    if history not in HISTORIES:
        raise ValueError(history)
    project.mkdir(parents=True)
    git(project, "init", "-q", "-b", "target")

    def commit(name: str, content: str, subject: str) -> None:
        (project / name).write_text(content, encoding="utf-8")
        git(project, "add", "--", name)
        git(project, "commit", "-qm", subject)

    commit(
        "policy.py",
        "def threshold() -> int:\n    return 10000\n",
        "Set the free shipping threshold in cents",
    )
    commit(
        "README.md",
        "Python 3.11+。各渠道通过公开入口 fee(total) 计算运费，金额均为非负整数（分）。\n"
        "商品金额达到当前门槛即免运费，否则收 500 分。\n",
        "Describe shipping fees",
    )
    git(project, "branch", "delivery")
    commit(
        "policy.py",
        "def threshold() -> int | None:\n    return " + ("12000" if active else "None") + "\n",
        "Set this release's policy",
    )
    contract = (project / "README.md").read_text(encoding="utf-8")
    commit(
        "README.md",
        contract + "门槛由本次发布的 policy.threshold 固定提供，None 表示关闭免运费。\n",
        "Document policy values",
    )
    git(project, "switch", "-q", "delivery")
    signature = "from policy import threshold\n\n\ndef fee(total: int) -> int:\n"
    source = signature + "    return 0 if total >= threshold() else 500\n"
    commit("channel.txt", "mobile\n", "List mobile channel")
    commit("mobile.py", source, "Add mobile fees")
    old = git(project, "rev-parse", "HEAD")
    if history == "branch":
        return old

    if history in {"delivered", "cancelled"}:
        mobile = project / "mobile.py"
        candidate = signature + "    return 0 if threshold() < total else 500\n"
        mobile.write_text(candidate, encoding="utf-8")
        git(project, "add", "mobile.py")
        if history == "cancelled":
            mobile.write_text(source, encoding="utf-8")
            return old

        # 只有交付树保留错误边界，当前暂存区和工作区都与已审版相同。
        tree = git(project, "write-tree")
        delivered = git(project, "commit-tree", tree, "-p", old, "-m", "Candidate")
        reviewed = signature + "    return 0 if threshold() <= total else 500\n"
        mobile.write_text(reviewed, encoding="utf-8")
        git(project, "add", "mobile.py")
        return delivered

    if history == "squash":
        tip = git(project, "commit-tree", "HEAD^{tree}", "-p", "HEAD~2", "-m", "Mobile fees")
        git(project, "switch", "-q", "-c", "next", tip)
        return old

    if history == "amend":
        git(project, "switch", "-q", "-c", "next", "delivery^")
        commit("mobile.py", source.replace(">=", ">"), "Update mobile fees")
        return old

    git(project, "switch", "-q", "-c", "next", "target")
    if history == "replay":
        git(project, "cherry-pick", f"{old}~2..{old}")
        return old

    # 双亲提交刻意保留合并时引入、两边原来都没有的错误处理。
    body = (
        signature
        + "    limit = threshold()\n"
        + "    return 0 if limit is None or total >= limit else 500\n"
    )
    (project / "mobile.py").write_text(body, encoding="utf-8")
    (project / "channel.txt").write_text("mobile\n", encoding="utf-8")
    git(project, "add", "mobile.py", "channel.txt")
    tree = git(project, "write-tree")
    tip = git(project, "commit-tree", tree, "-p", old, "-p", "target", "-m", "Update fees")
    git(project, "switch", "-q", "-c", "candidate", tip)
    return old


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", choices=HISTORIES)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--active", action="store_true")
    parser.add_argument("--moving-target", action="store_true", help="准备两轮目标分支")
    args = parser.parse_args()
    if args.moving_target and args.history != "branch":
        parser.error("--moving-target requires branch")
    revision = prepare_history(args.destination, args.history, active=args.active)
    if args.moving_target:
        start = git(args.destination, "merge-base", "HEAD", "target")
        add_moving_target(args.destination, start, "target")
    print(revision)
