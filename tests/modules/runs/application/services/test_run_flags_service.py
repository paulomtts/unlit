from pathlib import Path

import pytest

from tests.modules.runs.application.services.story_rig import ROOT, TASK_PHASES, a_settle_rig
from unlit.modules.runs.contract import SettleRun
from unlit.modules.runs.domain.errors import InvalidProfileError, RecordsRefusedError, RunFlagError, UnreadableProfileError
from unlit.modules.runs.domain.settings import ProfileValues, RecordedSettings

FOLDER = Path("rel/repo")
REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"
TASK_TEXT = ", ".join(TASK_PHASES)
PROFILE = ProfileValues(
    base_branch="trunk", max_concurrent=3, isolation="bwrap", verify=("profile suite",), harness_timeout=900.0,
    harness_timeouts={"review": 1200.0},
)
FROM_PROFILE = RecordedSettings(
    base_branch="trunk", max_concurrent=3, isolation="bwrap", verify=("profile suite",), harness_timeout=900.0,
    harness_timeouts={"review": 1200.0},
)


@pytest.mark.parametrize("harness_timeouts, override", [
    pytest.param((), None, id="none-given"),
    pytest.param(("900", "implement=3600"), (900.0, {"implement": 3600.0}), id="default-and-phase"),
    pytest.param(("resolve=600",), (None, {"resolve": 600.0}), id="resolve-accepted"),
])
def test_resume_flags_parse_the_timeouts_against_the_milestone_phases_and_read_nothing(harness_timeouts, override):
    rig = a_settle_rig()

    answer = rig.flags().resume_flags(("uv run pytest",), from_env=False, verify_json=None, harness_timeouts=harness_timeouts)

    assert (answer, rig.records.located_from, rig.profiles.calls, rig.journal) == (
        (("uv run pytest",), override), [], [], [],
    )


def test_resume_flags_take_the_suite_from_the_environment():
    assert a_settle_rig().flags().resume_flags((), from_env=True, verify_json='["a", "b"]', harness_timeouts=()) == (
        ("a", "b"), None,
    )


@pytest.mark.parametrize("verify, from_env, verify_json, harness_timeouts, option", [
    pytest.param(("x",), True, "[]", (), "--verify-from-env", id="from-env-with-verify"),
    pytest.param((), False, None, ("59",), "'--harness-timeout'", id="timeout"),
    pytest.param((), True, None, ("59",), "--verify-from-env", id="suite-before-timeout"),
])
def test_resume_flags_refuse_a_bad_flag(verify, from_env, verify_json, harness_timeouts, option):
    rig = a_settle_rig()

    with pytest.raises(RunFlagError) as caught:
        rig.flags().resume_flags(verify, from_env=from_env, verify_json=verify_json, harness_timeouts=harness_timeouts)

    assert (caught.value.option, rig.records.located_from, rig.profiles.calls) == (option, [], [])


@pytest.mark.parametrize("when, option", [
    pytest.param(SettleRun(FOLDER, milestone="m", branch_prefix="p", verify_from_env=True), "--verify-from-env",
                 id="from-env"),
    pytest.param(SettleRun(FOLDER, card="c1", milestone="m", branch_prefix="p"), "'--card' / '--milestone'", id="target"),
    pytest.param(SettleRun(FOLDER, milestone="m", branch_prefix="p", harness_timeouts=("59",)), "'--harness-timeout'",
                 id="timeout"),
    pytest.param(SettleRun(FOLDER, card="c1", milestone="m", verify_from_env=True), "--verify-from-env",
                 id="from-env-before-target"),
    pytest.param(SettleRun(FOLDER, card="c1", milestone="m", branch_prefix="p", harness_timeouts=("abc",)),
                 "'--card' / '--milestone'", id="target-before-timeout"),
])
def test_a_flag_refusal_locates_nothing_and_reads_no_profile(when, option):
    rig = a_settle_rig()

    with pytest.raises(RunFlagError) as caught:
        rig.flags().settle(when)

    assert (caught.value.option, rig.records.located_from, rig.profiles.calls) == (option, [], [])


