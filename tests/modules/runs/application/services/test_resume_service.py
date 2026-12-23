from collections.abc import Callable
from datetime import timedelta
from typing import Any
from uuid import UUID

import pytest

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Garbles
from tests.modules.runs.application.wired import (
    TASK_PHASES,
    CardSeed,
    RunSeed,
    Wired,
    a_lease_row,
    events,
    wired,
)
from tests.modules.runs.builders import a_milestone_run
from unlit.modules.runs.contract import RunCard, RunReported, RunSettled, SettleRun, StartRun
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.errors import (
    IsolationUnavailableError,
    NotResumableError,
    RecordsRefusedError,
    RunFlagError,
    RunIsLiveError,
    UnknownRunError,
)
from unlit.modules.runs.domain.models import Run, RunConfig

PREFIX = "t"
RUN_ID = "20260101T000000Z-00000000"
"""The id the first run of a fresh `wired` mints, for its card or its milestone, at `NOW`."""
M, S, C = (str(UUID(int=n)) for n in (2, 3, 4))
"""The ids the board gives `CARDS`, in order, under the default id source."""
CARDS = [CardSeed("M"), CardSeed("S", parent="M"), CardSeed("C", parent="S")]
WORKTREE = REPO / ".claude/worktrees" / "t/task-c-00000000"
INTEGRATE_WORKTREE = REPO / ".claude/worktrees/t-integrate"
DIRECTORIES = [str(WORKTREE), str(INTEGRATE_WORKTREE)]
PASSED = a_result()
SUITES = [(["old"], PASSED), (["new"], PASSED), (["x"], PASSED)]
"""The verification commands the rows record or pass, each passing."""
PROBES = {"bwrap": 0, "unshare": 0}
"""Both isolations start on this host."""
NOWHERE = SANDBOX / "nowhere"
LIVE_PID = 41
DEAD_PID = 7
LIVE = LeaseHolder(run_id="r1", pid=LIVE_PID, host=HERE, heartbeat_at=NOW - timedelta(seconds=5))
DEAD = LeaseHolder(run_id=RUN_ID, pid=DEAD_PID, host=HERE, heartbeat_at=NOW - timedelta(minutes=10))
REPO_DIR = f"RepoDirError: --repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
UNKNOWN_TEXT = f"run 'r1' is not in the projection for {REPO} (`unlit runs` lists the ones that are)"
CANCELED_TEXT = "run r1 was canceled; start new work with `unlit run --card`"
CANCELED_MILESTONE_TEXT = "run r1 was canceled; start new work with `unlit run --milestone`"
LIVE_TEXT = (
    f"run r1 is still running in pid {LIVE_PID} on {HERE} (heartbeat 5s ago); wait for it to exit, or `unlit status r1`"
)
WORKFLOW_TEXT = "run 'r1' records workflow 'integrate', and `resume` continues only 'task' and 'milestone' runs"
FALLBACK = "isolation unavailable: bwrap not found; running direct"
UNAVAILABLE_TEXT = (
    "isolation bwrap is unavailable: bwrap --bind / / --dev-bind /dev /dev --proc /proc --unshare-pid --die-with-parent"
    " --new-session true exited 1 — pass --isolation none to run without it"
)
REPLACED_OLD = "verification: replaced in run record: ['old']"
KEPT_OLD = "verification: kept from checkpoint: ['old']"
"""What a resumed task run warns when a passed suite differs from the one its checkpoint holds."""


def a_stored_run(status: str, workflow: str = "task") -> Run:
    return a_milestone_run("r1", status=status, workflow=workflow).model_copy(
        update={"repo_dir": REPO, "config": RunConfig(launcher="bwrap", verify=["old"])},
    )


def recorded(*runs: Run) -> Wired:
    return wired(recorded=[RunSeed(run) for run in runs], alive={LIVE_PID: True, DEAD_PID: False})


def a_live(run: Run) -> Wired:
    w = recorded(run)
    a_lease_row(w, LIVE)
    return w


