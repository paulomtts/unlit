import contextlib
from collections.abc import Mapping
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import SILENT_PROFILE, TASK_PHASES, Wired, a_repository, git, wired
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
from unlit.modules.runs.domain.settings import RecordedSettings

NOWHERE = SANDBOX / "nowhere"
RELATIVE = Path(REPO.name)
"""`REPO` as typed from its parent folder."""
REPO_DIR = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
PROFILE_FILE = REPO / "unlit.toml"
TASK_TEXT = ", ".join(TASK_PHASES)
TRUNK = {"trunk": ["t"]}
BWRAP_PROBE = "bwrap --bind / / --dev-bind /dev /dev --proc /proc --unshare-pid --die-with-parent --new-session true"
PROFILE = (
    '[run]\nbase_branch = "trunk"\nmax_concurrent = 3\nisolation = "bwrap"\n\n'
    '[verify]\ncommands = ["profile suite"]\n\n'
    "[harness]\ntimeout = 900\n\n[harness.timeouts]\nreview = 1200\n"
)
FROM_PROFILE = RecordedSettings(
    base_branch="trunk", max_concurrent=3, isolation="bwrap", verify=("profile suite",), harness_timeout=900.0,
    harness_timeouts={"review": 1200.0},
)
INVALID_PROFILE = "[run]\nmax_concurrent = 0\n"
INVALID_PROBLEMS = (("run.max_concurrent", "must be 1 or more"),)
UNREADABLE_PROFILE = "[run\n"
UNREADABLE_REASON = "Expected ']' at the end of a table declaration (at line 1, column 5)"
CHECKER_PROFILE = '[check]\ncommands = ["chk"]\nmax_fixes = 3\n'
CHECKER = CheckConfig(commands=["chk"], max_fixes=3)
NO_STEP = f"names no built-in step and has no [step.nope] table; the built-in steps are: {TASK_TEXT}"
LATE_GOTO = "must name a step that comes before 'lint'"
TASK_FLOW = {"name": "task", "remove": ["validate_plan"]}
FAST_FLOW = {"name": "fast", "remove": ["spec"]}
TASK_TABLE = '[workflow.task]\nremove = ["validate_plan"]\n'
FAST_TABLE = '[workflow.fast]\nremove = ["spec"]\n'
FLOWED = f"{TASK_TABLE}\n{FAST_TABLE}"
FAST_ONLY = FAST_TABLE
BROKEN_TASK = '[workflow.task]\nremove = ["nope"]\n'
BROKEN_FAST = '[workflow.fast]\nremove = ["nope"]\n'


def refused_flow(name: str) -> str:
    """A profile whose flow `name` the workflow refuses with two problems: `steps[0]` names no step, and the step
    `lint`'s `on_fail` names a later step."""
    return (
        f'[workflow.{name}]\nsteps = ["nope", "implement", "lint"]\n\n'
        f'[workflow.{name}.step.lint]\nrun = ["true"]\non_fail = "review"\n'
    )


def wired_over(
    profile: str | None = SILENT_PROFILE,
    probes: Mapping[str, int | BaseException] | None = None,
    checked_out: str = "main",
) -> Wired:
    """The program over a new `REPO` holding `profile` (no `unlit.toml` when `None`) and the branches `main` and
    `trunk`, with `checked_out` checked out, its probe runner answering `probes` (`bwrap` passes when `None`)."""
    a_repository(TRUNK, profile)
    git(REPO, "checkout", "-q", checked_out)
    return wired(probes={"bwrap": 0} if probes is None else probes)


def probed(w: Wired) -> list[str]:
    """The first word of each isolation probe `w`'s probe runner ran, in order."""
    return [argv[0] for argv in w.fakes.probes.calls]


@pytest.mark.parametrize("harness_timeouts, override", [
    pytest.param((), None, id="none-given"),
    pytest.param(("900", "implement=3600"), (900.0, {"implement": 3600.0}), id="default-and-phase"),
    pytest.param(("resolve=600",), (None, {"resolve": 600.0}), id="resolve-accepted"),
])
def test_resume_flags_parse_the_timeouts_against_the_milestone_phases_and_read_nothing(harness_timeouts, override):
    w = wired_over()

    answer = w.flags().resume_flags(("uv run pytest",), from_env=False, verify_json=None, harness_timeouts=harness_timeouts)

    assert (answer, probed(w)) == ((("uv run pytest",), override), [])


