from pathlib import Path

import pytest

from tests.modules.runs.application.services.story_rig import ROOT, TASK_PHASES, a_settle_rig
from unlit.modules.runs.application.logic.base_branch import CHECKED_OUT, ORIGIN_HEAD, branch_probes
from unlit.modules.runs.contract import RunSettled, SettleRun
from unlit.modules.runs.domain.errors import (
    BaseBranchError,
    InvalidProfileError,
    InvalidWorkflowError,
    IsolationUnavailableError,
    RecordsRefusedError,
    RunFlagError,
    UnknownFlowError,
    UnreadableProfileError,
)
from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.settings import ProfileValues, RecordedSettings

FOLDER = Path("rel/repo")
REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"
TASK_TEXT = ", ".join(TASK_PHASES)
UNAVAILABLE = IsolationUnavailableError("bwrap", "bwrap --ro-bind / / true: exit 1")
PROFILE = ProfileValues(
    base_branch="trunk", max_concurrent=3, isolation="bwrap", verify=("profile suite",), harness_timeout=900.0,
    harness_timeouts={"review": 1200.0},
)
EDITS = {"steps": ["nope"]}
CHECKER = CheckConfig(commands=["chk"], max_fixes=3)


def heads(name: str) -> tuple[str, ...]:
    return branch_probes(name)[0]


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

    assert (caught.value.option, rig.records.located_from, rig.profiles.calls, rig.isolation.asked, rig.steps.calls) == (
        option, [], [], [], [],
    )


def test_a_refused_locate_reads_no_profile_probes_nothing_and_runs_no_git():
    rig = a_settle_rig(located=RecordsRefusedError("RepoDirError", REPO_DIR))

    with pytest.raises(RecordsRefusedError) as caught:
        rig.flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p"))

    assert (caught.value.kind, rig.records.located_from, rig.profiles.calls, rig.isolation.asked, rig.steps.calls) == (
        "RepoDirError", [FOLDER], [], [], [],
    )


def test_the_profile_is_read_once_at_the_located_root():
    rig = a_settle_rig()

    settled = rig.flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p"))

    assert (settled.root, rig.records.located_from, rig.profiles.calls) == (ROOT, [FOLDER], [ROOT])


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
    assert a_settle_rig(PROFILE).flags().settle(when).settings == settled


def test_with_a_silent_profile_the_defaults_apply():
    assert a_settle_rig().flags().settle(SettleRun(FOLDER, board=True)) == RunSettled(
        ROOT, RecordedSettings(), "main", "bwrap",
    )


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


def test_an_unavailable_isolation_runs_no_git():
    rig = a_settle_rig(isolation={"bwrap": UNAVAILABLE})

    with pytest.raises(IsolationUnavailableError) as caught:
        rig.flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p", isolation="bwrap"))

    assert (caught.value, rig.isolation.asked, rig.steps.calls) == (UNAVAILABLE, ["bwrap"], [])


@pytest.mark.parametrize("profile, when, asked", [
    pytest.param(None, SettleRun(FOLDER, milestone="m", branch_prefix="p"), ["auto"], id="default-auto"),
    pytest.param(PROFILE, SettleRun(FOLDER, milestone="m", branch_prefix="p"), ["bwrap"], id="profile"),
    pytest.param(PROFILE, SettleRun(FOLDER, milestone="m", branch_prefix="p", isolation="none"), ["none"], id="flag"),
    pytest.param(PROFILE, SettleRun(FOLDER, milestone="m", branch_prefix="p", dry_run=True), [],
                 id="dry-run-probes-nothing"),
])
def test_the_isolation_asked_is_the_settled_one(profile, when, asked):
    rig = a_settle_rig(profile)

    rig.flags().settle(when)

    assert rig.isolation.asked == asked


@pytest.mark.parametrize("profile, when, argvs, base", [
    pytest.param(None, SettleRun(FOLDER, milestone="m", branch_prefix="p"), [ORIGIN_HEAD, CHECKED_OUT, heads("main")],
                 "main", id="derived"),
    pytest.param(PROFILE, SettleRun(FOLDER, milestone="m", branch_prefix="p"), [heads("trunk")], "trunk", id="profile"),
    pytest.param(PROFILE, SettleRun(FOLDER, milestone="m", branch_prefix="p", base_branch="main"), [heads("main")],
                 "main", id="flag"),
    pytest.param(None, SettleRun(FOLDER, milestone="m", branch_prefix="p", dry_run=True),
                 [ORIGIN_HEAD, CHECKED_OUT, heads("main")], "main", id="dry-run-still-resolves"),
])
def test_the_base_asked_is_the_settled_one_at_the_located_root(profile, when, argvs, base):
    rig = a_settle_rig(profile)

    settled = rig.flags().settle(when)

    assert (settled.base_branch, rig.steps.calls) == (base, [(ROOT, argv) for argv in argvs])