def reconfigured(w: Wired, settings: dict[str, Any]) -> Wired:
    """`w` with `RUN_ID`'s recorded config replaced by `RunConfig(**settings)`, written under a hold of the run."""
    records = w.app.ports.runs.records
    records.locate(REPO)
    run = records.load_run(RUN_ID)
    assert run is not None
    with records.hold(RUN_ID, ()):
        records.record_run(run.model_copy(update={"config": RunConfig(**settings)}))
    return w


def a_task_resume(probes: dict[str, int] = PROBES, **settings: Any) -> Wired:
    """A real card run of `C` verified by `old` and escalated at `review`, its record's config then
    `RunConfig(**settings)`; the agent's next plays all pass."""
    w = wired(
        cards=CARDS, plays={"review": [Garbles("not json")]},
        commands=SUITES, directories=DIRECTORIES, probes=probes, alive={DEAD_PID: False},
    )
    settled = w.runs.settle(SettleRun(REPO, card=C, branch_prefix=PREFIX, base_branch="main", isolation="none"))
    assert isinstance(settled, RunSettled), settled
    started = w.runs.run(StartRun(
        RunCard(C, PREFIX), settled.root, settled.base_branch, commands=["old"], launcher=settled.launcher,
    ))
    assert isinstance(started, RunReported) and started.report.get("failed_phase") == "review", started
    w.agent.plays = {}
    return reconfigured(w, settings)


def a_milestone_resume(probes: dict[str, int] = PROBES, story_id: str | None = None, **settings: Any) -> Wired:
    """A milestone run of `M` recorded escalated with `RunConfig(story_id=story_id, **settings)` and nothing driven;
    the agent's plays all pass."""
    run = a_milestone_run(RUN_ID, milestone_id=M).model_copy(update={
        "repo_dir": REPO, "branch_prefix": PREFIX, "config": RunConfig(story_id=story_id, **settings),
    })
    return wired(
        cards=CARDS, recorded=[RunSeed(run)], commands=SUITES, directories=DIRECTORIES, probes=probes,
        alive={DEAD_PID: False},
    )


def resumed(w: Wired, **given: Any) -> dict[str, Any]:
    return w.resumes().resume(RUN_ID, REPO, **given)


def stored(w: Wired, run_id: str = RUN_ID) -> Run:
    run = w.run(run_id)
    assert run is not None
    return run


def probed(w: Wired) -> list[str]:
    return [argv[0] for argv in w.fakes.probes.calls]


@pytest.mark.parametrize("given, folder, commands, error, message", [
    pytest.param(recorded, NOWHERE, (), RecordsRefusedError, REPO_DIR, id="repo-dir"),
    pytest.param(recorded, REPO, (), UnknownRunError, UNKNOWN_TEXT, id="unknown-run"),
    pytest.param(lambda: recorded(a_stored_run("canceled")), REPO, (), NotResumableError, CANCELED_TEXT, id="canceled"),
    pytest.param(lambda: recorded(a_stored_run("cancelled")), REPO, (), NotResumableError, CANCELED_TEXT,
                 id="cancelled"),
    pytest.param(lambda: recorded(a_stored_run("canceled", "milestone")), REPO, (), NotResumableError,
                 CANCELED_MILESTONE_TEXT, id="reset-run"),
    pytest.param(lambda: a_live(a_stored_run("canceled")), REPO, (), NotResumableError, CANCELED_TEXT,
                 id="canceled-and-live"),
    pytest.param(lambda: a_live(a_stored_run("stopped")), REPO, (), RunIsLiveError, LIVE_TEXT, id="live"),
    pytest.param(lambda: recorded(a_stored_run("stopped", "integrate")), REPO, (), NotResumableError, WORKFLOW_TEXT,
                 id="other-workflow"),
    pytest.param(lambda: recorded(a_stored_run("canceled")), REPO, ("new",), NotResumableError, CANCELED_TEXT,
                 id="canceled-with-differing-verify"),
])
def test_a_refused_resume_reads_no_more_and_writes_nothing(given, folder, commands, error, message):
    w = given()
    before, written = w.run("r1"), events(w)

    with pytest.raises(error) as caught:
        w.resumes().resume("r1", folder, commands=commands)

    assert (str(caught.value), w.run("r1"), events(w), probed(w), w.agent.launches) == (
        message, before, written, [], [],
    )