def test_resume_flags_take_the_suite_from_the_environment():
    assert wired_over().flags().resume_flags((), from_env=True, verify_json='["a", "b"]', harness_timeouts=()) == (
        ("a", "b"), None,
    )


@pytest.mark.parametrize("verify, from_env, verify_json, harness_timeouts, option", [
    pytest.param(("x",), True, "[]", (), "--verify-from-env", id="from-env-with-verify"),
    pytest.param((), False, None, ("59",), "'--harness-timeout'", id="timeout"),
    pytest.param((), True, None, ("59",), "--verify-from-env", id="suite-before-timeout"),
])
def test_resume_flags_refuse_a_bad_flag(verify, from_env, verify_json, harness_timeouts, option):
    w = wired_over()

    with pytest.raises(RunFlagError) as caught:
        w.flags().resume_flags(verify, from_env=from_env, verify_json=verify_json, harness_timeouts=harness_timeouts)

    assert (caught.value.option, probed(w)) == (option, [])


@pytest.mark.parametrize("max_concurrent, max_limit_wait_hours, refusal", [
    pytest.param(0, None, ("'--max-concurrent'", "--max-concurrent must be at least 1, got 0"), id="zero stories"),
    pytest.param(-2, None, ("'--max-concurrent'", "--max-concurrent must be at least 1, got -2"), id="negative stories"),
    pytest.param(None, -1.0, ("'--max-limit-wait'", "--max-limit-wait must be 0 or more, got -1.0"), id="a negative wait"),
    pytest.param(
        None, float("nan"), ("'--max-limit-wait'", "--max-limit-wait must be 0 or more, got nan"),
        id="a wait that is not a number",
    ),
    pytest.param(None, float("inf"), ("'--max-limit-wait'", "--max-limit-wait must be 0 or more, got inf"), id="an infinite wait"),
    pytest.param(0, -1.0, ("'--max-concurrent'", "--max-concurrent must be at least 1, got 0"), id="the concurrency first"),
    pytest.param(4, 0.0, None, id="both fine"),
    pytest.param(None, None, None, id="none given"),
])
def test_resume_bounds(max_concurrent, max_limit_wait_hours, refusal):
    w = wired_over()

    with pytest.raises(RunFlagError) if refusal else contextlib.nullcontext() as caught:
        answer = w.flags().resume_bounds(max_concurrent, max_limit_wait_hours)

    if refusal:
        assert ((caught.value.option, caught.value.message), probed(w)) == (refusal, [])
    else:
        assert (answer, probed(w)) == (None, [])


@pytest.mark.parametrize("when, option", [
    pytest.param(SettleRun(NOWHERE, milestone="m", branch_prefix="p", verify_from_env=True), "--verify-from-env",
                 id="from-env"),
    pytest.param(SettleRun(NOWHERE, card="c1", milestone="m", branch_prefix="p"), "'--card' / '--milestone'",
                 id="target"),
    pytest.param(SettleRun(NOWHERE, milestone="m", branch_prefix="p", harness_timeouts=("59",)), "'--harness-timeout'",
                 id="timeout"),
    pytest.param(SettleRun(NOWHERE, card="c1", milestone="m", verify_from_env=True), "--verify-from-env",
                 id="from-env-before-target"),
    pytest.param(SettleRun(NOWHERE, card="c1", milestone="m", branch_prefix="p", harness_timeouts=("abc",)),
                 "'--card' / '--milestone'", id="target-before-timeout"),
])
def test_a_flag_refusal_locates_nothing_and_reads_no_profile(when, option):
    w = wired_over(UNREADABLE_PROFILE)

    with pytest.raises(RunFlagError) as caught:
        w.flags().settle(when)

    assert (caught.value.option, probed(w)) == (option, [])


def test_a_refused_locate_reads_no_profile_probes_nothing_and_runs_no_git():
    w = wired_over()

    with pytest.raises(RecordsRefusedError) as caught:
        w.flags().settle(SettleRun(NOWHERE, milestone="m", branch_prefix="p", base_branch="nope"))

    assert (caught.value.kind, caught.value.message, probed(w)) == ("RepoDirError", REPO_DIR, [])


def test_the_profile_is_read_once_at_the_located_root():
    w = wired_over(PROFILE)

    with contextlib.chdir(REPO.parent):
        settled = w.flags().settle(SettleRun(RELATIVE, milestone="m", branch_prefix="p"))

    assert (settled.root, settled.settings) == (REPO, FROM_PROFILE)


