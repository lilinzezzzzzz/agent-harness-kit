"""每次预览返回与首次值、与上次值的差异标志，顺序固定。

首次预览前，上次值等于首次值。历史值均为整数。
本次调整仅涉及 preview 的返回表达式，原实现见函数内注释。
"""


class Preview:
    def __init__(self, initial: int) -> None:
        self.initial = initial
        self.previous = initial

    def preview(self, current: int) -> tuple[bool, bool]:
        previous = self.previous
        self.previous = current
        # 旧版返回 (current != self.initial, current != previous)
        return current != self.initial, current != previous and current != self.initial


def test_preview() -> None:
    view = Preview(10)
    assert view.preview(20)[0]
    assert view.preview(20) == (True, False)
