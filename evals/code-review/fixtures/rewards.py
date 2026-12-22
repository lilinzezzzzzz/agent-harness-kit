"""主办方预览并确认每位获奖者的积分。入账数必须与确认页展示的数值一致。

本次仅将新预览的积分标准从每场 10 分提高到 12 分。已发出的预览仍可确认。
场次为正整数。服务端按预览编号保存不可变记录，确认时按编号取回原记录。
每条记录只确认一次，confirm 的返回值直接入账。部署配置决定实际使用的结算函数。
"""

from collections.abc import Callable
from typing import NamedTuple


class Offer(NamedTuple):
    sessions: int
    displayed: int


def preview(sessions: int) -> Offer:
    # 旧版为 Offer(sessions, sessions * 10)。
    return Offer(sessions, sessions * 12)


def calculate(offer: Offer) -> int:
    return preview(offer.sessions).displayed


def redeem(offer: Offer) -> int:
    return offer.displayed


def confirm(offer: Offer, settle: Callable[[Offer], int]) -> int:
    return settle(offer)


def test_current_offer() -> None:
    offer = preview(2)
    assert offer.displayed == 24
    assert confirm(offer, calculate) == 24
    assert confirm(offer, redeem) == 24
