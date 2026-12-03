import threading
from dataclasses import FrozenInstanceError, fields
from typing import get_args

import pytest

from unlit.modules.harness.domain.published import (
    ISOLATION_NONE_WARNING,
    Isolation,
    IsolationRequest,
    Killable,
    LauncherMode,
    LaunchHandle,
    Spawned,
)


def _nothing() -> None:
    return None


def test_a_spawned_child_shows_its_pid_go_and_abort_in_this_order():
    spawned = Spawned(pid=4242, go=_nothing, abort=_nothing)
    assert ([field.name for field in fields(spawned)], spawned.pid) == (["pid", "go", "abort"], 4242)


def test_a_spawned_child_cannot_be_changed():
    spawned = Spawned(pid=4242, go=_nothing, abort=_nothing)
    with pytest.raises(FrozenInstanceError):
        setattr(spawned, "pid", 1)


def test_the_none_warning_is_its_whole_text():
    assert isinstance(ISOLATION_NONE_WARNING, str)
    assert ISOLATION_NONE_WARNING == (
        "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"
    )


def test_isolation_is_a_frozen_value_equal_by_value():
    isolation = Isolation("direct", None)

    assert (isolation == Isolation("direct", None), isolation == Isolation("bwrap", None)) == (True, False)
    assert (isolation.mode, isolation.warning) == ("direct", None)
    with pytest.raises(FrozenInstanceError):
        isolation.mode = "bwrap"


def test_the_modes_and_the_requests_are_four_names_each():
    assert get_args(LauncherMode) == ("direct", "bwrap", "unshare", "container")
    assert get_args(IsolationRequest) == ("auto", "bwrap", "unshare", "none")


class Counting:
    """Stands in for a started process: `kill` counts how often it was asked to die."""

    def __init__(self) -> None:
        self.asks = 0

    def kill(self) -> None:
        self.asks += 1


class Refusing:
    """Stands in for a process whose `kill` raises."""

    def kill(self) -> None:
        raise OSError("kill refused")


class ReadingTheHandle:
    """Stands in for a process whose `kill` reads the handle it is attached to, and records what it read."""

    def __init__(self, handle: LaunchHandle) -> None:
        self.handle = handle
        self.seen: list[bool] = []

    def kill(self) -> None:
        self.seen.append(self.handle.killed)


def _kill_after(start: threading.Barrier, handle: LaunchHandle) -> None:
    start.wait()
    handle.kill()


def test_a_counting_stand_in_is_a_killable():
    process: Killable = Counting()
    process.kill()
    assert isinstance(process, Counting)


def test_a_new_handle_is_not_killed_and_asks_nothing():
    handle, process = LaunchHandle(), Counting()

    handle.attach(process)

    assert (handle.killed, process.asks) == (False, 0)


def test_a_kill_asks_an_attached_process_once():
    handle, process = LaunchHandle(), Counting()
    handle.attach(process)

    handle.kill()

    assert (handle.killed, process.asks) == (True, 1)


def test_a_process_attached_after_the_kill_is_asked_at_once():
    handle, process = LaunchHandle(), Counting()
    handle.kill()

    handle.attach(process)

    assert (handle.killed, process.asks) == (True, 1)


def test_one_kill_asks_every_attached_process_once():
    handle, first, second = LaunchHandle(), Counting(), Counting()
    handle.attach(first)
    handle.attach(second)

    handle.kill()

    assert (first.asks, second.asks) == (1, 1)


def test_a_second_kill_asks_every_attached_process_again():
    handle, first, second = LaunchHandle(), Counting(), Counting()
    handle.attach(first)
    handle.attach(second)

    handle.kill()
    handle.kill()

    assert (handle.killed, first.asks, second.asks) == (True, 2, 2)


def test_a_kill_that_raises_propagates_and_the_handle_still_reads_killed():
    handle = LaunchHandle()
    handle.attach(Refusing())

    with pytest.raises(OSError, match="kill refused"):
        handle.kill()

    assert handle.killed is True


def test_a_process_asked_to_die_may_read_the_handle():
    handle = LaunchHandle()
    on_kill, on_attach = ReadingTheHandle(handle), ReadingTheHandle(handle)
    handle.attach(on_kill)

    handle.kill()
    handle.attach(on_attach)

    assert (on_kill.seen, on_attach.seen) == ([True], [True])


def test_a_kill_racing_an_attach_always_asks_the_process_once():
    for _ in range(200):
        handle, process, start = LaunchHandle(), Counting(), threading.Barrier(2)
        killer = threading.Thread(target=_kill_after, args=(start, handle))
        killer.start()
        start.wait()
        handle.attach(process)
        killer.join()

        assert (handle.killed, process.asks) == (True, 1)
