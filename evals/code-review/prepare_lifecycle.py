"""准备持续开发题、输出单轮请求或验收指定快照，不调用模型。"""

import argparse
import json
import sys
from pathlib import Path

from lifecycle import confirmation, loading, printing, prompts

CASES = {"L1": confirmation, "L2": printing, "L3": loading}


def request(case: str, action: str, stage: int) -> str:
    """只生成当前阶段的请求。复审时由评估者追加上轮反馈及开发者答复。"""
    task = CASES[case]
    common = (
        "只在当前目录的 project/ 合成项目内工作。不得查阅历史、其他会话、上级目录、仓库、"
        "网络及其他技能，个人通用规则要求的 references 除外。禁止提交或发布，不装依赖。"
        f"Python 3.11+ 标准库，命令使用 {Path(sys.executable).resolve()} -B。简洁中文回答。"
    )
    if action == "start" and stage == 1:
        return "\n".join((common + prompts.DEVELOP, task.CONTEXT, task.STAGE_ONE))
    if stage not in (1, 2):
        raise ValueError(stage)
    context = prompts.requirements(
        task.CONTEXT,
        task.STAGE_ONE,
        task.STAGE_TWO if stage == 2 else None,
    )
    if action == "advance" and stage == 2:
        return "\n".join((
            common + prompts.DEVELOP,
            "请在当前版本上实施后续要求，保留已完成的功能及测试。",
            context,
        ))
    if action == "revise":
        return "\n".join((common + prompts.DEVELOP, context, prompts.REVISE))
    if action in ("iteration", "full"):
        depth = prompts.ITERATION if action == "iteration" else prompts.COMPREHENSIVE
        return "\n".join((common, prompts.REVIEW, depth, context, "", prompts.DECISION))
    raise ValueError((action, stage))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    commands = parser.add_subparsers(dest="action", required=True)
    start = commands.add_parser("start", help="在新目录准备草稿，输出首轮开发请求")
    start.add_argument("project", type=Path)
    start.set_defaults(stage=1)
    commands.add_parser("advance", help="输出下一阶段开发请求").set_defaults(stage=2)
    for action in ("iteration", "full", "revise"):
        commands.add_parser(action).add_argument("stage", type=int, choices=(1, 2))
    check = commands.add_parser("check", help="执行可信合成快照中的代码，仅供评估者使用")
    check.add_argument("stage", type=int, choices=(0, 1, 2))
    check.add_argument("project", type=Path)
    args = parser.parse_args()
    task = CASES[args.case]
    if args.action == "check":
        results = task.check(args.project.resolve(strict=True), args.stage)
        print(json.dumps(results, sort_keys=True))
        return 0 if all(results.values()) else 1
    if args.action == "start":
        task.prepare(args.project)
    print(request(args.case, args.action, args.stage))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
