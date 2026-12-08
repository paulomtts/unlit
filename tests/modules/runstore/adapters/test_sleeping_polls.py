import os
import socket
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from unlit.modules.runstore.adapters.sleeping_polls import POLL_SECONDS, SleepingPolls


def _bounded(slept: list[float]) -> list[bool]:
    polls = SleepingPolls(sleep=slept.append, max_polls=2)
    return [polls.wait() for _ in range(3)]


def _unbounded(slept: list[float]) -> list[bool]:
    polls = SleepingPolls(sleep=slept.append)
    return [polls.wait() for _ in range(100)]


def _own_seconds(slept: list[float]) -> list[bool]:
    polls = SleepingPolls(seconds=1.5, sleep=slept.append, max_polls=1)
    return [polls.wait(), polls.wait()]


@pytest.mark.parametrize("wait, answers, slept", [
    pytest.param(_bounded, [True, True, False], [0.25, 0.25], id="bound-reached-does-not-sleep"),
    pytest.param(_unbounded, [True] * 100, [0.25] * 100, id="unbounded-by-default"),
    pytest.param(_own_seconds, [True, False], [1.5], id="own-seconds"),
])
def test_sleeping_polls(wait, answers, slept):
    seen: list[float] = []
    assert (wait(seen), seen, POLL_SECONDS) == (answers, slept, 0.25)


@contextmanager
def _pipe(root: Path, reader_open: bool = True) -> Iterator[int]:
    read, write = os.pipe()
    if not reader_open:
        os.close(read)
    try:
        yield write
    finally:
        os.close(write)
        if reader_open:
            os.close(read)


@contextmanager
def _socket(root: Path, peer: str = "open") -> Iterator[int]:
    ours, theirs = socket.socketpair()
    with ours, theirs:
        if peer == "closed":
            theirs.close()
        elif peer == "stopped-writing":
            theirs.shutdown(socket.SHUT_WR)
        yield ours.fileno()


@contextmanager
def _file(root: Path) -> Iterator[int]:
    with (root / "out.log").open("wb") as out:
        yield out.fileno()


@contextmanager
def _null(root: Path) -> Iterator[int]:
    with open(os.devnull, "wb") as out:
        yield out.fileno()


@contextmanager
def _terminal(root: Path) -> Iterator[int]:
    controller, terminal = os.openpty()
    try:
        yield terminal
    finally:
        os.close(terminal)
        os.close(controller)


@contextmanager
def _hung_up_terminal(root: Path) -> Iterator[int]:
    controller, terminal = os.openpty()
    os.close(controller)
    try:
        yield terminal
    finally:
        os.close(terminal)


@contextmanager
def _closed(root: Path) -> Iterator[int]:
    with _pipe(root) as write:
        unused = os.dup(write)
    os.close(unused)
    yield unused


@pytest.mark.parametrize("output, goes_on", [
    pytest.param(_pipe, True, id="pipe-with-a-reader"),
    pytest.param(lambda root: _pipe(root, reader_open=False), False, id="pipe-without-a-reader"),
    pytest.param(_socket, True, id="socket-with-a-peer"),
    pytest.param(lambda root: _socket(root, "closed"), False, id="socket-without-a-peer"),
    pytest.param(lambda root: _socket(root, "stopped-writing"), True, id="socket-whose-peer-only-reads"),
    pytest.param(_file, True, id="file"),
    pytest.param(_null, True, id="null-device"),
    pytest.param(_terminal, True, id="open-terminal"),
    pytest.param(_hung_up_terminal, True, id="hung-up-terminal"),
    pytest.param(_closed, True, id="closed-descriptor"),
])
def test_polling_stops_once_nobody_can_read_the_output(tmp_path, output, goes_on):
    slept: list[float] = []

    with output(tmp_path) as descriptor:
        answer = SleepingPolls(sleep=slept.append, output=descriptor).wait()

    assert (answer, len(slept)) == (goes_on, int(goes_on))
