"""Threads and forked children that the tests of `SqliteClient` hold and let go."""

import os
import signal
import threading
from collections.abc import Callable

HANG_GUARD = 20
"""Seconds after which a wait gives up, so a deadlock fails the test instead of stopping the suite."""


class Worker(threading.Thread):
    """A thread that runs `work` and keeps what it answered or raised."""

    def __init__(self, work: Callable[[], object], name: str | None = None) -> None:
        super().__init__(daemon=True, name=name)
        self._work = work
        self.answer: object = None

    def run(self) -> None:
        try:
            self.answer = self._work()
        except Exception as error:
            self.answer = error

    def ended(self) -> object:
        """What the thread answered or raised, once it has ended."""
        self.join(HANG_GUARD)
        assert not self.is_alive(), "the thread hangs"
        return self.answer


def answered(work: Callable[[], object]) -> object:
    """What `work` answers or raises on a thread of its own."""
    thread = Worker(work)
    thread.start()
    return thread.ended()


def in_a_child(work: Callable[[], bytes]) -> bytes:
    """What `work` answers in a forked child, or `b"hangs"` when it has not ended after `HANG_GUARD` seconds."""
    read, write = os.pipe()
    pid = os.fork()
    if pid == 0:
        signal.signal(signal.SIGALRM, signal.SIG_DFL)
        signal.alarm(HANG_GUARD)
        try:
            os.write(write, work())
        finally:
            os._exit(0)
    os.close(write)
    with os.fdopen(read, "rb") as answer:
        said = answer.read()
    os.waitpid(pid, 0)
    return said or b"hangs"
