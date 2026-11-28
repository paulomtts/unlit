"""Use case: write a starter profile."""
from pathlib import Path

import pytest

from tests.modules.profile.application.helpers import controller
from unlit.modules.profile.contract import Exists, NewProfile, Refused, Written

P = Path("unlit.toml")
GONE = Path("missing/unlit.toml")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, NewProfile(P), Written(P), id="a starter file is written"),
    pytest.param({P: {}}, NewProfile(P), Exists(P), id="an existing file is kept"),
    pytest.param({}, NewProfile(GONE), Refused("no such folder"), id="a folder that is not there is refused"),
])
def test_new(given, when, then):
    assert controller(given).new(when) == then
