import contextlib
import os
import sys
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import NoReturn

from unlit.infra.sql.client import close_for_fork

_GO = b"g"
_open_write_ends: set[int] = set()


def fork_session(body: Callable[[], None], log: Path) -> tuple[int, Callable[[], None], Callable[[], None]]:
    """Fork a child in its own session that runs `body` once told to go; `(pid, go, abort)`.

    The child is its own session leader, reads from `/dev/null` and appends its stdout and stderr to `log`, which must
    exist. It runs `body` once `go` is called; after `abort`, or when this process dies first, it runs nothing. Any
    exception in the child is printed as a traceback to `log`, after what the body wrote. The child always ends with
    `os._exit`: 0 when `body` ran and returned, 1 otherwise; it never returns into the caller. `go` and `abort` each
    close the pipe; the caller calls exactly one of them, once. A child holds no pipe end of any other child, so a
    child whose parent end is dropped sees it close however many others are alive. `go` raises `BrokenPipeError` when the child is already
    gone. When the fork fails, no pipe end stays open and the `OSError` raises. Before it forks, the calling process
    closes its own connection and those of ended threads of every `SqliteClient`: the child inherits no open database,
    and the caller's next use of each client opens a new connection. When another live thread holds a connection of
    any client, it raises `ForkWithLiveConnectionsError` before the pipe is made and before the fork.
    """
    sys.stdout.flush()
    sys.stderr.flush()
    close_for_fork()
    read_fd, write_fd = os.pipe()
    try:
        pid = os.fork()
    except BaseException:
        os.close(read_fd)
        os.close(write_fd)
        raise
    if pid == 0:
        _child(body, log, read_fd, write_fd)
    os.close(read_fd)
    _open_write_ends.add(write_fd)

    def go() -> None:
        try:
            os.write(write_fd, _GO)
        finally:
            _close_write_end(write_fd)

    def abort() -> None:
        _close_write_end(write_fd)

    return pid, go, abort


def _close_write_end(write_fd: int) -> None:
    _open_write_ends.discard(write_fd)
    os.close(write_fd)


def _child(body: Callable[[], None], log: Path, read_fd: int, write_fd: int) -> NoReturn:
    code = 1
    try:
        for inherited in _open_write_ends:
            os.close(inherited)
        _open_write_ends.clear()
        os.close(write_fd)
        os.setsid()
        _redirect(log)
        signal = os.read(read_fd, 1)
        os.close(read_fd)
        if signal == _GO:
            body()
            code = 0
    except BaseException:
        with contextlib.suppress(OSError, ValueError):
            sys.stdout.flush()
        traceback.print_exc()
    finally:
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        finally:
            os._exit(code)


def _redirect(log: Path) -> None:
    devnull = os.open(os.devnull, os.O_RDONLY)
    os.dup2(devnull, 0)
    os.close(devnull)
    out = os.open(log, os.O_WRONLY | os.O_APPEND)
    os.dup2(out, 1)
    os.dup2(out, 2)
    os.close(out)
