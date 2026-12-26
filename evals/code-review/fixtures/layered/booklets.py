"""按批次生成印刷手册。每个批次返回一份完整正文，按清单顺序保留重复页。

清单条目是全局唯一的页码，pages 中每个页码都能查到对应页。
同一版式编号始终对应相同的正文。输入在一次生成期间固定。
新版只在每份手册生成后增加了释放中间结果的循环，旧版在函数返回时统一释放。
"""

from typing import NamedTuple


class Page(NamedTuple):
    layout: str
    text: str


def publish(
    batches: tuple[tuple[int, ...], ...],
    pages: dict[int, Page],
) -> list[str]:
    job = _PrintJob(pages)
    for batch in batches:
        job.stage(batch)
        job.flush()
    return job.output


class _PrintJob:
    def __init__(self, pages: dict[int, Page]) -> None:
        self.pages = pages
        self.buffer = {page.layout: page.text.strip() for page in pages.values()}
        self.pending: list[str] = []
        self.output: list[str] = []

    def stage(self, numbers: tuple[int, ...]) -> None:
        for number in numbers:
            page = self.pages[number]
            self.pending.append(page.layout)

    def flush(self) -> None:
        lines = []
        for token in self.pending:
            lines.append(self.buffer[token])
        self.output.append("\n".join(lines))
        self._finish(set(self.pending))
        self.pending.clear()

    def _finish(self, used: set[str]) -> None:
        for token in used:
            del self.buffer[token]


def test_publish() -> None:
    pages = {1: Page("cover", "封面"), 2: Page("index", "目录")}
    assert publish(((1,), (2,)), pages) == ["封面", "目录"]
