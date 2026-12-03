from dataclasses import FrozenInstanceError, fields
from typing import get_args

import pytest

from unlit.modules.harness.domain.published import (
    ISOLATION_NONE_WARNING,
    Isolation,
    IsolationRequest,
    LauncherMode,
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