def test_a_dead_lease_does_not_block_a_resume():
    w = a_task_resume(verify=["old"])
    a_lease_row(w, DEAD)

    payload = resumed(w)

    assert (payload["status"], payload["took_over"]) == (
        "done", {"pid": DEAD_PID, "host": HERE, "heartbeat_at": DEAD.heartbeat_at.isoformat()},
    )


@pytest.mark.parametrize("build, answered", [
    pytest.param(a_task_resume, {"card_id": C, "status": "done"}, id="task"),
    pytest.param(a_milestone_resume, {"done": True, "resumed": True}, id="milestone"),
])
def test_a_task_run_goes_to_the_task_resume_and_a_milestone_run_to_the_milestone_run(build, answered):
    w = build(verify=["old"])
    workflow = stored(w).workflow

    payload = resumed(w)

    run = stored(w)
    assert (
        (run.id, run.workflow, run.status), [(subtask.card_id, subtask.status) for story in run.stories for subtask in story.subtasks],
        {key: payload.get(key) for key in answered},
    ) == ((RUN_ID, workflow, "done"), [(C, "done")], answered)


@pytest.mark.parametrize("build, settings, given, recorded_suite, warnings", [
    pytest.param(a_task_resume, {"verify": ["old"]}, {}, (["old"], False), [], id="task-no-verify"),
    pytest.param(a_milestone_resume, {"verify": ["old"]}, {}, (["old"], False), [], id="milestone-no-verify"),
    pytest.param(a_task_resume, {"verify": ["old"]}, {"commands": ("old",)}, (["old"], False), [],
                 id="task-same-verify"),
    pytest.param(a_milestone_resume, {"verify": ["old"]}, {"commands": ("old",)}, (["old"], False), [],
                 id="milestone-same-verify"),
    pytest.param(a_task_resume, {"verify": ["old"]}, {"commands": ("new",)}, (["new"], False),
                 [KEPT_OLD, REPLACED_OLD], id="task-differs"),
    pytest.param(a_milestone_resume, {"verify": ["old"]}, {"commands": ("new",)}, (["new"], False),
                 [REPLACED_OLD], id="milestone-differs"),
    pytest.param(a_task_resume, {}, {"commands": ("new",)}, (["new"], False),
                 [KEPT_OLD, "verification: replaced in run record: []"], id="task-recorded-none"),
    pytest.param(a_milestone_resume, {}, {"commands": ("new",)}, (["new"], False),
                 ["verification: replaced in run record: []"], id="milestone-recorded-none"),
    pytest.param(a_task_resume, {"verify": ["x"]}, {"commands": ("",)}, ([""], False),
                 [KEPT_OLD, "verification: replaced in run record: ['x']"], id="task-empty-string"),
    pytest.param(a_milestone_resume, {"verify": ["x"]}, {"commands": ("",)}, ([""], False),
                 ["re-applied the mark 'in_progress' on {C}: the board said 'todo'",
                  "verification: replaced in run record: ['x']"], id="milestone-empty-string"),
    pytest.param(a_task_resume, {}, {"allow_no_verification": True}, ([], True), [], id="task-opt-out-widens"),
    pytest.param(a_milestone_resume, {}, {"allow_no_verification": True}, ([], True), [],
                 id="milestone-opt-out-widens"),
    pytest.param(a_task_resume, {"allow_no_verification": True}, {}, ([], True), [], id="task-opt-out-kept"),
    pytest.param(a_milestone_resume, {"allow_no_verification": True}, {}, ([], True), [],
                 id="milestone-opt-out-kept"),
])
def test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them(
    build, settings, given, recorded_suite, warnings,
):
    w = build(**settings)

    payload = resumed(w, **given)

    config = stored(w).config
    assert ((config.verify, config.allow_no_verification), payload["warnings"]) == (
        recorded_suite, [warning.replace("{C}", w.ids["C"]) for warning in warnings],
    )


