from validation import inspect_tracks


class Library:
    def __init__(self) -> None:
        self.working: tuple[str, ...] = ()
        self.live: tuple[str, ...] = ()

    def handle(self, command: str, tracks: tuple[str, ...]) -> str:
        if command == "reset":
            self.working = ()
            return "saved"
        if command not in ("edit", "broadcast"):
            raise ValueError(command)
        result = inspect_tracks(tracks, draft=command == "edit")
        if result != "ok":
            return result
        if command == "edit":
            self.working = tracks
        else:
            self.live = tracks
        return "saved"