def test_a_refused_locate_reads_no_profile():
    rig = a_settle_rig(located=RecordsRefusedError("RepoDirError", REPO_DIR))

    with pytest.raises(RecordsRefusedError) as caught:
        rig.flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p"))

    assert (caught.value.kind, rig.records.located_from, rig.profiles.calls) == ("RepoDirError", [FOLDER], [])


def test_the_profile_is_read_once_at_the_located_root():
    rig = a_settle_rig()

    root, _settings = rig.flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p"))

    assert (root, rig.records.located_from, rig.profiles.calls) == (ROOT, [FOLDER], [ROOT])


@pytest.mark.parametrize("when, listed", [
    pytest.param(SettleRun(FOLDER, card="c1", branch_prefix="p", harness_timeouts=("bogus=600",)), TASK_TEXT, id="card"),
    pytest.param(SettleRun(FOLDER, story="s", branch_prefix="p", harness_timeouts=("bogus=600",)), TASK_TEXT, id="story"),
    pytest.param(SettleRun(FOLDER, milestone="m", branch_prefix="p", harness_timeouts=("bogus=600",)),
                 f"{TASK_TEXT}, resolve", id="milestone"),
    pytest.param(SettleRun(FOLDER, board=True, harness_timeouts=("bogus=600",)), f"{TASK_TEXT}, resolve", id="board"),
])
def test_the_timeouts_are_checked_against_the_target_s_agent_phases(when, listed):
    with pytest.raises(RunFlagError) as caught:
        a_settle_rig().flags().settle(when)

    assert caught.value.message == f"'bogus=600': unknown phase 'bogus'; the agent phases are: {listed}"


@pytest.mark.parametrize("when, settled", [
    pytest.param(SettleRun(FOLDER, milestone="m", branch_prefix="p"), FROM_PROFILE, id="profile"),
    pytest.param(
        SettleRun(FOLDER, milestone="m", branch_prefix="p", base_branch="main", max_concurrent=2, isolation="none",
                  verify=("flag suite",), harness_timeouts=("600",), max_limit_wait_hours=1.5),
        RecordedSettings(base_branch="main", max_concurrent=2, isolation="none", verify=("flag suite",),
                         harness_timeout=600.0, max_limit_wait_hours=1.5),
        id="flags",
    ),
    pytest.param(SettleRun(FOLDER, milestone="m", branch_prefix="p", verify_from_env=True, verify_json='["env suite"]'),
                 FROM_PROFILE.model_copy(update={"verify": ("env suite",)}), id="suite-from-env"),
    pytest.param(SettleRun(FOLDER, milestone="m", branch_prefix="p", verify_from_env=True, verify_json="[]"),
                 FROM_PROFILE, id="an-empty-suite-from-env-is-not-given"),
    pytest.param(SettleRun(FOLDER, milestone="m", branch_prefix="p", harness_timeouts=("resolve=600",)),
                 FROM_PROFILE.model_copy(update={"harness_timeout": None, "harness_timeouts": {"resolve": 600.0}}),
                 id="a-per-phase-flag-replaces-both-timeouts"),
])
def test_a_flag_beats_the_profile_and_the_profile_beats_the_default(when, settled):
    assert a_settle_rig(PROFILE).flags().settle(when) == (ROOT, settled)


def test_with_a_silent_profile_the_defaults_apply():
    assert a_settle_rig().flags().settle(SettleRun(FOLDER, board=True)) == (ROOT, RecordedSettings())


@pytest.mark.parametrize("refusal", [
    pytest.param(InvalidProfileError(ROOT / "unlit.toml", [("run.max_concurrent", "must be at least 1")]), id="invalid"),
    pytest.param(UnreadableProfileError(ROOT / "unlit.toml", "bad toml"), id="unreadable"),
])
def test_a_profile_refusal_propagates(refusal):
    with pytest.raises(type(refusal)) as caught:
        a_settle_rig(refusal).flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p"))

    assert caught.value is refusal


def test_a_flag_that_breaks_a_settings_rule_is_a_value_error_after_the_read():
    rig = a_settle_rig()

    with pytest.raises(ValueError, match="max_limit_wait_hours"):
        rig.flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p", max_limit_wait_hours=-1.0))

    assert rig.profiles.calls == [ROOT]