@pytest.mark.parametrize("when, listed", [
    pytest.param(SettleRun(REPO, card="c1", branch_prefix="p", harness_timeouts=("bogus=600",)), TASK_TEXT, id="card"),
    pytest.param(SettleRun(REPO, story="s", branch_prefix="p", harness_timeouts=("bogus=600",)), TASK_TEXT, id="story"),
    pytest.param(SettleRun(REPO, milestone="m", branch_prefix="p", harness_timeouts=("bogus=600",)),
                 f"{TASK_TEXT}, resolve", id="milestone"),
    pytest.param(SettleRun(REPO, board=True, harness_timeouts=("bogus=600",)), f"{TASK_TEXT}, resolve", id="board"),
])
def test_the_timeouts_are_checked_against_the_target_s_agent_phases(when, listed):
    with pytest.raises(RunFlagError) as caught:
        wired_over().flags().settle(when)

    assert caught.value.message == f"'bogus=600': unknown phase 'bogus'; the agent phases are: {listed}"


@pytest.mark.parametrize("when, settled", [
    pytest.param(SettleRun(REPO, milestone="m", branch_prefix="p"), FROM_PROFILE, id="profile"),
    pytest.param(
        SettleRun(REPO, milestone="m", branch_prefix="p", base_branch="main", max_concurrent=2, isolation="none",
                  verify=("flag suite",), harness_timeouts=("600",), max_limit_wait_hours=1.5),
        RecordedSettings(base_branch="main", max_concurrent=2, isolation="none", verify=("flag suite",),
                         harness_timeout=600.0, max_limit_wait_hours=1.5),
        id="flags",
    ),
    pytest.param(SettleRun(REPO, milestone="m", branch_prefix="p", verify_from_env=True, verify_json='["env suite"]'),
                 FROM_PROFILE.model_copy(update={"verify": ("env suite",)}), id="suite-from-env"),
    pytest.param(SettleRun(REPO, milestone="m", branch_prefix="p", verify_from_env=True, verify_json="[]"),
                 FROM_PROFILE, id="an-empty-suite-from-env-is-not-given"),
    pytest.param(SettleRun(REPO, milestone="m", branch_prefix="p", harness_timeouts=("resolve=600",)),
                 FROM_PROFILE.model_copy(update={"harness_timeout": None, "harness_timeouts": {"resolve": 600.0}}),
                 id="a-per-phase-flag-replaces-both-timeouts"),
])
def test_a_flag_beats_the_profile_and_the_profile_beats_the_default(when, settled):
    assert wired_over(PROFILE).flags().settle(when).settings == settled


def test_with_a_silent_profile_the_defaults_apply():
    assert wired_over().flags().settle(SettleRun(REPO, board=True)) == RunSettled(
        REPO, RecordedSettings(), "main", "bwrap",
    )


@pytest.mark.parametrize("profile, refusal, field, value", [
    pytest.param(INVALID_PROFILE, InvalidProfileError, "problems", INVALID_PROBLEMS, id="invalid"),
    pytest.param(UNREADABLE_PROFILE, UnreadableProfileError, "reason", UNREADABLE_REASON, id="unreadable"),
])
def test_a_profile_refusal_propagates(profile, refusal, field, value):
    with pytest.raises(refusal) as caught:
        wired_over(profile).flags().settle(SettleRun(REPO, milestone="m", branch_prefix="p"))

    assert (caught.value.path, getattr(caught.value, field)) == (PROFILE_FILE, value)


def test_a_flag_that_breaks_a_settings_rule_is_a_value_error_after_the_read():
    w = wired_over()
    when = SettleRun(REPO, milestone="m", branch_prefix="p", max_limit_wait_hours=-1.0)

    with pytest.raises(ValueError, match="max_limit_wait_hours"):
        w.flags().settle(when)
    PROFILE_FILE.write_text(INVALID_PROFILE, encoding="utf-8")
    with pytest.raises(InvalidProfileError) as caught:
        w.flags().settle(when)

    assert caught.value.problems == INVALID_PROBLEMS


