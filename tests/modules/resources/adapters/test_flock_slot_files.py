import os
import signal
import subprocess
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import pytest

from tests.modules.resources.adapters.slot_children import hold_a_slot, report_the_parents_hold
from unlit.infra.file_lock import FlockFiles
from unlit.infra.process_fork import fork_session
from unlit.modules.resources.adapters.flock_slot_files import FlockSlotFiles
from unlit.modules.resources.domain.errors import SlotLocksUnavailable


def _files(tmp_path: Path) -> FlockSlotFiles:
    return FlockSlotFiles(tmp_path / "slots", FlockFiles())


def _yes(running: int) -> bool:
    return True


def _below(limit: int):
    return lambda running: running < limit


def _hold(path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    flocks = FlockFiles()
    fd = flocks.open(path)
    assert flocks.try_lock(fd)
    return fd


def _is_held(path: Path) -> bool:
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    try:
        return not FlockFiles().try_lock(fd)
    finally:
        os.close(fd)


def _names(folder: Path) -> set[str]:
    return {path.name for path in folder.iterdir()}


def _locks(folder: Path) -> dict[str, bool]:
    return {name: _is_held(folder / name) for name in _names(folder)}


@dataclass
class _Child:
    pid: int
    ready: int
    log: Path
    reaped: bool = False

    def kill(self) -> None:
        if not self.reaped:
            os.kill(self.pid, signal.SIGKILL)
            os.waitpid(self.pid, 0)
            self.reaped = True

    def lives(self) -> bool:
        pid, _ = os.waitpid(self.pid, os.WNOHANG)
        self.reaped = pid != 0
        return pid == 0


@contextmanager
def _child(tmp_path: Path, body: Callable[[int, int, int], None]) -> Iterator[_Child]:
    log = tmp_path / "child.log"
    log.touch()
    ready_r, ready_w = os.pipe()
    hold_r, hold_w = os.pipe()
    open_ends = {ready_r, ready_w, hold_r, hold_w}
    child: _Child | None = None
    try:
        pid, go, _ = fork_session(lambda: body(ready_w, hold_r, hold_w), log)
        child = _Child(pid, ready_r, log)
        for fd in (ready_w, hold_r):
            open_ends.discard(fd)
            os.close(fd)
        go()
        yield child
    finally:
        for fd in open_ends:
            os.close(fd)
        if child is not None:
            child.kill()


def test_a_claim_takes_the_lowest_free_file(tmp_path: Path):
    agent = tmp_path / "slots" / "agent"
    first, second = _files(tmp_path), _files(tmp_path)

    h1, running1 = first.claim("agent", 4, _yes)
    h2, running2 = second.claim("agent", 4, _yes)

    assert (h1 is not None, running1, h2 is not None, running2) == (True, 0, True, 1)
    assert _locks(agent) == {"gate.lock": False, "1.lock": True, "2.lock": True}

    assert first.release(h1) is True
    h3, running3 = second.claim("agent", 4, _yes)
    assert (h3 is not None, running3) == (True, 1)
    assert _locks(agent) == {"gate.lock": False, "1.lock": True, "2.lock": True}


def test_the_count_is_the_files_others_hold(tmp_path: Path):
    agent = tmp_path / "slots" / "agent"
    files = _files(tmp_path)
    calls: list[int] = []

    def recording(running: int) -> bool:
        calls.append(running)
        return True

    raw = [_hold(agent / name) for name in ("1.lock", "3.lock")]
    try:
        hold, _ = files.claim("agent", 4, recording)
        assert (calls, _is_held(agent / "2.lock")) == ([2], True)
        assert files.release(hold) is True

        raw += [_hold(agent / name) for name in ("9.lock", "0.lock", "07.lock", "x.lock", "notes.txt")]
        hold, _ = files.claim("agent", 4, recording)
        assert (calls, _is_held(agent / "2.lock")) == ([2, 3], True)
        assert files.release(hold) is True
        assert not (agent / "4.lock").exists()

        raw.append(_hold(agent / "gate.lock"))
        assert files.running("agent", 4) == 3
    finally:
        for fd in raw:
            os.close(fd)


def test_a_refused_claim_keeps_no_file(tmp_path: Path):
    agent = tmp_path / "slots" / "agent"
    files = _files(tmp_path)

    def failing(running: int) -> bool:
        raise RuntimeError("the limit could not be read")

    assert files.claim("agent", 4, lambda running: False) == (None, 0)
    assert (files.held("agent"), _locks(agent)) == (0, {"gate.lock": False, "1.lock": False})

    with pytest.raises(RuntimeError, match="the limit could not be read"):
        files.claim("agent", 4, failing)
    assert (files.held("agent"), _locks(agent)) == (0, {"gate.lock": False, "1.lock": False})


def test_a_release_frees_the_file_for_the_next_claim(tmp_path: Path):
    agent = tmp_path / "slots" / "agent"
    first, second = _files(tmp_path), _files(tmp_path)
    hold, _ = first.claim("agent", 4, _yes)

    assert first.release(hold) is True
    again, running = second.claim("agent", 4, _yes)
    assert (again is not None, running) == (True, 0)
    assert _locks(agent) == {"gate.lock": False, "1.lock": True}

    assert (first.release(hold), first.release(999), first.held("agent")) == (False, False, 0)
    assert (_is_held(agent / "1.lock"), second.held("agent")) == (True, 1)

    renewed, _ = first.claim("agent", 4, _yes)
    assert (renewed is not None and renewed > 0, renewed != hold, first.release(hold)) == (True, True, False)
    assert (first.held("agent"), _is_held(agent / "2.lock")) == (1, True)


def test_a_gate_lock_held_elsewhere_means_try_again(tmp_path: Path):
    agent = tmp_path / "slots" / "agent"
    files = _files(tmp_path)
    calls: list[int] = []

    def recording(running: int) -> bool:
        calls.append(running)
        return True

    gate = _hold(agent / "gate.lock")
    try:
        assert files.claim("agent", 4, recording) == (None, None)
        assert (calls, _names(agent), files.held("agent")) == ([], {"gate.lock"}, 0)
    finally:
        os.close(gate)

    hold, running = files.claim("agent", 4, recording)
    assert (hold is not None, running, calls) == (True, 0, [0])


def test_the_two_classes_do_not_share_files(tmp_path: Path):
    slots = tmp_path / "slots"
    files = _files(tmp_path)
    files.claim("agent", 4, _yes)

    gate = _hold(slots / "agent" / "gate.lock")
    try:
        assert files.running("gate", 4) == 0
        hold, running = files.claim("gate", 4, _below(1))
        assert (hold is not None, running, _is_held(slots / "gate" / "1.lock")) == (True, 0, True)
        assert (files.held("agent"), files.held("gate")) == (1, 1)
    finally:
        os.close(gate)


def test_a_folder_that_cannot_hold_locks_raises_slot_locks_unavailable(tmp_path: Path):
    folder = tmp_path / "slots"
    folder.write_text("")
    with pytest.raises(NotADirectoryError) as expected:
        (folder / "agent").mkdir(parents=True, exist_ok=True)
    files = _files(tmp_path)
    calls: list[int] = []

    def recording(running: int) -> bool:
        calls.append(running)
        return True

    with pytest.raises(SlotLocksUnavailable) as claimed:
        files.claim("agent", 4, recording)
    assert (claimed.value.text, str(claimed.value), calls, files.held("agent")) == (
        str(expected.value), str(expected.value), [], 0
    )

    with pytest.raises(SlotLocksUnavailable) as counted:
        files.running("agent", 4)
    assert counted.value.text == str(expected.value)


def test_a_second_process_holds_a_slot_this_one_counts(tmp_path: Path):
    with _child(tmp_path, partial(hold_a_slot, tmp_path / "slots")) as child:
        assert os.read(child.ready, 1) == b"r", child.log.read_text()
        files = _files(tmp_path)
        assert (files.claim("agent", 4, _below(1)), files.running("agent", 4)) == ((None, 1), 1)


def test_a_dead_holder_frees_its_slot(tmp_path: Path):
    with _child(tmp_path, partial(hold_a_slot, tmp_path / "slots")) as child:
        assert os.read(child.ready, 1) == b"r", child.log.read_text()
        child.kill()
        hold, running = _files(tmp_path).claim("agent", 4, _below(1))
        assert (hold is not None, running) == (True, 0)


def test_a_forked_child_neither_keeps_nor_frees_its_parents_slot(tmp_path: Path):
    files = _files(tmp_path)
    hold, _ = files.claim("agent", 4, _yes)
    assert hold is not None
    with _child(tmp_path, partial(report_the_parents_hold, files, hold)) as child:
        assert os.read(child.ready, 2) == bytes([0, 0]), child.log.read_text()
        assert _files(tmp_path).running("agent", 4) == 1

        assert files.release(hold) is True
        again, running = _files(tmp_path).claim("agent", 4, _below(1))
        assert (again is not None, running, child.lives()) == (True, 0, True)


def test_a_started_program_does_not_inherit_a_slot(tmp_path: Path):
    files = _files(tmp_path)
    hold, _ = files.claim("agent", 4, _yes)
    program = subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE, close_fds=False)
    try:
        assert files.release(hold) is True
        assert program.poll() is None
        again, running = _files(tmp_path).claim("agent", 4, _below(1))
        assert (again is not None, running) == (True, 0)
    finally:
        assert program.stdin is not None
        program.stdin.close()
        program.wait()


def test_a_counting_reader_takes_no_slot(tmp_path: Path):
    reader = _files(tmp_path)
    assert (reader.running("agent", 4), (tmp_path / "slots").exists()) == (0, False)

    with _child(tmp_path, partial(hold_a_slot, tmp_path / "slots")) as child:
        assert os.read(child.ready, 1) == b"r", child.log.read_text()
        assert (reader.running("agent", 4), reader.held("agent")) == (1, 0)
        hold, running = _files(tmp_path).claim("agent", 4, _below(2))
        assert (hold is not None, running, _is_held(tmp_path / "slots" / "agent" / "2.lock")) == (True, 1, True)


def test_decide_runs_while_the_gate_lock_is_held(tmp_path: Path):
    files = _files(tmp_path)
    gate = tmp_path / "slots" / "agent" / "gate.lock"
    seen: list[bool] = []

    def decide(running: int) -> bool:
        seen.append(_is_held(gate))
        return True

    hold, _ = files.claim("agent", 4, decide)
    assert (seen, _is_held(gate)) == ([True], False)
    assert files.release(hold) is True
