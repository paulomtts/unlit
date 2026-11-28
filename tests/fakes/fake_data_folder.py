class FakeDataFolder:
    def __init__(self, registered: int | None = 0) -> None:
        self._registered = registered

    def registered(self) -> int | None:
        return self._registered

    def erase(self) -> None:
        self._registered = None
