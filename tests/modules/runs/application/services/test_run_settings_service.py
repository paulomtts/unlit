from pathlib import Path

import pytest

from tests.fakes.fake_run_settings import FakeRunSettings
from unlit.modules.runs.application.services.run_settings_service import RunSettingsService
from unlit.modules.runs.domain.errors import InvalidProfileError, UnreadableProfileError
from unlit.modules.runs.domain.settings import ProfileValues, RecordedSettings, SettingFlags

REPO = Path("/w/repo")
PROFILE_FILE = REPO / "unlit.toml"
INVALID = InvalidProfileError(PROFILE_FILE, [("run.isolation", "must be one of auto, bwrap, unshare, none")])
UNREADABLE = UnreadableProfileError(PROFILE_FILE, "Expected '=' after a key (line 1, column 5)")
EVERY_FLAG = SettingFlags(
    base_branch="main",
    max_concurrent=2,
    isolation="none",
    verify=("uv run pytest -q",),
    harness_timeout=600.0,
    harness_timeouts={"plan": 120.0},
    max_limit_wait_hours=1.0,
)


def test_flags_beat_the_profile_which_beats_the_default():
    profile = ProfileValues(
        base_branch="develop",
        max_concurrent=8,
        isolation="bwrap",
        verify=("make check",),
        harness_timeouts={"implement": 3600.0},
    )
    flags = SettingFlags(max_concurrent=2, verify=("uv run pytest -q",), max_limit_wait_hours=1.0)

    settings = RunSettingsService(FakeRunSettings({REPO: profile})).resolve(REPO, flags)

    assert settings == RecordedSettings(
        base_branch="develop",
        max_concurrent=2,
        isolation="bwrap",
        verify=("uv run pytest -q",),
        harness_timeout=None,
        harness_timeouts={"implement": 3600.0},
        specs_dir="docs/superpowers/specs",
        plans_dir="docs/superpowers/plans",
        max_limit_wait_hours=1.0,
    )


def test_a_repository_without_a_profile_resolves_to_flags_and_defaults():
    settings = RunSettingsService(FakeRunSettings({REPO: ProfileValues()})).resolve(REPO, SettingFlags(max_concurrent=3))

    assert settings == RecordedSettings(max_concurrent=3)


def test_the_profile_is_read_once_even_when_every_flag_is_given():
    fake = FakeRunSettings({REPO: ProfileValues(max_concurrent=8)})

    settings = RunSettingsService(fake).resolve(REPO, EVERY_FLAG)

    assert (settings.max_concurrent, fake.calls) == (2, [REPO])


@pytest.mark.parametrize("refusal", [
    pytest.param(INVALID, id="invalid"),
    pytest.param(UNREADABLE, id="unreadable"),
])
def test_an_invalid_or_unreadable_profile_refuses_the_run(refusal):
    fake = FakeRunSettings({REPO: refusal})

    with pytest.raises(type(refusal)) as raised:
        RunSettingsService(fake).resolve(REPO, SettingFlags())

    assert (raised.value, fake.calls) == (refusal, [REPO])


def test_an_invalid_profile_is_reported_before_a_bad_flag():
    fake = FakeRunSettings({REPO: INVALID})

    with pytest.raises(InvalidProfileError) as raised:
        RunSettingsService(fake).resolve(REPO, SettingFlags(max_concurrent=0))

    assert (raised.value, fake.calls) == (INVALID, [REPO])


def test_a_bad_flag_is_refused_after_the_profile_is_read():
    fake = FakeRunSettings({REPO: ProfileValues()})

    with pytest.raises(ValueError, match="RecordedSettings"):
        RunSettingsService(fake).resolve(REPO, SettingFlags(max_concurrent=0))

    assert fake.calls == [REPO]


def test_a_relative_repository_is_refused_before_the_profile_is_read():
    fake = FakeRunSettings({Path("repo"): ProfileValues()})

    with pytest.raises(ValueError, match="absolute") as raised:
        RunSettingsService(fake).resolve(Path("repo"), SettingFlags())

    assert (str(raised.value), fake.calls) == ("resolve needs an absolute repo_dir, got PosixPath('repo')", [])
