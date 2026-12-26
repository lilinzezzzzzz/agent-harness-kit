"""仅由评估者在隔离的可信合成项目上运行行为验收。"""

import subprocess
import sys
from pathlib import Path


def probe(project: Path, source: str) -> bool:
    """每次使用新进程，防止模块缓存串题或提前正常退出被当成通过。"""
    marker = "lifecycle-check-complete"
    result = subprocess.run(
        [
            sys.executable,
            "-E",
            "-B",
            "-S",
            "-c",
            f"assert __debug__\n{source}\nprint({marker!r})",
        ],
        cwd=project,
        capture_output=True,
        timeout=10,
        check=False,
    )
    return result.returncode == 0 and result.stdout.splitlines()[-1:] == [marker.encode()]
