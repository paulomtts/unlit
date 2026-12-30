import os
import shutil
import signal
import subprocess
import sys
import threading
from functools import partial
from pathlib import Path

import pytest

from tests.modules.resources.adapters.line_children import forked, hold_a_ticket, report_the_parents_ticket
from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.adapters.flock_slot_line import FlockSlotLine
from unlit.modules.resources.domain.errors import SlotLineUnavailable


def _line(tmp_path: Path) -> FlockSlotLine:
    return FlockSlotLine(tmp_path / "line", FlockFiles())


def _is_held(path: Path) -> bool:
    probe = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    taken = FlockFiles().try_lock(probe)
    os.close(probe)
    return not taken


def _open_descriptors() -> int:
    return len(os.listdir("/proc/self/fd"))


def _lives(pid: int) -> bool:
    return os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is None


class _LockedFirst(FlockFiles):
    """Opens a file as `FlockFiles` does, after another descriptor of the same file took its lock, as a process
    breaking the gate-lock rule between the listing and the open would; `other` is that descriptor."""

    other: int | None = None

    def open(self, path: Path) -> int:
        self.other = super().open(path)
        assert super().try_lock(self.other)
        return super().open(path)


def test_building_the_line_makes_no_folder(tmp_path):
    _line(tmp_path)

    assert not (tmp_path / "line").exists()


def test_the_first_ticket_is_one_and_each_later_one_is_higher(tmp_path):
    line = _line(tmp_path)

    assert [line.take("agent") for _ in range(3)] == [1, 2, 3]


def test_a_ticket_is_a_held_file_in_the_folder_of_its_class(tmp_path):
    ticket = _line(tmp_path).take("agent")

    path = tmp_path / "line" / "agent" / f"{ticket}.lock"
    assert (path.exists(), path.stat().st_size, _is_held(path)) == (True, 0, True)


def test_the_two_classes_number_their_tickets_apart(tmp_path):
    line = _line(tmp_path)
    line.take("agent")
    line.take("agent")

    gate = line.take("gate")

    assert (gate, (tmp_path / "line" / "gate" / "1.lock").exists()) == (1, True)
    assert line.take("agent") == 3


def test_a_dropped_ticket_is_no_longer_held_and_its_file_stays(tmp_path):
    line = _line(tmp_path)
    ticket = line.take("agent")
    path = tmp_path / "line" / "agent" / f"{ticket}.lock"

    assert line.drop("agent", ticket) is True
    assert (path.exists(), _is_held(path)) == (True, False)


def test_a_ticket_dropped_twice_or_never_taken_changes_nothing(tmp_path):
    line = _line(tmp_path)
    line.take("agent")
    line.take("agent")
    line.drop("agent", 1)

    assert (line.drop("agent", 1), line.drop("agent", 9), line.drop("gate", 1)) == (False, False, False)
    assert _is_held(tmp_path / "line" / "agent" / "2.lock")


def test_a_new_ticket_is_above_a_dead_file(tmp_path):
    agent = tmp_path / "line" / "agent"
    agent.mkdir(parents=True)
    (agent / "5.lock").touch()

    assert _line(tmp_path).take("agent") == 6


def test_a_new_ticket_is_above_this_instance_s_own_when_the_folder_was_emptied(tmp_path):
    line = _line(tmp_path)
    line.take("agent")
    line.take("agent")
    shutil.rmtree(tmp_path / "line" / "agent")

    assert line.take("agent") == 3


def test_other_names_in_the_folder_are_not_tickets(tmp_path):
    agent = tmp_path / "line" / "agent"
    agent.mkdir(parents=True)
    for name in ("0.lock", "07.lock", "x.lock", "gate.lock", "5.lock.tmp", "12.lockx"):
        (agent / name).touch()

    assert _line(tmp_path).take("agent") == 1


def test_a_folder_named_like_a_ticket_counts_by_its_name(tmp_path):
    (tmp_path / "line" / "agent" / "9.lock").mkdir(parents=True)

    assert _line(tmp_path).take("agent") == 10


def test_a_folder_that_cannot_be_made_raises_slot_line_unavailable(tmp_path):
    (tmp_path / "line").write_text("")
    line = _line(tmp_path)

    with pytest.raises(SlotLineUnavailable) as raised:
        line.take("agent")

    assert str(tmp_path / "line") in raised.value.text
    assert isinstance(raised.value.__cause__, OSError)
    assert raised.value.text == str(raised.value.__cause__)
    assert line.drop("agent", 1) is False


def test_a_ticket_held_elsewhere_raises_and_leaves_no_descriptor_open(tmp_path):
    flocks = _LockedFirst()
    line = FlockSlotLine(tmp_path / "line", flocks)
    before = _open_descriptors()

    with pytest.raises(SlotLineUnavailable) as raised:
        line.take("agent")

    assert flocks.other is not None
    os.close(flocks.other)
    assert (_open_descriptors(), line.drop("agent", 1)) == (before, False)
    assert str(tmp_path / "line" / "agent" / "1.lock") in raised.value.text


