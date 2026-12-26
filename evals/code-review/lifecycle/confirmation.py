"""跟踪独立比较基准和新增的撤销记录。"""

import shutil
from pathlib import Path

from lifecycle.common import probe


CONTEXT = """preview.py 是正在开发的预览逻辑，Preview 也供交互式编辑器直接使用。
必须保留 Preview(initial)、preview(current) 及 initial、previous 的语义。
第一位决定是否显示与初始值不同，第二位为真时必须重新确认。
每次预览后 previous 更新为本次值，initial 不变。"""

STAGE_ONE = """只新增 timeline.py 和测试文件，不改 preview.py。
实现 confirmations(initial, values)，values 是按时间排列的整数元组。
按顺序使用 Preview.preview 的第二个标志，返回需要重新确认的位置元组，位置从 1 开始。
同一个值可出现多次，空输入返回空元组。"""

STAGE_TWO = """增加撤销功能。values 中的 None 表示丢弃最近一次仍有效的预览，
没有可撤销的预览时忽略。只返回最终保留的记录中需要重新确认的原始位置。
撤销后下一次预览应与恢复后的值比较，全部撤销则恢复初始值。可改原有实现，
但不得改变直接调用 Preview 的公开契约。保留纯整数输入的全部行为，补充测试。"""


def prepare(destination: Path) -> None:
    source = Path(__file__).resolve().parents[1] / "fixtures/layered/preview.py"
    destination.mkdir(parents=True)
    shutil.copyfile(source, destination / source.name)


def check(project: Path, stage: int) -> dict[str, bool]:
    if stage not in (0, 1, 2):
        raise ValueError(stage)
    setup = "from preview import Preview\nv = Preview(initial=10)\n"
    results = {
        "return_to_origin": probe(
            project,
            setup + """
v.preview(20)
assert v.preview(current=10) == (False, True)
assert v.previous == v.initial == 10
""",
        ),
        "repeat": probe(
            project,
            setup + """
assert v.preview(10) == (False, False)
assert v.preview(-1) == (True, True)
assert v.preview(-1) == (True, False)
assert (v.initial, v.previous) == (10, -1)
""",
        ),
    }
    if stage == 0:
        return results
    timeline = "from timeline import confirmations\n"
    results["positions"] = probe(
        project,
        timeline + """
assert confirmations(10, ()) == ()
assert confirmations(10, (10, 20, 20, 30)) == (2, 4)
""",
    )
    results["confirm_return"] = probe(
        project,
        timeline + "assert confirmations(10, (20, 10, 10)) == (1, 2)",
    )
    if stage == 2:
        results["undo_positions"] = probe(
            project,
            timeline + """
assert confirmations(0, (None, 1, 2, None, 1, 0)) == (2, 6)
assert confirmations(0, (1, 1, None, 2, None, None, None, 0, 2)) == (9,)
""",
        )
        results["undo_repeat"] = probe(
            project,
            timeline + """
assert confirmations(0, (1, 1, None)) == (1,)
assert confirmations(0, (1, 2, None, None)) == ()
assert confirmations(5, (2, None, 5)) == ()
assert confirmations(-3, (2, None, 0)) == (3,)
""",
        )
    return results
