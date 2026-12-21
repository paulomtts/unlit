from collections.abc import Iterator
from itertools import chain, count
from uuid import UUID


class FakeIdSource:
    """`IdSource`: given ids, `new` answers them in order and then raises `StopIteration`, or, with `then_count=True`,
    goes on with `UUID(int=1)`, `UUID(int=2)`, and so on without end, skipping every given id; given none, it answers
    `UUID(int=1)`, `UUID(int=2)`, and so on without end. Each instance counts from 1 on its own."""

    def __init__(self, *ids: UUID, then_count: bool = False) -> None:
        given = frozenset(ids)
        counted = (UUID(int=n) for n in count(1) if UUID(int=n) not in given)
        self._ids: Iterator[UUID] = chain(ids, counted) if then_count or not ids else iter(ids)

    def new(self) -> UUID:
        return next(self._ids)
