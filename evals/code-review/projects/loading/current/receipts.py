import json

from manifest import Run
from settings import FIELDS


def issue(run: Run, rows: tuple[tuple[str, int], ...]) -> str:
    values = {"run": run.number, "rev": run.revision, "lines": rows}
    return json.dumps([values[key] for key in FIELDS])
