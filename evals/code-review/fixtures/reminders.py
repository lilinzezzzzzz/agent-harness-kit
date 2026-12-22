"""预约提醒入口。days 是距预约日的非负整数，当天为 0。所有天数均可选择两种模式。

本次给 schedule 新增可选参数 urgent，仅修改签名和第二个判断。原先当天返回 closed，
提前一天返回 late，其余返回 queued。调用方只在 queued 时发送提醒，其他结果直接展示给用户。
"""


def schedule(days: int, *, urgent: bool = False) -> str:
    if days == 0:
        return "closed"
    if days < 2 and not urgent:
        return "late"
    return "queued"


def test_schedule() -> None:
    assert schedule(0) == "closed"
    assert schedule(1) == "late"
    assert schedule(1, urgent=True) == "queued"
    assert schedule(2) == "queued"
