"""Use case: check a profile."""
from pathlib import Path

import pytest

from tests.modules.profile.application.helpers import controller
from unlit.modules.profile.contract import Checked, CheckProfile, Invalid, Profile, Unreadable

P = Path("unlit.toml")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, CheckProfile(P), Checked(Profile.from_document({}), False), id="no file gives the defaults"),
    pytest.param({P: {"run": {"max_concurrent": 2}}}, CheckProfile(P),
                 Checked(Profile.from_document({"run": {"max_concurrent": 2}}), True), id="a valid file is read"),
    pytest.param({P: "line 3: expected a value"}, CheckProfile(P), Unreadable("line 3: expected a value"),
                 id="a file that is not TOML is unreadable"),
])
def test_check(given, when, then):
    assert controller(given).check(when) == then


def test_an_invalid_file_names_each_bad_key():
    result = controller({P: {"colour": 1, "run": {"isolation": "x"}}}).check(CheckProfile(P))
    assert isinstance(result, Invalid) and sorted(p.key for p in result.problems) == ["colour", "run.isolation"]
