from typing import Protocol, runtime_checkable
from uuid import UUID


@runtime_checkable
class IdSource(Protocol):
    def new(self) -> UUID:
        """A fresh uuid4, a different one on every call."""
        ...
