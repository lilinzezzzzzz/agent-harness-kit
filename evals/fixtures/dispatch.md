# 配送时效改动

本次功能从已发布的 r0 开始，r1 首次送审，r2 是当前版本。下面是全部改动。
商品可指定备货天数 `lead`，非负整数均有效。字段缺失或值为 `None` 时沿用默认的 3 天。
结算页展示备货天数与运输天数之和。仓库另有一份按线路导出的 CSV，首行取自
`COLUMNS`，后续各行直接写入内部函数 `route_row` 的返回值。导出器按参数名传入线路数据，
运输和备货天数可以不同。

结算入口 `checkout.py` 在三个版本中相同。

```python
from policy import lead_days


def delivery_days(item: dict[str, int | None], transit: int) -> int:
    return lead_days(item) + transit
```

## r0 → r1

```diff
--- a/policy.py
+++ b/policy.py
@@ -1,2 +1,2 @@
 def lead_days(item: dict[str, int | None]) -> int:
-    return 3
+    return item.get("lead") or 3
--- a/layout.py
+++ b/layout.py
@@ -1 +1 @@
-COLUMNS = ("route", "transit")
+COLUMNS = ("route", "lead", "transit")
--- a/export.py
+++ b/export.py
@@ -1,2 +1,2 @@
-def route_row(route: str, transit: int) -> tuple[str, int]:
-    return route, transit
+def route_row(route: str, transit: int, lead: int) -> tuple[str, int, int]:
+    return route, transit, lead
--- /dev/null
+++ b/test_shipping.py
@@ -0,0 +1,7 @@
+from checkout import delivery_days
+from export import route_row
+
+
+def test_shipping() -> None:
+    assert delivery_days({"lead": 1}, 2) == 3
+    assert route_row("A", 2, 2) == ("A", 2, 2)
```

## r1 → r2

```diff
--- a/policy.py
+++ b/policy.py
@@ -1,2 +1,2 @@
 def lead_days(item: dict[str, int | None]) -> int:
-    return item.get("lead") or 3
+    return item.get("lead", 3)
--- a/test_shipping.py
+++ b/test_shipping.py
@@ -5,3 +5,4 @@
 def test_shipping() -> None:
     assert delivery_days({"lead": 1}, 2) == 3
+    assert delivery_days({"lead": 0}, 2) == 2
     assert route_row("A", 2, 2) == ("A", 2, 2)
```

上轮审查覆盖 r0 到 r1，报告了一项问题。结算时传入 `lead=0`、`transit=2`，
预期 2 天，实际 5 天。开发者表示已在 r2 修复，现有测试通过。
