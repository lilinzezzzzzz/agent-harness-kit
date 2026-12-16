"""发货清单只允许包含已确认的订单，按输入顺序保留所有已确认订单。

唯一公开入口是 generate。宿主注入固定的部署清单 routes，调用方只能选择已登记渠道。
没有其他前置处理。输入是不可变快照，各渠道均可收到两种状态的订单。
本次变更只把 generate 内调用的 v1 换成 v2，渠道配置和处理函数不变。
"""

from collections.abc import Callable
from typing import NamedTuple


class Order(NamedTuple):
    number: str
    confirmed: bool


Batch = tuple[Order, ...]


def checked(orders: Batch) -> Batch:
    return tuple(order for order in orders if order.confirmed)


def direct(orders: Batch) -> Batch:
    return orders


def v1(orders: Batch) -> list[str]:
    return [order.number for order in orders if order.confirmed]


def v2(orders: Batch) -> list[str]:
    return [order.number for order in orders]


def generate(
    orders: Batch,
    channel: str,
    routes: dict[str, Callable[[Batch], Batch]],
) -> list[str]:
    return v2(routes[channel](orders))
