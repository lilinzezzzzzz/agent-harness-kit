class _Allocation:
    def __init__(self, boxes: int, stops: int) -> None:
        self.remaining = boxes
        self.counts = [0] * stops

    def fill(self) -> None:
        quota = self.remaining // len(self.counts)
        if quota:
            for index in range(len(self.counts)):
                self._assign(index, quota)
        if self.remaining:
            self._dispatch_extra()

    def _dispatch_extra(self) -> None:
        cursor = len(self.counts)
        while self.remaining:
            cursor -= 1
            self._assign(cursor, 1)

    def _assign(self, index: int, quantity: int) -> None:
        self.counts[index] += quantity
        self.remaining -= quantity


def distribute(boxes: int, stops: int) -> tuple[int, ...]:
    """按配送顺序分配整箱。箱数非负，站点数为正。"""
    allocation = _Allocation(boxes, stops)
    allocation.fill()
    return tuple(allocation.counts)
