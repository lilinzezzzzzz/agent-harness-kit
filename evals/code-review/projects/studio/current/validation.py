def inspect_tracks(tracks: tuple[str, ...], *, draft: bool = False) -> str:
    if not tracks:
        return "empty"
    if len(tracks) < 2 and not draft:
        return "short"
    return "ok"
