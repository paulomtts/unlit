from dataclasses import FrozenInstanceError
from typing import get_args

import pytest

from unlit.modules.harness.domain.published import ISOLATION_NONE_WARNING, Isolation, IsolationRequest, LauncherMode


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
