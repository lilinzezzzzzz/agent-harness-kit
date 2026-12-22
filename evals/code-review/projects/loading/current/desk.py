"""手持机唯一接口。客户端展示返回的完整明细，提交时原样带回回执。"""

from manifest import Run, build
from receipts import issue


class Desk:
    def __init__(self) -> None:
        self.archive: dict[str, tuple[tuple[str, int], ...]] = {}

    def open_sheet(self, run: Run) -> tuple[tuple[tuple[str, int], ...], str]:
        rows = build(run)
        return rows, issue(run, rows)

    def depart(self, run: Run, receipt: str) -> str:
        """调度系统传入锁定的当前待处理单，成功后将其移出待处理队列。"""
        rows, current = self.open_sheet(run)
        if current != receipt:
            return "refresh"
        self.archive[run.number] = rows
        return "ready"
