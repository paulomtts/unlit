from datetime import timedelta
from functools import partial
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_isolation_probe import FakeIsolationProbe
from tests.fakes.fake_run_records import FakeRunRecords
from tests.modules.runs.application.services.story_rig import (
    A1,
    A2,
    B1,
    MILESTONE_RUN_ID,
    NOW,
    TASK_PHASES,
    TASK_RUN_ID,
    A,
    Rig,
    a_bare_rig,
    a_milestone_resume_rig,
    a_task_resume_rig,
)
from tests.modules.runs.builders import a_milestone_run
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.errors import (
    BoardLockError,
    IsolationUnavailableError,
    NotResumableError,
    RecordsRefusedError,
    RunFlagError,
    RunIsLiveError,
    UnknownRunError,
)
from unlit.modules.runs.domain.models import Run, RunConfig

FOLDER = Path("rel/repo")
LIVE = LeaseHolder(run_id="r1", pid=41, host="h", heartbeat_at=NOW - timedelta(seconds=5))
DEAD = LeaseHolder(run_id=TASK_RUN_ID, pid=7, host="old", heartbeat_at=NOW - timedelta(minutes=10))
REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"
UNKNOWN_TEXT = "run 'r1' is not in the projection for /repo (`unlit runs` lists the ones that are)"
CANCELED_TEXT = "run r1 was canceled; start new work with `unlit run --card`"
CANCELED_MILESTONE_TEXT = "run r1 was canceled; start new work with `unlit run --milestone`"
LIVE_TEXT = "run r1 is still running in pid 41 on h (heartbeat 5s ago); wait for it to exit, or `unlit status r1`"
WORKFLOW_TEXT = "run 'r1' records workflow 'integrate', and `resume` continues only 'task' and 'milestone' runs"
FALLBACK = "isolation unavailable: bwrap not found; running direct"
DETAIL = "bwrap --ro-bind / / true: exit 1"
UNAVAILABLE_TEXT = f"isolation bwrap is unavailable: {DETAIL} — pass --isolation none to run without it"
REPLACED_OLD = "verification: replaced in run record: ['old']"
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")


def a_stored_run(status: str, workflow: str = "task") -> Run:
    return a_milestone_run("r1", status=status, workflow=workflow).model_copy(
        update={"config": RunConfig(launcher="bwrap", verify=["old"])},
    )


def resumed(rig: Rig, probe: FakeIsolationProbe | None = None, **given: Any) -> dict[str, Any]:
    (run_id,) = rig.records.runs
    return rig.resumes(probe).resume(run_id, FOLDER, **given)


@pytest.mark.parametrize("given, commands, error, message", [
    pytest.param({"located": RecordsRefusedError("RepoDirError", REPO_DIR)}, (), RecordsRefusedError,
                 f"RepoDirError: {REPO_DIR}", id="repo-dir"),
    pytest.param({}, (), UnknownRunError, UNKNOWN_TEXT, id="unknown-run"),
    pytest.param({"runs": {"r1": a_stored_run("canceled")}}, (), NotResumableError, CANCELED_TEXT, id="canceled"),
    pytest.param({"runs": {"r1": a_stored_run("cancelled")}}, (), NotResumableError, CANCELED_TEXT, id="cancelled"),
    pytest.param({"runs": {"r1": a_stored_run("canceled", "milestone")}}, (), NotResumableError, CANCELED_MILESTONE_TEXT,
                 id="reset-run"),
    pytest.param({"runs": {"r1": a_stored_run("canceled")}, "leases": [LIVE]}, (), NotResumableError, CANCELED_TEXT,
                 id="canceled-and-live"),
    pytest.param({"runs": {"r1": a_stored_run("stopped")}, "leases": [LIVE]}, (), RunIsLiveError, LIVE_TEXT,
                 id="live"),
    pytest.param({"runs": {"r1": a_stored_run("stopped", "integrate")}}, (), NotResumableError, WORKFLOW_TEXT,
                 id="other-workflow"),
    pytest.param({"runs": {"r1": a_stored_run("canceled")}}, ("new",), NotResumableError, CANCELED_TEXT,
                 id="canceled-with-differing-verify"),
])
def test_a_refused_resume_reads_no_more_and_writes_nothing(given, commands, error, message):
    rig = a_bare_rig()
    rig.records = FakeRunRecords(rig.journal, **given)
    probe = FakeIsolationProbe()

    with pytest.raises(error) as caught:
        rig.resumes(probe).resume("r1", FOLDER, commands=commands)

    assert (str(caught.value), rig.journal, probe.asked) == (message, [], [])


