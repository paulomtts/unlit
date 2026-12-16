"""Use case: write a starter profile."""
import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.profile.application.wired import controller
from unlit.modules.profile.application.logic.starter import starter_text
from unlit.modules.profile.contract import Exists, NewProfile, Refused, Written

P = REPO / "unlit.toml"
GONE = SANDBOX / "missing" / "unlit.toml"


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, NewProfile(P), Written(P), id="a starter file is written"),
    pytest.param({P: {}}, NewProfile(P), Exists(P), id="an existing file is kept"),
    pytest.param({}, NewProfile(GONE), Refused(f"[Errno 2] No such file or directory: '{GONE}'"),
                 id="a folder that is not there is refused"),
])
def test_new(given, when, then):
    assert controller(given).new(when) == then


def test_the_starter_file_is_on_disk_after_new():
    controller().new(NewProfile(P))
    assert P.read_text(encoding="utf-8") == starter_text()
