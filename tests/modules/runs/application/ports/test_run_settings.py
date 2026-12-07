from pathlib import Path

import pytest

from tests.fakes.fake_run_settings import FakeRunSettings
from unlit.modules.runs.application.ports.run_settings import RunSettings
from unlit.modules.runs.domain.errors import InvalidProfileError, UnreadableProfileError
from unlit.modules.runs.domain.settings import ProfileValues

REPO = Path("/w/repo")
OTHER = Path("/w/other")
VALUES = ProfileValues(base_branch="develop", max_concurrent=2)


def test_a_scripted_profile_is_returned_for_its_repository():
    port: RunSettings = FakeRunSettings({REPO: VALUES, OTHER: ProfileValues()})

    assert (port.profile_values(REPO), port.profile_values(OTHER), port.profile_values(REPO)) == (
        VALUES, ProfileValues(), VALUES,
    )


@pytest.mark.parametrize("refusal", [
    pytest.param(InvalidProfileError(REPO / "unlit.toml", [("run.max_concurrent", "must be 1 or more")]), id="invalid"),
    pytest.param(UnreadableProfileError(REPO / "unlit.toml", "Expected '=' after a key"), id="unreadable"),
])
def test_a_scripted_refusal_is_raised(refusal):
    port: RunSettings = FakeRunSettings({REPO: refusal})

    with pytest.raises(type(refusal)) as raised:
        port.profile_values(REPO)

    assert raised.value is refusal


def test_every_call_is_recorded_in_order():
    fake = FakeRunSettings({REPO: VALUES, OTHER: ProfileValues()})

    fake.profile_values(REPO)
    fake.profile_values(OTHER)
    fake.profile_values(REPO)

    assert fake.calls == [REPO, OTHER, REPO]


def test_an_unscripted_repository_is_a_bug_of_the_test():
    fake = FakeRunSettings({REPO: VALUES})

    with pytest.raises(LookupError) as raised:
        fake.profile_values(OTHER)

    assert (str(raised.value), fake.calls) == ("no profile scripted for PosixPath('/w/other')", [OTHER])


def test_a_relative_repository_is_refused():
    fake = FakeRunSettings({Path("repo"): VALUES})

    with pytest.raises(ValueError, match="absolute") as raised:
        fake.profile_values(Path("repo"))

    assert (str(raised.value), fake.calls) == ("profile_values needs an absolute repo_dir, got PosixPath('repo')", [])
