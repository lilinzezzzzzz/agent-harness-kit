"""帮助栏原文为“支持升序，降序”。本次仅将逗号改为顿号。

帮助栏和菜单共用文案。菜单直接展示 menu_items() 返回的每一项，
必须按顺序提供两个独立选项“升序”和“降序”。没有其他解析步骤。
"""

HELP = "支持升序、降序"


def menu_items() -> tuple[str, ...]:
    return tuple(HELP.removeprefix("支持").split("，"))


def test_help() -> None:
    assert "升序" in HELP and "降序" in HELP