def test_a_dead_lease_does_not_block_a_resume():
    rig = a_task_resume_rig()
    rig.records.displaced = DEAD

    payload = resumed(rig)

    assert (payload["status"], payload["took_over"]) == (
        "done", {"pid": 7, "host": "old", "heartbeat_at": DEAD.heartbeat_at.isoformat()},
    )


@pytest.mark.parametrize("build, started, driven, answered", [
    pytest.param(a_task_resume_rig, (TASK_RUN_ID, "task", "started"), [A1], {"card_id": A1, "status": "done"},
                 id="task"),
    pytest.param(a_milestone_resume_rig, (MILESTONE_RUN_ID, "milestone", "started"), [A1, A2, B1],
                 {"done": True, "resumed": True}, id="milestone"),
])
def test_a_task_run_goes_to_the_task_resume_and_a_milestone_run_to_the_milestone_run(build, started, driven, answered):
    rig = build()

    payload = resumed(rig)

    first = rig.runs()[0]
    assert (
        (first.id, first.workflow, first.status), [entry[1] for entry in rig.driven()],
        {key: payload.get(key) for key in answered},
    ) == (started, driven, answered)


@pytest.mark.parametrize("build, settings, given, recorded, warnings", [
    pytest.param(a_task_resume_rig, {"verify": ["old"]}, {}, (["old"], False), [], id="task-no-verify"),
    pytest.param(a_milestone_resume_rig, {"verify": ["old"]}, {}, (["old"], False), [], id="milestone-no-verify"),
    pytest.param(a_task_resume_rig, {"verify": ["old"]}, {"commands": ("old",)}, (["old"], False), [],
                 id="task-same-verify"),
    pytest.param(a_milestone_resume_rig, {"verify": ["old"]}, {"commands": ("old",)}, (["old"], False), [],
                 id="milestone-same-verify"),
    pytest.param(a_task_resume_rig, {"verify": ["old"]}, {"commands": ("new",)}, (["new"], False), [REPLACED_OLD],
                 id="task-differs"),
    pytest.param(a_milestone_resume_rig, {"verify": ["old"]}, {"commands": ("new",)}, (["new"], False),
                 [REPLACED_OLD], id="milestone-differs"),
    pytest.param(a_task_resume_rig, {}, {"commands": ("new",)}, (["new"], False),
                 ["verification: replaced in run record: []"], id="task-recorded-none"),
    pytest.param(a_milestone_resume_rig, {}, {"commands": ("new",)}, (["new"], False),
                 ["verification: replaced in run record: []"], id="milestone-recorded-none"),
    pytest.param(a_task_resume_rig, {"verify": ["x"]}, {"commands": ("",)}, ([""], False),
                 ["verification: replaced in run record: ['x']"], id="task-empty-string"),
    pytest.param(a_milestone_resume_rig, {"verify": ["x"]}, {"commands": ("",)}, ([""], False),
                 ["verification: replaced in run record: ['x']"], id="milestone-empty-string"),
    pytest.param(a_task_resume_rig, {}, {"allow_no_verification": True}, ([], True), [], id="task-opt-out-widens"),
    pytest.param(a_milestone_resume_rig, {}, {"allow_no_verification": True}, ([], True), [],
                 id="milestone-opt-out-widens"),
    pytest.param(a_task_resume_rig, {"allow_no_verification": True}, {}, ([], True), [], id="task-opt-out-kept"),
    pytest.param(a_milestone_resume_rig, {"allow_no_verification": True}, {}, ([], True), [],
                 id="milestone-opt-out-kept"),
])
def test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them(build, settings, given, recorded, warnings):
    rig = build(**settings)

    payload = resumed(rig, **given)

    first = rig.runs()[0]
    assert ((first.config.verify, first.config.allow_no_verification), payload["warnings"]) == (recorded, warnings)


def test_the_trailing_warnings_follow_a_milestone_report_s_own():
    rig = a_milestone_resume_rig(verify=["old"])
    rig.board.lock_error = LOCK_BUSY

    payload = resumed(rig, commands=("new",))

    assert ([warning.startswith("board comment ") for warning in payload["warnings"]], payload["warnings"][-1]) == (
        [True, True, True, True, False], REPLACED_OLD,
    )


