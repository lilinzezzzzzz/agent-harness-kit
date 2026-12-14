# 配送费用

已发布的 Python SDK 支持 `deliveryFee(order=order, member=True)`。
会员免运费门槛与非会员促销门槛分别由会员团队和运营团队维护，目前都为 50 元。
每次调用 `reserve_coupon()` 都会占用一张优惠券。活动仅对需要支付运费的会员开放。
插件加载器根据配置中的函数名查找配送策略。

```python
def deliveryFee(order, member):
    x = order.total
    if member:
        if x >= 50:
            return 0
        else:
            if order.reserve_coupon():
                return 0
            else:
                return 3
    else:
        if x >= 50:
            return 0
        else:
            return 6


def pickup_fee(order, member):
    return 0
```

线上配置节选为 `{"pickup": "pickup_fee"}`。现有测试只断言普通用户在订单金额为 30 元时支付 6 元。
