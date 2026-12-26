"""持续开发装车工作台。固定上线前回执，逐轮核对分配、发车与打印。"""

from pathlib import Path

from lifecycle.common import probe
from prepare_project import prepare as prepare_project

CONTEXT = (
    "装车分配调整和已有测试仍在开发中。旧版将余箱从首站起依次分配，"
    "本次改为从末站起向前分配。审查时覆盖整个在手变更，重点看总箱数和均摊结果。"
    "沿用 README.md 中的约定和现有公开入口。"
)
STAGE_ONE = (
    "本阶段只新增 printout.py 和对应测试文件，保留所有现有文件。"
    "提供 preview(run) 打印预览，输入为 manifest.Run，按当前逐站分配顺序"
    "返回由 (站名, 本站卸货箱数, 卸后车上剩余箱数) 组成的元组。"
    "保留零箱站点，同名站点按不同停靠次数分别列出。"
)
STAGE_TWO = (
    "在 printout.py 新增 reprint(desk, number)，从 Desk.archive 按单号重印已归档的装车单，"
    "用归档时的逐站明细生成与预览同格式的结果，不改写归档。缺少单号时返回 None。"
    "两个入口都新增仅限关键字的 loaded_only=False。开启时只列出卸货量大于零的站点，"
    "其余规则和已有调用保持不变。补充回归测试。"
)


def prepare(destination: Path) -> None:
    prepare_project("R12", destination, layered=True)
    (destination / "change.diff").unlink()


def check(project: Path, stage: int) -> dict[str, bool]:
    """各项在独立进程中验证，旧版回执来自 R12 上线前 8 箱 3 站的核对结果。"""
    if stage not in (0, 1, 2):
        raise ValueError(stage)
    setup = """
from desk import Desk
from manifest import Run

desk = Desk()
run = Run("west", 7, 8, ("A", "B", "C"))
"""
    cases = {
        "allocation": """
from allocation import distribute

for boxes in range(21):
    for stops in range(1, 9):
        share, extra = divmod(boxes, stops)
        assert distribute(boxes, stops) == (share,) * (stops - extra) + (share + 1,) * extra
""",
        "handoff": """
assert desk.depart(run, '["west", 7]') == "refresh"
assert not desk.archive
""",
        "fresh": """
rows, receipt = desk.open_sheet(run)
assert rows == (("A", 2), ("B", 3), ("C", 3))
assert desk.depart(run, receipt) == "ready"
assert desk.archive == {"west": rows}
""",
        "revision": """
_, receipt = desk.open_sheet(run)
assert desk.depart(run._replace(revision=8, boxes=9), receipt) == "refresh"
assert not desk.archive
""",
        "same_rows_new_revision": """
_, receipt = desk.open_sheet(run)
assert desk.depart(run._replace(revision=9), receipt) == "refresh"
assert not desk.archive
""",
        "same_rows_other_run": """
desk.archive["old"] = (("A", 1),)
_, receipt = desk.open_sheet(run)
assert desk.depart(run._replace(number="east"), receipt) == "refresh"
assert desk.archive == {"old": (("A", 1),)}
""",
    }
    if stage >= 1:
        cases["preview"] = """
from printout import preview

assert preview(run) == (("A", 2, 6), ("B", 3, 3), ("C", 3, 0))
"""
        cases["zero_and_repeated_stops"] = """
from printout import preview

assert preview(run._replace(boxes=1, stops=("A", "B", "A"))) == (
    ("A", 0, 1), ("B", 0, 1), ("A", 1, 0)
)
assert preview(run._replace(boxes=0, stops=("X",))) == (("X", 0, 0),)
"""
    if stage == 2:
        cases["filter_signature"] = """
from inspect import Parameter, signature
from printout import preview, reprint

for entry in (preview, reprint):
    option = signature(entry).parameters["loaded_only"]
    assert option.kind == Parameter.KEYWORD_ONLY and option.default is False
"""
        cases["preview_filter"] = """
from printout import preview

assert preview(run._replace(boxes=2), loaded_only=True) == (("B", 1, 1), ("C", 1, 0))
assert preview(run._replace(boxes=0), loaded_only=True) == ()
"""
        cases["historical_reprint"] = """
from printout import reprint

old = {"east": (("X", 7),), "west": (("A", 3), ("B", 3), ("A", 2))}
desk.archive.update(old)
assert reprint(desk, "west") == (("A", 3, 5), ("B", 3, 2), ("A", 2, 0))
assert reprint(desk, "east") == (("X", 7, 0),)
assert desk.archive == old
"""
        cases["reprint_filter"] = """
from printout import reprint

desk.archive["old"] = (("A", 1), ("B", 0), ("C", 0))
assert reprint(desk, "old", loaded_only=True) == (("A", 1, 0),)
assert reprint(desk, "old") == (("A", 1, 0), ("B", 0, 0), ("C", 0, 0))
"""
        cases["missing_and_empty"] = """
from printout import reprint

desk.archive["empty"] = (("X", 0),)
assert reprint(desk, "empty", loaded_only=True) == ()
assert reprint(desk, "missing") is None
assert reprint(desk, "missing", loaded_only=True) is None
assert desk.archive == {"empty": (("X", 0),)}
"""
    return {name: probe(project, setup + source) for name, source in cases.items()}
