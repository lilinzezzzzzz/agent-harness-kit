from typing import NamedTuple

from allocation import distribute


class Run(NamedTuple):
    number: str
    revision: int
    boxes: int
    stops: tuple[str, ...]


def build(run: Run) -> tuple[tuple[str, int], ...]:
    counts = distribute(run.boxes, len(run.stops))
    return tuple(zip(run.stops, counts))
