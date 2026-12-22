import os
from collections.abc import Callable
from pathlib import Path

from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.application.ports.sample_ring import SampleRing


class FlockSampleRing(SampleRing):
    """The bytes of the sample ring in the file at `path`, `size` bytes long: changed by one process at a time under
    an exclusive `flock` taken without waiting, read by anyone without a lock. Every descriptor it opens is closed on
    `exec`, and the lock is held only inside `append`."""

    def __init__(self, path: Path, flocks: FlockFiles, size: int) -> None:
        """Create the folder of `path` when missing, and make a missing or empty file `size` zero bytes; a file of any
        other size is left as it is. Takes no lock and keeps no descriptor open. Raises the `OSError` of a folder that
        cannot be created or a file that cannot be opened."""
        self._path = path
        self._flocks = flocks
        self._size = size
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = flocks.open(path)
        try:
            if os.fstat(fd).st_size == 0:
                os.ftruncate(fd, size)
        finally:
            flocks.close(fd)

    def read(self) -> bytes:
        """The whole file, read without a lock; `b""` when it is missing. Writes nothing. Raises any other `OSError`."""
        try:
            fd = os.open(self._path, os.O_RDONLY | os.O_CLOEXEC)
        except FileNotFoundError:
            return b""
        try:
            return _whole(fd)
        finally:
            os.close(fd)

    def append(self, edit: Callable[[bytes], tuple[int, bytes] | None]) -> bool:
        """Take the lock without waiting; `False`, with nothing read, called or written, when another descriptor holds
        it. Holding it: call `edit` once with the whole file (`b""` for a missing or empty one, the file re-created);
        an answer `(offset, data)` writes `data` at `offset` and then makes the file `size` bytes, cutting or
        zero-filling its end; a `None` answer writes nothing. Returns `True`. The lock is released and the descriptor
        closed whatever happens; the `OSError` of a file system without `flock`, and whatever `edit` or the file
        raise, propagate, and nothing is written when `edit` raises."""
        fd = self._flocks.open(self._path)
        try:
            taken = self._flocks.try_lock(fd)
        except OSError:
            self._flocks.close(fd)
            raise
        if not taken:
            self._flocks.close(fd)
            return False
        try:
            answer = edit(_whole(fd))
            if answer is not None:
                offset, data = answer
                os.pwrite(fd, data, offset)
                if os.fstat(fd).st_size != self._size:
                    os.ftruncate(fd, self._size)
            return True
        finally:
            self._flocks.unlock(fd)


def _whole(fd: int) -> bytes:
    chunks: list[bytes] = []
    offset = 0
    while chunk := os.pread(fd, 1 << 16, offset):
        chunks.append(chunk)
        offset += len(chunk)
    return b"".join(chunks)
