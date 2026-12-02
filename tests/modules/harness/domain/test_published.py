from dataclasses import FrozenInstanceError, fields

import pytest

from unlit.modules.harness.domain.published import Spawned


def _nothing() -> None:
    return None


def test_a_spawned_child_shows_its_pid_go_and_abort_in_this_order():
    spawned = Spawned(pid=4242, go=_nothing, abort=_nothing)
    assert ([field.name for field in fields(spawned)], spawned.pid) == (["pid", "go", "abort"], 4242)


def test_a_spawned_child_cannot_be_changed():
    spawned = Spawned(pid=4242, go=_nothing, abort=_nothing)
    with pytest.raises(FrozenInstanceError):
        setattr(spawned, "pid", 1)
