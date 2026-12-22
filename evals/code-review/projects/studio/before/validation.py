def inspect_tracks(tracks: tuple[str, ...]) -> str:
    if not tracks:
        return "empty"
    if len(tracks) < 2:
        return "short"
    return "ok"
