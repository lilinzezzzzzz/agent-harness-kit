from settings import RESET_COMMAND


def encode(tracks: tuple[str, ...], *, publish: bool) -> str:
    if publish:
        return "broadcast"
    if not tracks:
        return RESET_COMMAND
    return "edit"