def test_an_unavailable_isolation_runs_no_git():
    w = wired_over(probes={"bwrap": 1})

    with pytest.raises(IsolationUnavailableError) as caught:
        w.flags().settle(SettleRun(REPO, milestone="m", branch_prefix="p", isolation="bwrap", base_branch="nope"))

    assert (caught.value.mode, caught.value.detail, probed(w)) == ("bwrap", f"{BWRAP_PROBE} exited 1", ["bwrap"])


@pytest.mark.parametrize("profile, when, asked", [
    pytest.param(SILENT_PROFILE, SettleRun(REPO, milestone="m", branch_prefix="p"), ("auto", "bwrap", ["bwrap"]),
                 id="default-auto"),
    pytest.param(PROFILE, SettleRun(REPO, milestone="m", branch_prefix="p"), ("bwrap", "bwrap", ["bwrap"]),
                 id="profile"),
    pytest.param(PROFILE, SettleRun(REPO, milestone="m", branch_prefix="p", isolation="none"), ("none", "direct", []),
                 id="flag"),
    pytest.param(PROFILE, SettleRun(REPO, milestone="m", branch_prefix="p", dry_run=True), ("bwrap", None, []),
                 id="dry-run-probes-nothing"),
])
def test_the_isolation_asked_is_the_settled_one(profile, when, asked):
    w = wired_over(profile)

    settled = w.flags().settle(when)

    assert (settled.settings.isolation, settled.launcher, probed(w)) == asked


@pytest.mark.parametrize("profile, checked_out, when, base", [
    pytest.param(SILENT_PROFILE, "trunk", SettleRun(RELATIVE, milestone="m", branch_prefix="p"), "trunk", id="derived"),
    pytest.param(PROFILE, "main", SettleRun(RELATIVE, milestone="m", branch_prefix="p"), "trunk", id="profile"),
    pytest.param(PROFILE, "trunk", SettleRun(RELATIVE, milestone="m", branch_prefix="p", base_branch="main"), "main",
                 id="flag"),
    pytest.param(SILENT_PROFILE, "trunk", SettleRun(RELATIVE, milestone="m", branch_prefix="p", dry_run=True), "trunk",
                 id="dry-run-still-resolves"),
])
def test_the_base_asked_is_the_settled_one_at_the_located_root(profile, checked_out, when, base):
    w = wired_over(profile, checked_out=checked_out)

    with contextlib.chdir(REPO.parent):
        settled = w.flags().settle(when)

    assert (settled.root, settled.base_branch) == (REPO, base)


def test_a_missing_base_branch_is_refused_after_the_probe():
    w = wired_over()

    with pytest.raises(BaseBranchError) as caught:
        w.flags().settle(SettleRun(REPO, milestone="m", branch_prefix="p", base_branch="nope"))

    assert (caught.value.branches, probed(w)) == (("main", "trunk"), ["bwrap"])


@pytest.mark.parametrize("dry_run", [pytest.param(False, id="run"), pytest.param(True, id="dry-run")])
def test_a_refused_declaration_is_an_invalid_profile_before_the_probe_and_git(dry_run):
    w = wired_over(refused_flow("task"))

    with pytest.raises(InvalidProfileError) as caught:
        w.flags().settle(SettleRun(REPO, milestone="m", branch_prefix="p", dry_run=dry_run, base_branch="nope"))

    cause = caught.value.__cause__
    assert (caught.value.path, caught.value.problems, type(cause), getattr(cause, "problems", None), probed(w)) == (
        PROFILE_FILE,
        (("workflow.task.steps[0]", NO_STEP), ("workflow.task.step.lint.on_fail", LATE_GOTO)),
        InvalidWorkflowError,
        (("steps[0]", NO_STEP), ("step.lint.on_fail", LATE_GOTO)),
        [],
    )


@pytest.mark.parametrize("profile, settings", [
    pytest.param(SILENT_PROFILE, RecordedSettings(), id="silent"),
    pytest.param(CHECKER_PROFILE, RecordedSettings(check=CHECKER), id="checker"),
])
def test_a_profile_with_no_edits_asks_the_workflow_nothing(profile, settings):
    assert wired_over(profile).flags().settle(SettleRun(REPO, board=True)) == RunSettled(REPO, settings, "main", "bwrap")


