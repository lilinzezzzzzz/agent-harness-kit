from channel import encode
from library import Library


def apply_edit(library: Library, tracks: tuple[str, ...], *, publish: bool) -> str:
    command = encode(tracks, publish=publish)
    return library.handle(command, tracks)
