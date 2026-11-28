from uuid import UUID


class FakeIdSource:
    def __init__(self, *ids: UUID) -> None:
        self._ids = iter(ids)

    def new(self) -> UUID:
        return next(self._ids)