def test_threads_taking_tickets_at_once_get_distinct_numbers(tmp_path):
    line = _line(tmp_path)
    taken: list[list[int]] = [[] for _ in range(8)]
    start = threading.Barrier(8)

    def take_five(mine: list[int]) -> None:
        start.wait()
        for _ in range(5):
            mine.append(line.take("agent"))

    threads = [threading.Thread(target=take_five, args=(mine,)) for mine in taken]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(n for mine in taken for n in mine) == list(range(1, 41))


def test_nobody_is_ahead_in_a_missing_folder_and_none_is_made(tmp_path):
    line = _line(tmp_path)

    assert (line.ahead("agent", None), line.ahead("agent", 5)) == (0, 0)
    assert not (tmp_path / "line").exists()


def test_a_newcomer_has_every_live_ticket_ahead(tmp_path):
    first = _line(tmp_path)
    for _ in range(3):
        first.take("agent")

    assert _line(tmp_path).ahead("agent", None) == 3


def test_a_ticket_counts_only_the_lower_numbers(tmp_path):
    first = _line(tmp_path)
    for _ in range(3):
        first.take("agent")
    other = _line(tmp_path)

    assert [other.ahead("agent", n) for n in (1, 2, 3, 9)] == [0, 1, 2, 3]


def test_a_ticket_of_this_instance_ahead_is_counted(tmp_path):
    line = _line(tmp_path)
    line.take("agent")
    line.take("agent")
    agent = tmp_path / "line" / "agent"

    assert (line.ahead("agent", 2), line.ahead("agent", None)) == (1, 2)
    assert (_is_held(agent / "1.lock"), _is_held(agent / "2.lock")) == (True, True)


def test_a_dropped_ticket_is_removed_by_the_next_count(tmp_path):
    first = _line(tmp_path)
    first.take("agent")
    first.take("agent")
    first.drop("agent", 1)
    agent = tmp_path / "line" / "agent"

    assert _line(tmp_path).ahead("agent", None) == 1
    assert ((agent / "1.lock").exists(), (agent / "2.lock").exists(), _is_held(agent / "2.lock")) == (False, True, True)


def test_a_dead_ticket_at_or_above_the_asker_is_left_alone(tmp_path):
    first = _line(tmp_path)
    for _ in range(3):
        first.take("agent")
    first.drop("agent", 2)
    first.drop("agent", 3)
    agent = tmp_path / "line" / "agent"

    assert _line(tmp_path).ahead("agent", 2) == 1
    assert ((agent / "2.lock").exists(), (agent / "3.lock").exists()) == (True, True)


def test_a_live_ticket_is_never_removed(tmp_path):
    first = _line(tmp_path)
    first.take("agent")
    path = tmp_path / "line" / "agent" / "1.lock"

    assert _line(tmp_path).ahead("agent", None) == 1
    assert (path.exists(), _is_held(path)) == (True, True)
    assert first.ahead("agent", None) == 1


def test_a_number_is_used_again_once_its_file_is_gone(tmp_path):
    first = _line(tmp_path)
    first.take("agent")
    first.take("agent")
    first.drop("agent", 1)
    first.drop("agent", 2)
    other = _line(tmp_path)

    assert other.ahead("agent", None) == 0
    assert other.take("agent") == 1


def test_the_two_classes_are_counted_apart(tmp_path):
    first = _line(tmp_path)
    first.take("agent")
    first.take("agent")
    first.take("gate")
    first.drop("agent", 1)
    other = _line(tmp_path)

    assert other.ahead("gate", None) == 1
    assert (tmp_path / "line" / "agent" / "1.lock").exists()
    assert other.ahead("agent", None) == 1


def test_names_that_are_not_tickets_are_never_counted_or_removed(tmp_path):
    agent = tmp_path / "line" / "agent"
    agent.mkdir(parents=True)
    names = ["0.lock", "07.lock", "5.lock.tmp", "gate.lock", "x.lock"]
    for name in names:
        (agent / name).touch()

    assert _line(tmp_path).ahead("agent", None) == 0
    assert sorted(os.listdir(agent)) == names


def test_a_folder_that_cannot_be_listed_raises_slot_line_unavailable(tmp_path):
    (tmp_path / "line").mkdir()
    (tmp_path / "line" / "agent").write_text("")

    with pytest.raises(SlotLineUnavailable) as raised:
        _line(tmp_path).ahead("agent", None)

    assert isinstance(raised.value.__cause__, OSError)
    assert raised.value.text == str(raised.value.__cause__)
    assert str(tmp_path / "line" / "agent") in raised.value.text
    assert os.listdir(tmp_path / "line") == ["agent"]