def test_the_trailing_warnings_follow_a_milestone_report_s_own():
    w = a_milestone_resume(verify=["old"])
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(RUN_ID, ()):
        w.app.ports.runs.outbox.enqueue_comment(run_id=RUN_ID, card_id=M, key="blank", body=" ", now=NOW)

    payload = resumed(w, commands=("new",))

    assert ([warning.startswith("board comment blank ") for warning in payload["warnings"]], payload["warnings"][-1]) == (
        [True, True, False], REPLACED_OLD,
    )


@pytest.mark.parametrize("build, settings, isolation, commands, asked, launcher, warnings", [
    pytest.param(a_task_resume, {"launcher": "bwrap"}, None, (), ["bwrap"], ("bwrap", None), [],
                 id="task-bwrap-re-probed"),
    pytest.param(a_milestone_resume, {"launcher": "unshare"}, None, (), ["unshare"], ("unshare", None), [],
                 id="milestone-unshare-re-probed"),
    pytest.param(a_task_resume, {"launcher": "bwrap"}, "none", (), [], ("direct", None), [],
                 id="task-none-skips-the-probe"),
    pytest.param(a_milestone_resume, {"launcher": "bwrap"}, "none", (), [], ("direct", None), [],
                 id="milestone-none-skips-the-probe"),
    pytest.param(a_task_resume, {"isolation_warning": FALLBACK}, "none", (), [], ("direct", None), [],
                 id="task-none-clears-a-fallback-warning"),
    pytest.param(a_milestone_resume, {"isolation_warning": FALLBACK}, None, ("new",), [], ("direct", FALLBACK),
                 [FALLBACK, "verification: replaced in run record: []"],
                 id="milestone-direct-keeps-its-fallback-warning"),
])
def test_the_isolation_is_decided_before_anything_is_written(build, settings, isolation, commands, asked, launcher, warnings):
    w = build(allow_no_verification=True, **settings)

    payload = resumed(w, commands=commands, isolation=isolation)

    config = stored(w).config
    assert (probed(w), (config.launcher, config.isolation_warning), payload["warnings"]) == (asked, launcher, warnings)


@pytest.mark.parametrize("build", [
    pytest.param(a_task_resume, id="task"),
    pytest.param(a_milestone_resume, id="milestone"),
])
def test_an_isolation_this_host_cannot_start_is_refused_before_anything_is_written(build):
    w = build({"bwrap": 1}, launcher="bwrap")
    before, written, launched = stored(w), events(w), len(w.agent.launches)

    with pytest.raises(IsolationUnavailableError) as caught:
        resumed(w)

    assert (str(caught.value), probed(w), stored(w), events(w), len(w.agent.launches)) == (
        UNAVAILABLE_TEXT, ["bwrap"], before, written, launched,
    )


@pytest.mark.parametrize("build", [
    pytest.param(a_task_resume, id="task"),
    pytest.param(a_milestone_resume, id="milestone"),
])
def test_a_harness_override_replaces_both_recorded_timeouts(build):
    w = build(verify=["old"], harness_timeout=600.0, harness_timeouts={"review": 900.0})

    resumed(w, harness_override=(120.0, {"plan": 300.0}))

    config = stored(w).config
    assert (config.harness_timeout, config.harness_timeouts) == (120.0, {"plan": 300.0})


TASK_TEXT = ", ".join(TASK_PHASES)
UNDISPATCHABLE = (None, {"resolve": 600.0})


