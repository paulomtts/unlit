from pathlib import Path

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import a_repository, wired
from unlit.modules.runs.application.services.run_settings_service import RunSettingsService
from unlit.modules.runs.domain.errors import InvalidProfileError, UnreadableProfileError
from unlit.modules.runs.domain.settings import RecordedSettings, SettingFlags

PROFILE_FILE = REPO / "unlit.toml"
FULL_PROFILE = (
    '[run]\nbase_branch = "develop"\nmax_concurrent = 8\nisolation = "bwrap"\n\n'
    '[verify]\ncommands = ["make check"]\n\n'
    "[harness.timeouts]\nimplement = 3600\n"
)
EIGHT_WIDE = "[run]\nmax_concurrent = 8\n"
INVALID_PROFILE = '[run]\nisolation = "bogus"\n'
INVALID_PROBLEMS = (("run.isolation", "must be one of auto, bwrap, unshare, none"),)
UNREADABLE_PROFILE = "this is not = = toml\n"
UNREADABLE_REASON = "Expected '=' after a key in a key/value pair (at line 1, column 6)"
EVERY_FLAG = SettingFlags(
    base_branch="main",
    max_concurrent=2,
    isolation="none",
    verify=("uv run pytest -q",),
    harness_timeout=600.0,
    harness_timeouts={"plan": 120.0},
    max_limit_wait_hours=1.0,
)


def a_service(profile: str | None) -> RunSettingsService:
    a_repository(profile=profile)
    return RunSettingsService(wired().app.ports.runs.settings)


def test_flags_beat_the_profile_which_beats_the_default():
    flags = SettingFlags(max_concurrent=2, verify=("uv run pytest -q",), max_limit_wait_hours=1.0)

    settings = a_service(FULL_PROFILE).resolve(REPO, flags)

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
    settings = a_service(None).resolve(REPO, SettingFlags(max_concurrent=3))

    assert settings == RecordedSettings(max_concurrent=3)


def test_the_profile_is_read_once_even_when_every_flag_is_given():
    with pytest.raises(InvalidProfileError):
        a_service(INVALID_PROFILE).resolve(REPO, EVERY_FLAG)
    PROFILE_FILE.write_text(EIGHT_WIDE, encoding="utf-8")

    settings = RunSettingsService(wired().app.ports.runs.settings).resolve(REPO, EVERY_FLAG)

    assert settings.max_concurrent == 2


@pytest.mark.parametrize("profile, refusal, field, value", [
    pytest.param(INVALID_PROFILE, InvalidProfileError, "problems", INVALID_PROBLEMS, id="invalid"),
    pytest.param(UNREADABLE_PROFILE, UnreadableProfileError, "reason", UNREADABLE_REASON, id="unreadable"),
])
def test_an_invalid_or_unreadable_profile_refuses_the_run(profile, refusal, field, value):
    service = a_service(profile)

    with pytest.raises(refusal) as raised:
        service.resolve(REPO, SettingFlags())

    assert (raised.value.path, getattr(raised.value, field)) == (PROFILE_FILE, value)


def test_an_invalid_profile_is_reported_before_a_bad_flag():
    service = a_service(INVALID_PROFILE)

    with pytest.raises(InvalidProfileError) as raised:
        service.resolve(REPO, SettingFlags(max_concurrent=0))

    assert (raised.value.path, raised.value.problems) == (PROFILE_FILE, INVALID_PROBLEMS)


def test_a_bad_flag_is_refused_after_the_profile_is_read():
    service = a_service(None)

    with pytest.raises(ValueError, match="RecordedSettings"):
        service.resolve(REPO, SettingFlags(max_concurrent=0))


def test_a_relative_repository_is_refused_before_the_profile_is_read():
    service = a_service(INVALID_PROFILE)

    with pytest.raises(ValueError, match="absolute") as raised:
        service.resolve(Path("repo"), SettingFlags())

    assert str(raised.value) == "resolve needs an absolute repo_dir, got PosixPath('repo')"
