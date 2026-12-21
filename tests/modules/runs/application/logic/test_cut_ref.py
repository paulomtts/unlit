import pytest

from unlit.modules.runs.application.logic.cut_ref import cut_ref, origin_of


def test_origin_of_names_the_remote_tracking_branch():
    assert origin_of("dev") == "origin/dev"


@pytest.mark.parametrize("fetched, expected", [
    pytest.param(True, "origin/dev", id="a fetched base is cut from origin"),
    pytest.param(False, "dev", id="an unfetched base is cut from the local branch"),
])
def test_cut_ref(fetched, expected):
    assert cut_ref("dev", fetched=fetched) == expected
