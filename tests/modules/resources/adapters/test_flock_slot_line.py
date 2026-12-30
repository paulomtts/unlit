import os
import shutil
import threading
from pathlib import Path

import pytest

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
