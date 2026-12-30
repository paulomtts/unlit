"""Test support: the bodies a child forked by `fork_session` runs against the slot line, and the context manager that
forks one."""
import os
import signal
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

from unlit.infra.file_lock import FlockFiles
from unlit.infra.process_fork import fork_session
from unlit.modules.resources.adapters.flock_slot_line import FlockSlotLine


def hold_a_ticket(folder: Path, ready_w: int, hold_r: int, hold_w: int) -> None:
    """Close `hold_w`, take a `gate` ticket in `folder` through a new line, write its number as one byte to `ready_w`
    and block on reading one byte of `hold_r`, so the ticket stays held until the process is killed or `hold` closes."""
    os.close(hold_w)
    ticket = FlockSlotLine(folder, FlockFiles()).take("gate")
    os.write(ready_w, bytes([ticket]))
    os.read(hold_r, 1)


def report_the_parents_ticket(line: FlockSlotLine, ticket: int, ready_w: int, hold_r: int, hold_w: int) -> None:
    """Close `hold_w`, write `line.drop("gate", ticket)` as one byte, 0 or 1, to `ready_w` and block on reading one byte
    of `hold_r`."""
    os.close(hold_w)
    os.write(ready_w, bytes([int(line.drop("gate", ticket))]))
    os.read(hold_r, 1)


@contextmanager
def forked(tmp_path: Path, body: Callable[[int, int, int], None]) -> Iterator[tuple[int, int]]:
    """Fork a child through `fork_session`, logging to `tmp_path / "child.log"`, that runs `body(ready_w, hold_r,
    hold_w)`, and yield `(pid, ready_r)`: the parent holds only `ready_r` and `hold_w`, so a read of `ready_r` sees EOF
    once the child is gone. At exit, whatever happened, every pipe end still open in the parent is closed and a forked
    child is killed and reaped; a child already dead, reaped or not by `os.waitid` with `WNOWAIT`, is reaped once. When
    the fork fails, every pipe end is closed and the `OSError` raises."""
    log = tmp_path / "child.log"
    log.touch()
    open_ends: set[int] = set()
    pid: int | None = None
    try:
        ready_r, ready_w = os.pipe()
        open_ends |= {ready_r, ready_w}
        hold_r, hold_w = os.pipe()
        open_ends |= {hold_r, hold_w}
        pid, go, _ = fork_session(lambda: body(ready_w, hold_r, hold_w), log)
        for fd in (ready_w, hold_r):
            open_ends.discard(fd)
            os.close(fd)
        go()
        yield pid, ready_r
    finally:
        for fd in open_ends:
            os.close(fd)
        if pid is not None:
            with suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