def test_a_missing_base_branch_is_refused_after_the_probe():
    rig = a_settle_rig()

    with pytest.raises(BaseBranchError) as caught:
        rig.flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p", base_branch="nope"))

    assert (caught.value.branches, rig.isolation.asked) == (("main", "trunk"), ["auto"])


@pytest.mark.parametrize("dry_run", [pytest.param(False, id="run"), pytest.param(True, id="dry-run")])
def test_a_refused_declaration_is_an_invalid_profile_before_the_probe_and_git(dry_run):
    rig = a_settle_rig(ProfileValues(task_edits=EDITS))
    refused = InvalidWorkflowError([("steps[0]", "names no step"), ("", "phase 'x': bad")])
    rig.steps.digests = refused

    with pytest.raises(InvalidProfileError) as caught:
        rig.flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p", dry_run=dry_run))

    assert (
        caught.value.path, caught.value.problems, caught.value.__cause__ is refused, rig.isolation.asked, rig.steps.calls,
    ) == (
        ROOT / "unlit.toml",
        (("workflow.task.steps[0]", "names no step"), ("workflow.task", "phase 'x': bad")),
        True, [], [],
    )


@pytest.mark.parametrize("profile", [
    pytest.param(None, id="silent"),
    pytest.param(ProfileValues(check=CHECKER), id="checker"),
])
def test_a_profile_with_no_edits_asks_the_workflow_nothing(profile):
    rig = a_settle_rig(profile)

    rig.flags().settle(SettleRun(FOLDER, board=True))

    assert [entry for entry in rig.journal if entry[0] == "workflow_digests"] == []


@pytest.mark.parametrize("profile, asked, settings", [
    pytest.param(ProfileValues(check=CHECKER, task_edits=EDITS), [("workflow_digests", 3, EDITS)],
                 RecordedSettings(check=CHECKER, task_edits=EDITS), id="checker-caps"),
    pytest.param(ProfileValues(task_edits=EDITS), [("workflow_digests", None, EDITS)],
                 RecordedSettings(task_edits=EDITS), id="no-checker"),
])
def test_accepted_edits_settle_as_before_and_are_asked_once_with_the_cap(profile, asked, settings):
    rig = a_settle_rig(profile)
    rig.steps.digests = {"task": "t", "integrate": "i", "repair": "r"}

    settled = rig.flags().settle(SettleRun(FOLDER, board=True))

    assert (settled, [entry for entry in rig.journal if entry[0] == "workflow_digests"]) == (
        RunSettled(ROOT, settings, "main", "bwrap"), asked,
    )


def test_a_profile_refusal_asks_the_workflow_nothing():
    refusal = InvalidProfileError(ROOT / "unlit.toml", [("run.max_concurrent", "must be at least 1")])
    rig = a_settle_rig(refusal)
    rig.steps.digests = RuntimeError("the workflow was asked")

    with pytest.raises(InvalidProfileError) as caught:
        rig.flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p"))

    assert (caught.value is refusal, [entry for entry in rig.journal if entry[0] == "workflow_digests"]) == (True, [])


def test_any_other_failure_of_the_flow_check_propagates():
    rig = a_settle_rig(ProfileValues(task_edits=EDITS))
    broke = RuntimeError("the workflow is down")
    rig.steps.digests = broke

    with pytest.raises(RuntimeError) as caught:
        rig.flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p"))

    assert (caught.value is broke, rig.isolation.asked, rig.steps.calls) == (True, [], [])


TASK_FLOW = {"name": "task", "remove": ["validate_plan"]}
FAST_FLOW = {"name": "fast", "remove": ["spec"]}
FLOWED = ProfileValues(task_edits=TASK_FLOW, flows={"task": TASK_FLOW, "fast": FAST_FLOW})
FAST_ONLY = ProfileValues(flows={"fast": FAST_FLOW})
DIGESTS = {"task": "t", "integrate": "i"}


def digests_asked(rig) -> list[tuple]:
    return [entry for entry in rig.journal if entry[0] == "workflow_digests"]


