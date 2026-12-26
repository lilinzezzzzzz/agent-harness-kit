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
        return _Frame(self.initial, previous).resolve(current)


class _Frame:
    def __init__(self, origin: int, checkpoint: int) -> None:
        self.references = {"base": origin, "cursor": checkpoint}
        self.active: set[str] = set()

    def resolve(self, value: int) -> tuple[bool, bool]:
        for channel, reference in self.references.items():
            if value == reference:
                continue
            self.active.add(channel)
        return self._export(("base", "cursor"))

    def _export(self, channels: tuple[str, str]) -> tuple[bool, bool]:
        enabled = True
        flags = []
        for channel in channels:
            if enabled:
                enabled = channel in self.active
            flags.append(enabled)
        return flags[0], flags[1]


def test_preview() -> None:
    view = Preview(10)
    assert view.preview(20)[0]
    assert view.preview(20) == (True, False)
