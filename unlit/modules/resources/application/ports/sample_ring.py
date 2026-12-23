from collections.abc import Callable
from typing import Protocol


class SampleRing(Protocol):
    """The bytes of the machine's sample ring: a file of a fixed size, changed by one process at a time under an
    exclusive lock taken without waiting, read by anyone without a lock."""

    def read(self) -> bytes:
        """The whole ring, read without a lock; `b""` when it is missing. Writes nothing. Raises any other `OSError`."""
        ...

    def append(self, edit: Callable[[bytes], tuple[int, bytes] | None]) -> bool:
        """Take the lock without waiting; `False`, with nothing read, called or written, when another holder has it.
        Holding it: call `edit` once with the whole ring (`b""` for a missing or empty one); an answer
        `(offset, data)` writes `data` at `offset` and then makes the ring its fixed size, cutting or zero-filling its
        end; a `None` answer writes nothing. Returns `True`. The lock is released whatever happens; the `OSError` of a
        file system without locks, and whatever `edit` or the file raise, propagate, and nothing is written when `edit`
        raises."""
        ...
