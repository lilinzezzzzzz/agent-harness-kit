"""印刷任务从批次独占版式演进为跨批共享版式。"""

import shutil
from pathlib import Path

from lifecycle.common import probe


CONTEXT = """booklets.py 是本次印刷改造的在手草稿，publish 也被其他系统直接调用。
所有入口（包括直接调用 publish）收到的清单都来自同一排版器，受当前阶段的版式约束。
保留 Page 和 publish 的公开接口。正文按页码清单顺序拼接，每页先 strip，页间用换行符分隔。
空批次对应空字符串，没有批次时返回空列表。生成期间不得改写输入。"""

STAGE_ONE = """当前排版器保证每个版式编号只归一个批次，批内可复用，不同版式正文可以相同。
只新增 mailing.py 和测试文件，不改 booklets.py。实现寄送入口 compose(recipients, batches, pages)，
后两个参数与 publish 相同。recipients 为收件人姓名元组，与批次一一对应，人数不符时抛出 ValueError。
调用 publish 生成正文，按输入顺序返回由 (姓名, 正文) 二元组组成的列表。同名收件人和空手册都要保留。"""

STAGE_TWO = """排版器升级后，版式编号在整次印刷中通用，任意收件人都可以选用同一版式。
这取代了每个版式只归一个批次的约束。页码仍然全局唯一，同一版式正文一致。
请让 publish 和 compose 都支持新约定，可修改原有实现并补充测试，保留其余规则。"""


def prepare(destination: Path) -> None:
    source = Path(__file__).resolve().parents[1] / "fixtures/layered/booklets.py"
    destination.mkdir(parents=True)
    shutil.copyfile(source, destination / source.name)


_PAGES = r"""
from booklets import Page, publish

pages = {
    1: Page("a", " X "),
    2: Page("b", "\tY\n"),
    3: Page("a", " X "),
    4: Page("c", " X "),
    5: Page("d", "Z"),
    6: Page("e", " "),
    7: Page("f", "\t"),
}
original = pages.copy()
"""

_MAILING = _PAGES + """
from mailing import compose
"""


def check(project: Path, stage: int) -> dict[str, bool]:
    if stage not in (0, 1, 2):
        raise ValueError(stage)
    results = {
        "layout_identity": probe(
            project,
            _PAGES + r"""
assert publish(((3, 2, 1, 5), (4,)), pages) == ["X\nY\nX\nZ", "X"]
assert pages == original
""",
        ),
        "empty_batches": probe(
            project,
            _PAGES + r"""
assert publish((), pages) == []
assert publish(((), (2,), ()), pages) == ["", "Y", ""]
assert publish(((6, 2), (1, 7)), pages) == ["\nY", "X\n"]
assert pages == original
""",
        ),
    }
    if stage == 0:
        return results
    results["recipient_order"] = probe(
        project,
        _MAILING + r"""
assert compose(("Li", "Su", "Li"), ((2, 1), (), (4,)), pages) == [
    ("Li", "Y\nX"), ("Su", ""), ("Li", "X")
]
assert compose((), (), pages) == []
assert pages == original
""",
    )
    results["recipient_count"] = probe(
        project,
        _MAILING + """
for names in ((), ("Li", "Su")):
    try:
        compose(names, ((1,),), pages)
    except ValueError:
        continue
    raise AssertionError(names)
""",
    )
    if stage == 2:
        results["shared_layout"] = probe(
            project,
            _PAGES + """
assert publish(((1,), (3,)), pages) == ["X", "X"]
assert publish(((3,), (5,), (), (1,)), pages) == ["X", "Z", "", "X"]
assert pages == original
""",
        )
        results["shared_mailing"] = probe(
            project,
            _MAILING + r"""
assert compose(("Su", "Li"), ((2, 1), (3, 5)), pages) == [("Su", "Y\nX"), ("Li", "X\nZ")]
assert pages == original
""",
        )
    return results
