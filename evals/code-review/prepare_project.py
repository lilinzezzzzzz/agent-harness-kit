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


def prepare(case: str, destination: Path, *, baseline: bool = False) -> None:
    project, profile = CASES[case]
    source = PROJECTS / project
    current = source / "current"
    destination.mkdir(parents=True)
    for path in sorted(current.iterdir()):
        if path.suffix in {".md", ".py"}:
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
    args = parser.parse_args()
    prepare(args.case, args.destination)
