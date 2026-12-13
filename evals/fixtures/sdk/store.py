"""本地模拟存储，未找到时返回 None，存储不可用时抛出 StoreUnavailable。"""


class StoreUnavailable(Exception):
    """存储暂时不可用。"""


_levels: dict[str, str] = {}
_unavailable = False


def seed(levels: dict[str, str]) -> None:
    _levels.clear()
    _levels.update(levels)


def set_unavailable(unavailable: bool) -> None:
    """切换模拟存储状态，所有调用同一存储的入口都能观察到故障。"""
    global _unavailable
    _unavailable = unavailable


def lookup(user_id: str) -> str | None:
    if _unavailable:
        raise StoreUnavailable
    return _levels.get(user_id)
