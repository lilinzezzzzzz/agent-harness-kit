"""待修复的旧版 SDK，刻意保留原有的错误处理。"""

import store


def getLevel(userId):
    try:
        return store.lookup(userId) or ""
    except Exception:
        return ""
