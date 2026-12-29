"""Unit: `ForkDetacher` forks a real child in its own session that runs its body only once told to go.

Each test points `sys.stdout` and `sys.stderr` back at fds 1 and 2 in its body, because pytest's capture replaces them
with objects that do not write to those fds. A child is reaped with a blocking `os.waitpid`, and every child is let go,
aborted or killed, so it always exits.
"""
import errno
import io
import os
import select
import signal
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.modules.harness.adapters.fork_detacher import ForkDetacher
from unlit.modules.harness.domain.published import Spawned


def _real_std_streams(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "stdout", sys.__stdout__)
    monkeypatch.setattr(sys, "stderr", sys.__stderr__)


def _log(tmp_path: Path) -> Path:
    log = tmp_path / "run.log"
    log.touch()
    return log


def _reap(pid: int) -> int:
    _, status = os.waitpid(pid, 0)
    return os.waitstatus_to_exitcode(status)


def test_the_body_runs_in_its_own_session_only_once_told_to_go(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _real_std_streams(monkeypatch)
    log = _log(tmp_path)
    marker = tmp_path / "ran"

    def body() -> None:
        sys.stdout.write("from the detached child\n")
        sys.stdout.flush()
        marker.write_text(f"{os.getpid()} {os.getsid(0)}", encoding="utf-8")

    spawned = ForkDetacher().spawn(body, log)
    try:
        ran_before_go = marker.exists()
    finally:
        spawned.go()
    code = _reap(spawned.pid)
    assert (ran_before_go, code, marker.read_text(encoding="utf-8")) == (False, 0, f"{spawned.pid} {spawned.pid}")
    assert "from the detached child" in log.read_text(encoding="utf-8")


def test_an_aborted_child_exits_without_running_its_body(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _real_std_streams(monkeypatch)
    log = _log(tmp_path)
    marker = tmp_path / "ran"
    spawned = ForkDetacher().spawn(marker.touch, log)
    spawned.abort()
    assert (_reap(spawned.pid), marker.exists(), log.read_text(encoding="utf-8")) == (1, False, "")


def test_a_child_whose_body_raises_leaves_its_traceback_in_the_log(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _real_std_streams(monkeypatch)
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(io.BufferedWriter(io.FileIO(1, "w", closefd=False)), encoding="utf-8"))
    log = _log(tmp_path)

    def body() -> None:
        sys.stdout.write("x" * 100_000 + "\n")
        sys.stdout.write("the last line before the raise\n")
        raise RuntimeError("engine bug in the child")

    spawned = ForkDetacher().spawn(body, log)
    spawned.go()
    code = _reap(spawned.pid)
    text = log.read_text(encoding="utf-8")
    assert (code, "RuntimeError: engine bug in the child" in text) == (1, True)
    assert text.index("the last line before the raise") < text.index("Traceback")


def test_the_child_reads_from_dev_null(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _real_std_streams(monkeypatch)
    log = _log(tmp_path)
    marker = tmp_path / "stdin"

    def body() -> None:
        marker.write_text(os.readlink("/proc/self/fd/0"), encoding="utf-8")

    spawned = ForkDetacher().spawn(body, log)
    spawned.go()
    assert (_reap(spawned.pid), marker.read_text(encoding="utf-8")) == (0, "/dev/null")


def test_a_failed_fork_leaves_no_pipe_end_open(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _real_std_streams(monkeypatch)
    log = _log(tmp_path)

    def refuse() -> int:
        raise OSError(errno.EAGAIN, "Resource temporarily unavailable")

    monkeypatch.setattr(os, "fork", refuse)
    before = sorted(os.listdir("/proc/self/fd"))
    with pytest.raises(BlockingIOError):
        ForkDetacher().spawn(lambda: None, log)
    assert sorted(os.listdir("/proc/self/fd")) == before


def test_go_after_the_child_died_raises_broken_pipe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _real_std_streams(monkeypatch)
    log = _log(tmp_path)
    marker = tmp_path / "ran"
    spawned = ForkDetacher().spawn(marker.touch, log)
    os.kill(spawned.pid, signal.SIGKILL)
    code = _reap(spawned.pid)
    with pytest.raises(BrokenPipeError):
        spawned.go()
    assert (code, marker.exists()) == (-signal.SIGKILL, False)


def test_spawn_hands_out_what_the_fork_gave():
    seen: list[tuple[Callable[[], None], Path]] = []

    def go() -> None:
        return None

    def abort() -> None:
        return None

    def body() -> None:
        return None

    def stub(given_body: Callable[[], None], given_log: Path) -> tuple[int, Callable[[], None], Callable[[], None]]:
        seen.append((given_body, given_log))
        return 4242, go, abort

    log = Path("/d/runs/R/run.log")
    assert (ForkDetacher(stub).spawn(body, log), seen) == (Spawned(4242, go, abort), [(body, log)])


def test_a_dropped_parent_end_frees_its_child_while_a_later_child_lives(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _real_std_streams(monkeypatch)
    log = _log(tmp_path)
    marker = tmp_path / "ran"
    alive_read, alive_write = os.pipe()
    first = ForkDetacher().spawn(marker.touch, log)
    os.close(alive_write)
    second = ForkDetacher().spawn(lambda: None, log)
    try:
        first.abort()
        exited = bool(select.select([alive_read], [], [], 5.0)[0])
    finally:
        os.close(alive_read)
        if not exited:
            os.kill(first.pid, signal.SIGKILL)
        code = _reap(first.pid)
        second.abort()
        _reap(second.pid)
    assert (exited, code, marker.exists()) == (True, 1, False)


@pytest.mark.parametrize("kept, warning", [
    (None, None),
    ("systemd gave no scope", "detach: the run may end when the session that started it ends: systemd gave no scope"),
])
def test_the_child_leaves_the_scope_before_it_is_handed_out(tmp_path: Path, kept: str | None, warning: str | None):
    seen: list[int] = []

    def leave(pid: int) -> str | None:
        seen.append(pid)
        return kept

    spawned = ForkDetacher(lambda body, log: (4242, body, body), leave).spawn(lambda: None, _log(tmp_path))

    assert (spawned.pid, seen, spawned.warning) == (4242, [4242], warning)