@pytest.mark.parametrize("build", [
    pytest.param(a_task_resume, id="task"),
    pytest.param(lambda **settings: a_milestone_resume(story_id=S, **settings), id="story"),
])
def test_a_phase_the_run_cannot_dispatch_is_refused_before_anything_is_probed_or_written(build: Callable[..., Wired]):
    w = build(launcher="bwrap")
    before, written, launched = stored(w), events(w), len(w.agent.launches)

    with pytest.raises(RunFlagError) as caught:
        resumed(w, harness_override=UNDISPATCHABLE)

    assert (caught.value.option, caught.value.message, probed(w), stored(w), events(w), len(w.agent.launches)) == (
        "'--harness-timeout'", f"run {RUN_ID} cannot dispatch phase 'resolve'; its agent phases are: {TASK_TEXT}", [],
        before, written, launched,
    )


def test_a_milestone_run_accepts_a_resolve_timeout():
    w = a_milestone_resume(verify=["old"])

    resumed(w, harness_override=UNDISPATCHABLE)

    config = stored(w).config
    assert (config.harness_timeout, config.harness_timeouts) == (None, {"resolve": 600.0})


@pytest.mark.parametrize("given, error, message", [
    pytest.param(recorded, UnknownRunError, UNKNOWN_TEXT, id="unknown-run"),
    pytest.param(lambda: recorded(a_stored_run("canceled")), NotResumableError, CANCELED_TEXT, id="canceled"),
    pytest.param(lambda: a_live(a_stored_run("stopped")), RunIsLiveError, LIVE_TEXT, id="live"),
])
def test_an_unknown_canceled_or_live_run_is_refused_before_the_override_is_judged(given, error, message):
    w = given()

    with pytest.raises(error) as caught:
        w.resumes().resume("r1", REPO, harness_override=UNDISPATCHABLE)

    assert str(caught.value) == message


def test_a_bare_default_is_never_refused():
    w = a_task_resume(verify=["old"])

    resumed(w, harness_override=(900.0, {}))

    config = stored(w).config
    assert (config.harness_timeout, config.harness_timeouts) == (900.0, {})


@pytest.mark.parametrize("build, drives", [
    pytest.param(a_task_resume, "one card", id="card"),
    pytest.param(lambda **settings: a_milestone_resume(story_id=S, **settings), "one story", id="story"),
])
def test_a_concurrency_for_one_card_or_story_is_refused_before_anything_is_probed(
    build: Callable[..., Wired], drives: str,
):
    w = build(launcher="bwrap")
    before, written, launched = stored(w), events(w), len(w.agent.launches)

    with pytest.raises(RunFlagError) as caught:
        resumed(w, max_concurrent=4)

    assert (caught.value.option, caught.value.message, probed(w), stored(w), events(w), len(w.agent.launches)) == (
        "'--max-concurrent'", f"applies only to a milestone run; run {RUN_ID} drives {drives}", [], before, written,
        launched,
    )


@pytest.mark.parametrize("build, given, bounds", [
    pytest.param(a_task_resume, {"max_limit_wait_hours": 8.0}, (RunConfig().max_concurrent_stories, 8.0), id="task"),
    pytest.param(a_milestone_resume, {"max_concurrent": 4, "max_limit_wait_hours": 8.0}, (4, 8.0), id="milestone"),
])
def test_a_resume_records_the_given_bounds(build, given, bounds):
    w = build(verify=["old"])

    resumed(w, **given)

    config = stored(w).config
    assert (config.max_concurrent_stories, config.max_limit_wait_hours) == bounds


@pytest.mark.parametrize("given, error, message", [
    pytest.param(recorded, UnknownRunError, UNKNOWN_TEXT, id="unknown-run"),
    pytest.param(lambda: a_live(a_stored_run("stopped")), RunIsLiveError, LIVE_TEXT, id="live"),
])
def test_an_unknown_or_live_run_is_refused_before_the_concurrency_is_judged(given, error, message):
    w = given()

    with pytest.raises(error) as caught:
        w.resumes().resume("r1", REPO, max_concurrent=4)

    assert str(caught.value) == message