@pytest.mark.parametrize("build, settings, isolation, commands, asked, launcher, warnings", [
    pytest.param(a_task_resume_rig, {"launcher": "bwrap"}, None, (), ["bwrap"], ("bwrap", None), [],
                 id="task-bwrap-re-probed"),
    pytest.param(a_milestone_resume_rig, {"launcher": "unshare"}, None, (), ["unshare"], ("unshare", None), [],
                 id="milestone-unshare-re-probed"),
    pytest.param(a_task_resume_rig, {"launcher": "bwrap"}, "none", (), [], ("direct", None), [],
                 id="task-none-skips-the-probe"),
    pytest.param(a_milestone_resume_rig, {"launcher": "bwrap"}, "none", (), [], ("direct", None), [],
                 id="milestone-none-skips-the-probe"),
    pytest.param(a_task_resume_rig, {"isolation_warning": FALLBACK}, "none", (), [], ("direct", None), [],
                 id="task-none-clears-a-fallback-warning"),
    pytest.param(a_milestone_resume_rig, {"isolation_warning": FALLBACK}, None, ("new",), [], ("direct", FALLBACK),
                 [FALLBACK, "verification: replaced in run record: []"],
                 id="milestone-direct-keeps-its-fallback-warning"),
])
def test_the_isolation_is_decided_before_anything_is_written(build, settings, isolation, commands, asked, launcher, warnings):
    rig = build(**settings)
    probe = FakeIsolationProbe()

    payload = resumed(rig, probe, commands=commands, isolation=isolation)

    first = rig.runs()[0]
    assert (probe.asked, (first.config.launcher, first.config.isolation_warning), payload["warnings"]) == (
        asked, launcher, warnings,
    )


@pytest.mark.parametrize("build", [
    pytest.param(a_task_resume_rig, id="task"),
    pytest.param(a_milestone_resume_rig, id="milestone"),
])
def test_an_isolation_this_host_cannot_start_is_refused_before_anything_is_written(build):
    rig = build(launcher="bwrap")
    probe = FakeIsolationProbe({"bwrap": IsolationUnavailableError("bwrap", DETAIL)})

    with pytest.raises(IsolationUnavailableError) as caught:
        resumed(rig, probe)

    assert (str(caught.value), probe.asked, rig.journal) == (UNAVAILABLE_TEXT, ["bwrap"], [])


@pytest.mark.parametrize("build", [
    pytest.param(a_task_resume_rig, id="task"),
    pytest.param(a_milestone_resume_rig, id="milestone"),
])
def test_a_harness_override_replaces_both_recorded_timeouts(build):
    rig = build(harness_timeout=600.0, harness_timeouts={"review": 900.0})

    resumed(rig, harness_override=(120.0, {"plan": 300.0}))

    first = rig.runs()[0]
    assert (first.config.harness_timeout, first.config.harness_timeouts) == (120.0, {"plan": 300.0})


TASK_TEXT = ", ".join(TASK_PHASES)
UNDISPATCHABLE = (None, {"resolve": 600.0})


@pytest.mark.parametrize("build, run_id", [
    pytest.param(a_task_resume_rig, TASK_RUN_ID, id="task"),
    pytest.param(partial(a_milestone_resume_rig, story_id=A), MILESTONE_RUN_ID, id="story"),
])
def test_a_phase_the_run_cannot_dispatch_is_refused_before_anything_is_probed_or_written(build, run_id):
    rig = build(launcher="bwrap")
    probe = FakeIsolationProbe()

    with pytest.raises(RunFlagError) as caught:
        resumed(rig, probe, harness_override=UNDISPATCHABLE)

    assert (caught.value.option, caught.value.message, probe.asked, rig.journal) == (
        "'--harness-timeout'", f"run {run_id} cannot dispatch phase 'resolve'; its agent phases are: {TASK_TEXT}", [], [],
    )


def test_a_milestone_run_accepts_a_resolve_timeout():
    rig = a_milestone_resume_rig()

    resumed(rig, harness_override=UNDISPATCHABLE)

    first = rig.runs()[0]
    assert (first.config.harness_timeout, first.config.harness_timeouts) == (None, {"resolve": 600.0})


@pytest.mark.parametrize("given, error, message", [
    pytest.param({}, UnknownRunError, UNKNOWN_TEXT, id="unknown-run"),
    pytest.param({"runs": {"r1": a_stored_run("canceled")}}, NotResumableError, CANCELED_TEXT, id="canceled"),
    pytest.param({"runs": {"r1": a_stored_run("stopped")}, "leases": [LIVE]}, RunIsLiveError, LIVE_TEXT, id="live"),
])
def test_an_unknown_canceled_or_live_run_is_refused_before_the_override_is_judged(given, error, message):
    rig = a_bare_rig()
    rig.records = FakeRunRecords(rig.journal, **given)

    with pytest.raises(error) as caught:
        rig.resumes().resume("r1", FOLDER, harness_override=UNDISPATCHABLE)

    assert str(caught.value) == message


def test_a_bare_default_is_never_refused():
    rig = a_task_resume_rig()

    resumed(rig, harness_override=(900.0, {}))

    assert (rig.runs()[0].config.harness_timeout, rig.runs()[0].config.harness_timeouts) == (900.0, {})
