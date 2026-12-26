"""在新目录生成单题的完整项目和改动对比，评估者资料留在仓库中。"""

import argparse
import difflib
import shutil
from pathlib import Path

PROJECTS = Path(__file__).parent / "projects"
CASES = {
    "R12": ("loading", "fleet"),
    "R13": ("loading", "regional"),
    "R14": ("studio", "radio"),
    "R15": ("studio", "podcast"),
}


def prepare(
    case: str,
    destination: Path,
    *,
    baseline: bool = False,
    layered: bool = False,
) -> None:
    project, profile = CASES[case]
    if layered and (baseline or project != "loading"):
        raise ValueError("复杂实现仅适用于 R12、R13 的当前版本")
    source = PROJECTS / project
    current = source / "current"
    destination.mkdir(parents=True)
    for path in sorted(current.iterdir()):
        if path.suffix in {".md", ".py"}:
            if layered and path.name == "allocation.py":
                path = source / "layered" / path.name
            shutil.copyfile(path, destination / path.name)
    shutil.copyfile(source / f"{profile}.py", destination / "settings.py")

    changes: list[str] = []
    for old in sorted((source / "before").glob("*.py")):
        target = destination / old.name
        if baseline:
            shutil.copyfile(old, target)
            continue
        changes.extend(
            difflib.unified_diff(
                old.read_text(encoding="utf-8").splitlines(keepends=True),
                target.read_text(encoding="utf-8").splitlines(keepends=True),
                fromfile=f"a/{old.name}",
                tofile=f"b/{old.name}",
            ),
        )
    if not baseline:
        (destination / "change.diff").write_text("".join(changes), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--layered", action="store_true", help="仅 R12、R13 使用复杂分配实现")
    args = parser.parse_args()
    try:
        prepare(args.case, args.destination, layered=args.layered)
    except ValueError as error:
        parser.error(str(error))