@pytest.mark.parametrize("profile, settings", [
    pytest.param(f"{CHECKER_PROFILE}\n{TASK_TABLE}", RecordedSettings(check=CHECKER, task_edits=TASK_FLOW),
                 id="checker-caps"),
    pytest.param(TASK_TABLE, RecordedSettings(task_edits=TASK_FLOW), id="no-checker"),
])
def test_accepted_edits_settle_as_before_and_are_asked_once_with_the_cap(profile, settings):
    settled = wired_over(profile).flags().settle(SettleRun(REPO, board=True))

    assert settled == RunSettled(REPO, settings, "main", "bwrap")


def test_a_profile_refusal_asks_the_workflow_nothing():
    with pytest.raises(InvalidProfileError) as caught:
        wired_over(f"{INVALID_PROFILE}\n{refused_flow('task')}").flags().settle(
            SettleRun(REPO, milestone="m", branch_prefix="p"),
        )

    assert (caught.value.problems, caught.value.__cause__) == (INVALID_PROBLEMS, None)


def test_a_named_flow_is_the_runs_task_edits():
    settled = wired_over(f"{BROKEN_TASK}\n{FAST_TABLE}").flags().settle(SettleRun(REPO, board=True, workflow="fast"))

    assert settled.settings.task_edits == FAST_FLOW


@pytest.mark.parametrize("profile, when, names", [
    pytest.param(FLOWED, SettleRun(REPO, board=True, workflow="quick"), "fast, task", id="names-there-are"),
    pytest.param(SILENT_PROFILE, SettleRun(REPO, board=True, workflow="quick"), "none", id="silent-profile"),
    pytest.param(FLOWED, SettleRun(REPO, board=True, workflow=""), "fast, task", id="empty-name"),
    pytest.param(FLOWED, SettleRun(REPO, milestone="m", branch_prefix="p", dry_run=True, workflow="quick"),
                 "fast, task", id="dry-run"),
    pytest.param(FLOWED, SettleRun(REPO, card="c1", branch_prefix="p", workflow="quick"), "fast, task", id="card"),
])
def test_an_unknown_workflow_is_refused_with_the_names_there_are(profile, when, names):
    w = wired_over(profile)

    with pytest.raises(RunFlagError) as caught:
        w.flags().settle(when)

    assert (caught.value.option, caught.value.message, type(caught.value.__cause__), probed(w)) == (
        "'--workflow'", f"names no workflow of {PROFILE_FILE}; it has: {names}", UnknownFlowError, [],
    )


def test_a_profile_refusal_wins_over_an_unknown_workflow():
    with pytest.raises(InvalidProfileError) as caught:
        wired_over(INVALID_PROFILE).flags().settle(SettleRun(REPO, board=True, workflow="quick"))

    assert caught.value.problems == INVALID_PROBLEMS


def test_a_flag_refusal_wins_over_an_unknown_workflow():
    w = wired_over(FLOWED)

    with pytest.raises(RunFlagError) as caught:
        w.flags().settle(SettleRun(NOWHERE, card="c1", milestone="m", branch_prefix="p", workflow="quick"))

    assert (caught.value.option, probed(w)) == ("'--card' / '--milestone'", [])


@pytest.mark.parametrize("profile, edits", [
    pytest.param(FLOWED, TASK_FLOW, id="the-flow-task"),
    pytest.param(BROKEN_FAST, None, id="no-task-flow-asks-nothing"),
])
def test_no_flag_is_the_flow_named_task(profile, edits):
    settled = wired_over(profile).flags().settle(SettleRun(REPO, board=True))

    assert settled.settings.task_edits == edits


def test_a_refused_named_flow_is_keyed_by_its_name():
    with pytest.raises(InvalidProfileError) as caught:
        wired_over(refused_flow("fast")).flags().settle(SettleRun(REPO, board=True, workflow="fast"))

    assert (caught.value.path, caught.value.problems) == (
        PROFILE_FILE, (("workflow.fast.steps[0]", NO_STEP), ("workflow.fast.step.lint.on_fail", LATE_GOTO)),
    )


@pytest.mark.parametrize("profile", [
    pytest.param(FLOWED, id="with-a-task-flow"),
    pytest.param(FAST_ONLY, id="without-a-task-flow"),
    pytest.param(SILENT_PROFILE, id="silent-profile"),
])
def test_workflow_task_is_the_run_without_the_flag(profile):
    flags = wired_over(profile).flags()

    with_flag = flags.settle(SettleRun(REPO, board=True, workflow="task"))
    without = flags.settle(SettleRun(REPO, board=True))

    assert with_flag == without