def test_a_named_flow_is_the_runs_task_edits():
    rig = a_settle_rig(FLOWED)
    rig.steps.digests = DIGESTS

    settled = rig.flags().settle(SettleRun(FOLDER, board=True, workflow="fast"))

    assert (settled.settings.task_edits, digests_asked(rig)) == (FAST_FLOW, [("workflow_digests", None, FAST_FLOW)])


@pytest.mark.parametrize("profile, when, names", [
    pytest.param(FLOWED, SettleRun(FOLDER, board=True, workflow="quick"), "fast, task", id="names-there-are"),
    pytest.param(None, SettleRun(FOLDER, board=True, workflow="quick"), "none", id="silent-profile"),
    pytest.param(FLOWED, SettleRun(FOLDER, board=True, workflow=""), "fast, task", id="empty-name"),
    pytest.param(FLOWED, SettleRun(FOLDER, milestone="m", branch_prefix="p", dry_run=True, workflow="quick"),
                 "fast, task", id="dry-run"),
    pytest.param(FLOWED, SettleRun(FOLDER, card="c1", branch_prefix="p", workflow="quick"), "fast, task", id="card"),
])
def test_an_unknown_workflow_is_refused_with_the_names_there_are(profile, when, names):
    rig = a_settle_rig(profile)
    rig.steps.digests = DIGESTS

    with pytest.raises(RunFlagError) as caught:
        rig.flags().settle(when)

    assert (
        caught.value.option, caught.value.message, type(caught.value.__cause__), rig.profiles.calls,
        rig.isolation.asked, rig.steps.calls, digests_asked(rig),
    ) == (
        "'--workflow'", f"names no workflow of /w/repo/unlit.toml; it has: {names}", UnknownFlowError, [ROOT],
        [], [], [],
    )


def test_a_profile_refusal_wins_over_an_unknown_workflow():
    refusal = InvalidProfileError(ROOT / "unlit.toml", [("run.max_concurrent", "must be at least 1")])

    with pytest.raises(InvalidProfileError) as caught:
        a_settle_rig(refusal).flags().settle(SettleRun(FOLDER, board=True, workflow="quick"))

    assert caught.value is refusal


def test_a_flag_refusal_wins_over_an_unknown_workflow():
    rig = a_settle_rig(FLOWED)

    with pytest.raises(RunFlagError) as caught:
        rig.flags().settle(SettleRun(FOLDER, card="c1", milestone="m", branch_prefix="p", workflow="quick"))

    assert (caught.value.option, rig.profiles.calls) == ("'--card' / '--milestone'", [])


@pytest.mark.parametrize("profile, edits, asked", [
    pytest.param(FLOWED, TASK_FLOW, [("workflow_digests", None, TASK_FLOW)], id="the-flow-task"),
    pytest.param(FAST_ONLY, None, [], id="no-task-flow-asks-nothing"),
])
def test_no_flag_is_the_flow_named_task(profile, edits, asked):
    rig = a_settle_rig(profile)
    rig.steps.digests = DIGESTS

    settled = rig.flags().settle(SettleRun(FOLDER, board=True))

    assert (settled.settings.task_edits, digests_asked(rig)) == (edits, asked)


def test_a_refused_named_flow_is_keyed_by_its_name():
    rig = a_settle_rig(FLOWED)
    rig.steps.digests = InvalidWorkflowError([("steps[0]", "x"), ("", "y")])

    with pytest.raises(InvalidProfileError) as caught:
        rig.flags().settle(SettleRun(FOLDER, board=True, workflow="fast"))

    assert (caught.value.path, caught.value.problems) == (
        ROOT / "unlit.toml", (("workflow.fast.steps[0]", "x"), ("workflow.fast", "y")),
    )


@pytest.mark.parametrize("profile", [
    pytest.param(FLOWED, id="with-a-task-flow"),
    pytest.param(FAST_ONLY, id="without-a-task-flow"),
    pytest.param(None, id="silent-profile"),
])
def test_workflow_task_is_the_run_without_the_flag(profile):
    named = a_settle_rig(profile)
    named.steps.digests = DIGESTS
    plain = a_settle_rig(profile)
    plain.steps.digests = DIGESTS

    with_flag = named.flags().settle(SettleRun(FOLDER, board=True, workflow="task"))
    without = plain.flags().settle(SettleRun(FOLDER, board=True))

    assert (with_flag, digests_asked(named)) == (without, digests_asked(plain))
