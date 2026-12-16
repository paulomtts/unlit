from collections.abc import Iterator
from itertools import count
from uuid import UUID


class FakeIdSource:
    """`IdSource`: given ids, `new` answers them in order and then raises `StopIteration`; given none, it answers
    `UUID(int=1)`, `UUID(int=2)`, and so on without end, each instance counting from 1 on its own."""

    def __init__(self, *ids: UUID) -> None:
        self._ids: Iterator[UUID] = iter(ids) if ids else (UUID(int=n) for n in count(1))

    def new(self) -> UUID:
        return next(self._ids)
