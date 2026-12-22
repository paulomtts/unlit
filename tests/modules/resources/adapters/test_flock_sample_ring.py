import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from tests.modules.resources.adapters.ring_children import SIZE, append_second, at, hold_the_lock, record, ring
from unlit.infra.file_lock import FlockFiles
from unlit.infra.process_fork import fork_session


def _path(tmp_path: Path) -> Path:
    return tmp_path / "governor" / "samples.ring"


def _with(*records: int) -> bytes:
    data = bytearray(SIZE)
    for n in records:
        data[at(n) : at(n + 1)] = record(n)
    return bytes(data)


def _put(n: int):
    return lambda data: (at(n), record(n))


def test_a_new_ring_is_zeros_and_an_append_is_read_back(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    assert samples.read() == bytes(SIZE)
    seen: list[bytes] = []

    def recording(data: bytes) -> tuple[int, bytes]:
        seen.append(data)
        return at(1), record(1)

    assert (samples.append(recording), seen) == (True, [bytes(SIZE)])
    assert samples.read() == _with(1)


def test_each_writer_sees_what_the_last_one_wrote(tmp_path: Path):
    samples = ring(_path(tmp_path))
    seen: list[bytes] = []

    def recording(n: int):
        def edit(data: bytes) -> tuple[int, bytes]:
            seen.append(data)
            return at(n), record(n)

        return edit

    assert [samples.append(recording(n)) for n in (1, 2, 3)] == [True, True, True]
    assert (seen, samples.read()) == ([bytes(SIZE), _with(1), _with(1, 2)], _with(1, 2, 3))


def test_a_writer_that_cannot_take_the_lock_writes_nothing(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    holder = FlockFiles()
    fd = holder.open(path)
    assert holder.try_lock(fd)
    calls: list[bytes] = []

    def recording(data: bytes) -> tuple[int, bytes]:
        calls.append(data)
        return at(1), record(1)

    try:
        assert (samples.append(recording), calls, path.read_bytes()) == (False, [], bytes(SIZE))
    finally:
        holder.unlock(fd)

    assert (samples.append(_put(1)), samples.read()) == (True, _with(1))


def test_a_second_process_appends_and_this_one_reads_it(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    samples.append(_put(1))
    log = tmp_path / "child.log"
    log.touch()

    pid, go, _ = fork_session(lambda: append_second(path), log)
    go()
    _, status = os.waitpid(pid, 0)

    assert os.waitstatus_to_exitcode(status) == 0, log.read_text()
    assert samples.read() == _with(1, 2)


def test_a_dead_writer_leaves_the_lock_free(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    log = tmp_path / "child.log"
    log.touch()
    ready_r, ready_w = os.pipe()
    hold_r, hold_w = os.pipe()
    open_ends = {ready_r, ready_w, hold_r, hold_w}

    def close(fd: int) -> None:
        open_ends.discard(fd)
        os.close(fd)

    try:
        pid, go, _ = fork_session(lambda: hold_the_lock(path, ready_w, hold_r, hold_w), log)
        close(ready_w)
        close(hold_r)
        go()
        assert os.read(ready_r, 1) == b"r", log.read_text()
        assert samples.append(_put(2)) is False
        os.kill(pid, signal.SIGKILL)
        os.waitpid(pid, 0)

        assert (samples.append(_put(2)), samples.read()) == (True, _with(2))
    finally:
        for fd in tuple(open_ends):
            close(fd)


@pytest.mark.parametrize("length", [100, SIZE + 10], ids=["short", "long"])
def test_a_file_of_the_wrong_size_is_left_to_the_next_writer(tmp_path: Path, length: int):
    path = _path(tmp_path)
    ring(path)
    os.truncate(path, length)
    before = path.read_bytes()
    assert (ring(path).read(), path.read_bytes()) == (before, before)
    seen: list[bytes] = []

    def recording(data: bytes) -> tuple[int, bytes]:
        seen.append(data)
        return 0, _with(5)

    assert (ring(path).append(recording), seen) == (True, [before])
    assert path.read_bytes() == _with(5)


def test_a_child_process_does_not_inherit_the_ring(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    children: list[subprocess.Popen[bytes]] = []

    def start_a_child(data: bytes) -> tuple[int, bytes]:
        children.append(
            subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE, close_fds=False)
        )
        return at(1), record(1)

    try:
        assert samples.append(start_a_child) is True
        assert children[0].poll() is None
        assert ring(path).append(_put(2)) is True
    finally:
        for child in children:
            assert child.stdin is not None
            child.stdin.close()
            child.wait()


def test_a_none_answer_writes_nothing(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    samples.append(_put(1))

    assert (samples.append(lambda data: None), path.read_bytes()) == (True, _with(1))


def test_a_none_answer_leaves_a_file_of_the_wrong_size_as_it_is(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    os.truncate(path, 100)

    assert (samples.append(lambda data: None), path.read_bytes()) == (True, bytes(100))


def test_a_failing_edit_writes_nothing_and_releases_the_lock(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    samples.append(_put(1))

    def failing(data: bytes) -> tuple[int, bytes]:
        raise RuntimeError("the load could not be read")

    with pytest.raises(RuntimeError, match="the load could not be read"):
        samples.append(failing)

    assert path.read_bytes() == _with(1)
    assert (samples.append(_put(2)), samples.read()) == (True, _with(1, 2))


def test_a_deleted_file_reads_empty_and_the_next_writer_makes_it_again(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    path.unlink()
    seen: list[bytes] = []

    def recording(data: bytes) -> tuple[int, bytes]:
        seen.append(data)
        return at(1), record(1)

    assert samples.read() == b""
    assert (samples.append(recording), seen) == (True, [b""])
    assert samples.read() == _with(1)


def test_a_new_ring_on_an_existing_file_keeps_its_bytes(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    samples.append(_put(1))
    samples.append(_put(2))

    assert ring(path).read() == _with(1, 2)


def test_a_new_ring_on_an_empty_file_makes_it_zeros(tmp_path: Path):
    path = _path(tmp_path)
    path.parent.mkdir()
    path.touch()

    assert ring(path).read() == bytes(SIZE)