def test_a_dead_ticket_that_cannot_be_removed_is_not_counted(tmp_path):
    agent = tmp_path / "line" / "agent"
    (agent / "1.lock").mkdir(parents=True)
    first = _line(tmp_path)
    assert first.take("agent") == 2
    other = _line(tmp_path)

    assert (other.ahead("agent", None), other.ahead("agent", None)) == (1, 1)
    assert ((agent / "1.lock").is_dir(), _is_held(agent / "2.lock")) == (True, True)


class _ProbeFails(FlockFiles):
    """Opens and closes as `FlockFiles` does; every probe of a lock fails with `OSError("probe")`."""

    def try_lock(self, fd: int) -> bool:
        raise OSError("probe")


def test_a_probe_that_fails_raises_and_leaves_no_descriptor_open(tmp_path):
    first = _line(tmp_path)
    first.take("agent")
    other = FlockSlotLine(tmp_path / "line", _ProbeFails())
    before = _open_descriptors()

    with pytest.raises(SlotLineUnavailable) as raised:
        other.ahead("agent", None)

    assert (raised.value.text, _open_descriptors()) == ("probe", before)
    path = tmp_path / "line" / "agent" / "1.lock"
    assert (path.exists(), _is_held(path)) == (True, True)


def test_a_ticket_whose_file_is_gone_at_the_open_is_not_counted(tmp_path):
    first = _line(tmp_path)
    first.take("agent")
    agent = tmp_path / "line" / "agent"
    (agent / "2.lock").symlink_to(agent / "gone")

    assert _line(tmp_path).ahead("agent", None) == 1
    assert ((agent / "2.lock").is_symlink(), _is_held(agent / "1.lock")) == (True, True)


def test_a_ticket_that_cannot_be_opened_raises_slot_line_unavailable(tmp_path):
    agent = tmp_path / "line" / "agent"
    agent.mkdir(parents=True)
    (agent / "1.lock").symlink_to(agent / "1.lock")
    before = _open_descriptors()

    with pytest.raises(SlotLineUnavailable) as raised:
        _line(tmp_path).ahead("agent", None)

    assert isinstance(raised.value.__cause__, OSError)
    assert raised.value.text == str(raised.value.__cause__)
    assert ((agent / "1.lock").is_symlink(), _open_descriptors()) == (True, before)


def test_a_forked_child_neither_keeps_nor_drops_its_parents_ticket(tmp_path):
    line = _line(tmp_path)
    ticket = line.take("gate")
    path = tmp_path / "line" / "gate" / f"{ticket}.lock"

    with forked(tmp_path, partial(report_the_parents_ticket, line, ticket)) as (pid, ready):
        assert os.read(ready, 1) == b"\x00", (tmp_path / "child.log").read_text()
        assert _is_held(path)

        assert line.drop("gate", ticket) is True
        assert (_line(tmp_path).ahead("gate", None), _lives(pid)) == (0, True)


def test_a_second_process_s_ticket_is_ahead_and_the_next_number_is_higher(tmp_path):
    with forked(tmp_path, partial(hold_a_ticket, tmp_path / "line")) as (_, ready):
        assert os.read(ready, 1) == bytes([1]), (tmp_path / "child.log").read_text()
        line = _line(tmp_path)

        assert (line.ahead("gate", None), line.take("gate"), line.ahead("gate", 2)) == (1, 2, 1)


def test_a_killed_waiter_s_ticket_is_not_counted_at_the_next_count(tmp_path):
    with forked(tmp_path, partial(hold_a_ticket, tmp_path / "line")) as (pid, ready):
        assert os.read(ready, 1) == bytes([1]), (tmp_path / "child.log").read_text()

        os.kill(pid, signal.SIGKILL)
        os.waitid(os.P_PID, pid, os.WEXITED | os.WNOWAIT)

        assert _line(tmp_path).ahead("gate", None) == 0
        assert not (tmp_path / "line" / "gate" / "1.lock").exists()


def test_a_waiter_that_lives_and_never_asks_stays_counted(tmp_path):
    with forked(tmp_path, partial(hold_a_ticket, tmp_path / "line")) as (pid, ready):
        assert os.read(ready, 1) == bytes([1]), (tmp_path / "child.log").read_text()
        line = _line(tmp_path)

        assert (line.ahead("gate", None), line.ahead("gate", None)) == (1, 1)
        path = tmp_path / "line" / "gate" / "1.lock"
        assert (path.exists(), _is_held(path), _lives(pid)) == (True, True, True)


def test_a_started_program_does_not_inherit_a_ticket(tmp_path):
    line = _line(tmp_path)
    ticket = line.take("gate")
    program = subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE, close_fds=False)
    try:
        assert line.drop("gate", ticket) is True
        assert program.poll() is None
        assert _line(tmp_path).ahead("gate", None) == 0
    finally:
        assert program.stdin is not None
        program.stdin.close()
        program.wait()
