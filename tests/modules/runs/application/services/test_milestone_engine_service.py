import asyncio
import contextlib
import os
import threading
from collections.abc import Callable, Mapping, Sequence
from contextlib import nullcontext
from dataclasses import replace
from datetime import timedelta
from functools import partial
from typing import Any, Literal

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import DATA, HERE, REPO, fresh_sandbox
from tests.fakes.edges import NOW as SANDBOX_NOW
from tests.fakes.fake_clock import FakeClock
from tests.fakes.scripted_agent import Answers, Garbles, Play
from tests.modules.runs.application.services.board_seeds import MILESTONE, seed_story
from tests.modules.runs.application.services.milestone_program import (
    BLOCKED,
    BLOCKED_DETAIL,
    BOTH_WRITE,
    CHECK,
    EARLIER_RUN,
    GREEN_SUITE,
    HANG_GUARD,
    INTEGRATED_BRANCH,
    INTEGRATED_WORKTREE,
    NO_FINDINGS,
    PREFIX,
    RED_SUITE,
    Call,
    DoneClock,
    Held,
    OnceClock,
    Steering,
    a_board,
    a_leftover_comment,
    a_story,
    blocked_at_the_review,
    board_lock,
    board_lock_refused,
    branch,
    data_files,
    ended,
    finished,
    integrated,
    launched,
    lease_rows,
    merged_into_the_integration,
    misreported,
    playing,
    posted,
    refused,
    run_id,
    run_rows,
    stored,
    suites,
    tokens,
    two_stories,
    verifying,
    written,
)
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    B1,
    DIGESTS,
    EDITS,
    MILESTONE_RUN_ID,
    NO_LONGER_RESOLVES,
    NOW,
    PROBLEMS,
    ROOT,
    RUN_ID,
    TASK_DIGEST,
    TOKEN,
    A,
    AskedDigests,
    B,
    a_milestone_rig,
    a_recorded_milestone_run,
    a_rig,
    checked_task_digest,
    edited_task_digest,
    post,
    refusing_edits,
    repair_digest,
    run_end,
)
from tests.modules.runs.application.wired import Wired, a_lease_row, events, git
from tests.modules.runs.builders import a_checkpoint, a_plan_id, an_attempt
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.application.logic.comments import (
    compose_canceled,
    compose_escalated,
    compose_run_end,
)
from unlit.modules.runs.application.logic.milestone_integration import (
    final_verification_failure,
    integrate_resolver_detail,
)
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.application.services.milestone_engine_service import IntegrationFactory, SuperviseFactory
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.errors import (
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    InvalidWorkflowError,
    LeaseHeldError,
    NotResumableError,
    RunIsLiveError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import CheckConfig, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW, RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict, WalkEnd

OTHER_RUN = "20260930T075900Z-0000beef"
BEAT = NOW - timedelta(seconds=12.9)
RELAUNCH = f"unlit run --story {A} --branch-prefix {PREFIX} --base-branch main"
ESCALATED = SubtaskDrive("escalated", "review", "gave up")
STOPPED_AT_IMPLEMENT = SubtaskDrive("stopped", before_phase="implement")
CANCELED = {
    "canceled": True,
    "run_id": RUN_ID,
    "stopped": [{"story": A, "subtask": A1, "before_phase": "implement"}],
    "completed": [],
    "pending": [],
    "warnings": [],
}
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
TURNS = 20
C = a_plan_id(3)
DEAD_LEASE = LeaseHolder(run_id=MILESTONE_RUN_ID, pid=4141, host="old-box", heartbeat_at=NOW - timedelta(minutes=5))
TOOK_OVER = {"pid": 4141, "host": "old-box", "heartbeat_at": (NOW - timedelta(minutes=5)).isoformat()}
ORPHAN = an_attempt(1, "started")
INTERRUPTED_A1 = SubtaskRun(
    card_id=A1, branch=A1_BRANCH, base_branch="main", status="escalated", worktree_path=worktree_for(ROOT, A1_BRANCH),
    phases=[PhaseRun(name="review", kind="agent", status="started", attempts=[ORPHAN])],
)
INTERRUPTED_A = StoryRun(card_id=A, title="Story 1", level=0, status="escalated", subtasks=[INTERRUPTED_A1])
TURN_A1 = a_checkpoint(A1, 4, "turn", phase="review", digest=TASK_DIGEST, run_id=MILESTONE_RUN_ID)


class CountingSlots(asyncio.Semaphore):
    def __init__(self) -> None:
        super().__init__(1)
        self.acquired = 0

    async def acquire(self) -> Literal[True]:
        self.acquired += 1
        return await super().acquire()


def requesting(command: Command, answer: SubtaskDrive) -> Callable[[StopSignal], SubtaskDrive]:
    def drive(stop: StopSignal) -> SubtaskDrive:
        stop.request(command)
        return answer

    return drive


def a_capped_milestone_run(cap: int | None, stories: Sequence[StoryRun] = ()) -> Run:
    run = a_recorded_milestone_run(stories)
    check = None if cap is None else CheckConfig(commands=["c"], max_fixes=cap)
    return run.model_copy(update={"config": run.config.model_copy(update={"check": check})})


def of_a(w: Wired, **overrides: Any) -> MilestonePreflight:
    """The preflight of a fresh run of the story `A`, its arguments updated with `overrides`."""
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, **overrides}
    return w.preflights().preflight(w.ids["A"], **given)


def of_m(w: Wired, **overrides: Any) -> MilestonePreflight:
    """The preflight of a fresh run of `M`, its arguments updated with `overrides`."""
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, **overrides}
    return w.milestone_preflights().preflight(w.ids["M"], **given)


def drive(
    w: Wired, pre: MilestonePreflight, supervisors: SuperviseFactory | None = None,
    integrations: IntegrationFactory | None = None, **given: Any,
) -> dict[str, Any]:
    """The report of the run `pre`, recorded and driven by one engine of `w`, built with `supervisors` and `integrations`,
    with the suite `true` and `given`."""
    engine = w.engine(supervisors, integrations=integrations)

    async def whole() -> dict[str, Any]:
        with engine.recorded(pre) as recorded:
            return await engine.run(pre, recorded, **{"commands": ["true"], **given})

    return asyncio.run(whole())


def a_stale_story() -> Wired:
    """`a_board` of `A`, still `todo` with its subtasks `a1` and `a2` `done`."""
    return a_board(a_story("A", "a1", "a2", done=["a1", "a2"]))


def accepting(w: Wired) -> list[int]:
    """Whether each lease the store holds now takes control requests, `1` or `0`."""
    return [taking for _run, _token, taking in lease_rows(w)]


def queued(w: Wired) -> list[str]:
    """The key of each comment the store ever queued."""
    with w.app.run_store.connect() as connection:
        return [row["key"] for row in connection.execute("SELECT key FROM board_comments").fetchall()]


def recorded_rows(w: Wired) -> list[tuple[str | None, str]]:
    """The card, `None` for the run's own row, and the status of each run, story and subtask row the store took, oldest
    first."""
    return [(row.get("card_id"), row["status"]) for row in written(w, "run_upsert", "story_upsert", "subtask_upsert")]


class CommentClock(FakeClock):
    """A clock at `SANDBOX_NOW` that calls `call` once for each comment `unlit` puts on the board of `w`, at its first reading after
    the comment is there."""

    def __init__(self, w: Wired, call: Call) -> None:
        super().__init__(SANDBOX_NOW)
        self.w = w
        self.call = call
        self.seen = len(posted(w))

    def now(self) -> Any:
        if len(posted(self.w)) > self.seen:
            self.seen += 1
            self.call()
        return super().now()


def asked_during(w: Wired, title: str, phase: str, command: Command, **plays: Sequence[Play]) -> Steering:
    """`command` is asked of the run's own stop while the agent of `phase` works for `title`, the agent playing `plays`."""
    steer = Steering(w)
    playing(w, plays, {(title, phase): lambda: steer.stop.request(command)})
    return steer


def test_recorded_holds_the_lease_then_records_the_run_started_and_the_plan_pending():
    w = two_stories()
    pre = of_a(w)

    with w.engine().recorded(pre) as recorded:
        rows, leases, kinds = recorded_rows(w), lease_rows(w), [kind for _run, kind in events(w)]
        [taken] = written(w, "lease_acquired")

    story_row = StoryRun(card_id=w.ids["A"], title="A", level=0, status="pending", tip_branch=branch(w, "a2"))
    a1_row, a2_row = (
        SubtaskRun(
            card_id=w.ids[title], branch=branch(w, title), base_branch=base_branch, status="pending",
            worktree_path=worktree_for(REPO, branch(w, title)),
        )
        for title, base_branch in (("a1", "main"), ("a2", branch(w, "a1")))
    )
    assert (kinds, leases, taken["claims"]) == (
        ["lease_acquired", "run_upsert", "story_upsert", "subtask_upsert", "subtask_upsert"],
        [(pre.run_id, recorded.token, 1)], list(pre.keys),
    )
    assert rows == [(None, "started"), *((w.ids[title], "pending") for title in ("A", "a1", "a2"))]
    assert (recorded.run_id, recorded.token, recorded.rows, recorded.checkpoints) == (
        pre.run_id, taken["token"], {w.ids["A"]: (story_row, {w.ids["a1"]: a1_row, w.ids["a2"]: a2_row})}, None,
    )
    assert stored(w, pre.run_id) == pre.run_record.model_copy(
        update={"stories": [story_row.model_copy(update={"subtasks": [a1_row, a2_row]})]},
    )
    assert (w.agent.launches, queued(w), lease_rows(w)) == ([], [], [])


def test_a_fresh_run_takes_over_nothing_and_reports_no_resume_even_over_a_displaced_lease():
    w = two_stories()
    pre = of_m(w)
    dead = LeaseHolder(run_id=pre.run_id, pid=os.getpid(), host="old-box", heartbeat_at=SANDBOX_NOW - timedelta(minutes=5))
    with w.app.ports.runs.records.hold(EARLIER_RUN, ()):
        pass
    a_lease_row(w, dead)
    engine = w.engine()

    async def whole() -> tuple[object, object, dict]:
        with engine.recorded(pre) as recorded:
            displaced = w.app.ports.runs.records.took_over(recorded.token)
            return displaced, recorded.took_over, await engine.run(pre, recorded, commands=["true"])

    displaced, took_over, report = asyncio.run(whole())

    assert (displaced, took_over, report["done"], list(report)) == (
        dead, None, True, ["done", "run_id", "levels", "completed", "tips", "warnings", "integrated"],
    )


def its_own_lease(pre: MilestonePreflight) -> tuple[str, Sequence[str]]:
    return pre.run_id, ()


def a_claim_of_the_milestone(pre: MilestonePreflight) -> tuple[str, Sequence[str]]:
    return EARLIER_RUN, [f"card:{pre.milestone_card.id}"]


@pytest.mark.parametrize("held, error, cause, message", [
    pytest.param(its_own_lease, RunIsLiveError, LeaseHeldError,
                 "run {run} is still running in pid {pid} on {host} (heartbeat 12s ago); wait for it to exit, or"
                 " `unlit status {run}`",
                 id="lease-held"),
    pytest.param(a_claim_of_the_milestone, ClaimedError, ClaimHeldError,
                 "card {milestone} is being driven by run {run} (pid {pid} on {host}, heartbeat 12s ago); wait for"
                 " it, or `unlit pause {run}`",
                 id="claim-taken"),
])
def test_recorded_refuses_on_entry_with_nothing_written(held, error, cause, message):
    w = two_stories()
    pre = of_a(w)
    run, claims = held(pre)

    with w.app.ports.runs.records.hold(run, claims) as token:
        w.fakes.clock.advance(12.9)
        with pytest.raises(error) as raised, w.engine().recorded(pre):
            pytest.fail("the hold was taken")
        leases = lease_rows(w)

    assert (str(raised.value), type(raised.value.__cause__)) == (
        message.format(run=run, pid=os.getpid(), host=HERE, milestone=w.ids["M"]), cause,
    )
    assert (leases, recorded_rows(w), w.run(pre.run_id), w.agent.launches, queued(w)) == ([(run, token, 1)], [], None, [], [])


@pytest.mark.parametrize("raised", [
    pytest.param(RuntimeError("the block failed"), id="runtime-error"),
    pytest.param(KeyboardInterrupt(), id="keyboard-interrupt"),
])
def test_an_exception_inside_recorded_propagates_and_releases_the_hold(raised):
    w = two_stories()
    pre = of_a(w)

    held: list[int] = []

    def block() -> None:
        held.extend(accepting(w))
        raise raised

    with pytest.raises(type(raised)) as caught, w.engine().recorded(pre):
        block()

    assert (caught.value, held, lease_rows(w), run_rows(w)) == (raised, [1], [], ["started"])


def test_a_clean_run_flushes_rerolls_and_drives_before_it_records_and_comments():
    w = a_stale_story()
    a_leftover_comment(w)
    pre = of_a(w)
    seen: list[tuple] = []

    def look() -> None:
        seen.append((w.statuses()["A"], len(w.posts()["M"]), accepting(w), run_rows(w)))

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        look()
        return w.supervisors(run, poster)

    w.fakes.clock = CommentClock(w, look)
    drive(w, pre, supervisors)

    assert seen == [
        ("todo", 1, [1], ["started"]), ("done", 1, [1], ["started"]), ("done", 2, [0], ["started", "done"]),
    ]
    assert lease_rows(w) == []


def done_comment(w: Wired, title: str, run: str) -> tuple[str, str]:
    """The card and the body of the done comment `run` leaves on the subtask `title`, read off its branch's documents and
    commits."""
    slug = branch(w, title).removeprefix(f"{PREFIX}/task-")
    plan_hash = git(REPO, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", branch(w, title)).strip()
    return w.ids[title], "\n".join([
        f"unlit · done · run {run}", f"branch: {branch(w, title)}", "commits: 2", f"Plan-Hash: {plan_hash}",
        f"spec: docs/superpowers/specs/{slug}.md", f"plan: docs/superpowers/plans/{slug}.md", "verified: `true`",
        "review findings fixed: 0", f"unlit-key: {run}/{w.ids[title]}/done",
    ])


def cancel_comment(w: Wired, run: str, on: str | None = None) -> tuple[str, str]:
    """The card and the body of the cancel comment `run`, a run of the story `A`, leaves on `a1` parked before
    `mark_validated`, its branch `on` (the branch of `a1` when none is given)."""
    return w.ids["a1"], compose_canceled(
        run_id=run, card_id=w.ids["a1"], before_phase="mark_validated", branch=on or branch(w, "a1"),
        relaunch=f"unlit run --story {w.ids['A']} --branch-prefix {PREFIX} --base-branch main",
    ).body


def escalation_comment(w: Wired, run: str) -> tuple[str, str]:
    """The card and the body of the comment `run` leaves on `a1`, whose review left a blocker."""
    [token] = tokens(w)
    return w.ids["a1"], compose_escalated(
        run_id=run, card_id=w.ids["a1"], token=token, failed_phase="review", detail=BLOCKED_DETAIL, reason="b1",
    ).body


def parked_row(w: Wired) -> dict[str, Any]:
    return {"story": w.ids["A"], "subtask": w.ids["a1"], "before_phase": "mark_validated"}


def escalated_row(w: Wired) -> dict[str, Any]:
    return {
        "level": 0, "story": w.ids["A"], "subtask": w.ids["a1"], "failed_phase": "review", "detail": BLOCKED_DETAIL,
    }


def a_canceled_report(w: Wired, run: str) -> dict[str, Any]:
    return {
        "canceled": True, "run_id": run, "stopped": [parked_row(w)], "completed": [], "pending": [], "warnings": [],
    }


def a_paused_report(w: Wired, run: str) -> dict[str, Any]:
    return {
        "paused": True, "run_id": run, "stopped": [parked_row(w)], "completed": [], "pending": [], "warnings": [],
        "resume": f"unlit resume {run}",
    }


def an_escalated_report(w: Wired, run: str) -> dict[str, Any]:
    return {"escalated": True, "run_id": run, **escalated_row(w), "warnings": []}


def an_escalated_report_under_a_pause(w: Wired, run: str) -> dict[str, Any]:
    return {**an_escalated_report(w, run), "control": "pause"}


def a_canceled_report_with_an_escalation(w: Wired, run: str) -> dict[str, Any]:
    return {
        "canceled": True, "run_id": run, "stopped": [], "completed": [], "pending": [], "warnings": [],
        "escalations": [escalated_row(w)],
    }


def a_clean_report(w: Wired, run: str) -> dict[str, Any]:
    return {
        "done": True, "run_id": run, "levels": [{"level": 0, "stories": [w.ids["A"]]}],
        "completed": [w.ids["a1"], w.ids["a2"]], "tips": [{"story": w.ids["A"], "tip": branch(w, "a2")}], "warnings": [],
    }


def both_done(w: Wired, run: str) -> list[tuple[str, str]]:
    return [done_comment(w, "a1", run), done_comment(w, "a2", run)]


@pytest.mark.parametrize("steer, status, report, comments", [
    pytest.param(lambda w: asked_during(w, "a1", "validate_plan", "cancel"), "canceled", a_canceled_report,
                 lambda w, run: [cancel_comment(w, run)], id="canceled"),
    pytest.param(lambda w: asked_during(w, "a1", "validate_plan", "pause"), "stopped", a_paused_report,
                 lambda w, run: [], id="paused"),
    pytest.param(blocked_at_the_review, "escalated", an_escalated_report,
                 lambda w, run: [escalation_comment(w, run)], id="escalated"),
    pytest.param(lambda w: asked_during(w, "a1", "review", "pause", review=[BLOCKED]), "escalated",
                 an_escalated_report_under_a_pause, lambda w, run: [escalation_comment(w, run)],
                 id="escalated-under-pause"),
    pytest.param(lambda w: asked_during(w, "a1", "review", "cancel", review=[BLOCKED]), "canceled",
                 a_canceled_report_with_an_escalation, lambda w, run: [escalation_comment(w, run)],
                 id="cancel-with-an-escalated-lane"),
    pytest.param(Steering, "done", a_clean_report, both_done, id="clean"),
])
def test_a_story_run_ends(steer, status, report, comments):
    w = two_stories()
    pre = of_a(w)

    answer = drive(w, pre, steer(w).supervisors)

    assert (list(answer.items()), run_rows(w)) == (list(report(w, pre.run_id).items()), ["started", status])
    assert posted(w) == [*comments(w, pre.run_id), (w.ids["M"], ended(w, answer, total=2, story="A"))]


def test_the_cancel_comment_names_the_branch_of_the_recorded_row():
    w = two_stories()
    engine = w.engine(asked_during(w, "a1", "validate_plan", "cancel").supervisors)
    pre = of_a(w)
    story = w.ids["A"]

    async def moved() -> None:
        with engine.recorded(pre) as recorded:
            story_row, subtask_rows = recorded.rows[story]
            a1_row = subtask_rows[w.ids["a1"]].model_copy(update={"branch": "m3/elsewhere"})
            elsewhere = {**subtask_rows, w.ids["a1"]: a1_row}
            await engine.run(pre, replace(recorded, rows={story: (story_row, elsewhere)}), commands=["true"])

    asyncio.run(moved())

    assert posted(w)[0] == cancel_comment(w, pre.run_id, "m3/elsewhere")


def test_a_stale_story_is_rerolled_and_its_warning_reported():
    w = a_stale_story()
    pre = of_a(w)
    stale = w.statuses()["A"]
    anchor = w.ids["a2"]
    with contextlib.chdir(REPO):
        deleted = CliRunner().invoke(w.app.cli, ["delete", anchor], obj=w.app)
    assert deleted.exit_code == 0, deleted.output

    report = drive(w, pre)

    assert (stale, report["done"], report["warnings"], run_rows(w)) == (
        "todo", True,
        [f"could not re-roll stale story {w.ids['A']} through subtask {anchor}: no card, issue, or document with id {anchor}"],
        ["started", "done"],
    )


def test_a_start_flush_the_board_refuses_is_a_warning_and_the_run_goes_on():
    w = two_stories()
    a_leftover_comment(w)
    pre = of_a(w)
    board_lock_refused(w)
    expected = refused("k1", w.ids["M"])
    playing(w, calls={("a1", "explore"): lambda: board_lock().rmdir()})

    report = drive(w, pre)

    assert (report["warnings"], report["completed"], run_rows(w)) == (
        [expected], [w.ids["a1"], w.ids["a2"]], ["started", "done"],
    )
    assert posted(w) == [
        *both_done(w, pre.run_id), (w.ids["M"], "leftover"),
        (w.ids["M"], ended(w, report, total=2, token=tokens(w)[-1], story="A")),
    ]


def run_end_key(w: Wired, run: str) -> str:
    """The key of the run-end comment of `run`, the only run that took a lease since the one of `EARLIER_RUN`, if any."""
    return f"{run}/{w.ids['M']}/run-end:{tokens(w)[-1]}"


def test_a_refused_run_end_comment_is_one_more_warning():
    w = two_stories()
    pre = of_a(w)
    w.fakes.clock = OnceClock(lambda: run_rows(w)[-1:] == ["done"], partial(board_lock_refused, w))

    report = drive(w, pre)

    expected = {**a_clean_report(w, pre.run_id), "warnings": [refused(run_end_key(w, pre.run_id), w.ids["M"])]}
    assert (list(report.items()), run_rows(w), posted(w)) == (
        list(expected.items()), ["started", "done"], both_done(w, pre.run_id),
    )


def test_the_warnings_are_one_list_start_flush_lanes_then_comments():
    w = a_board(a_story("A", "a1"))
    a_leftover_comment(w)
    pre = of_a(w)
    board_lock_refused(w)
    playing(w, {"review": [Answers({"plan_hash": "aaaaaaaa"})]}, {("a1", "explore"): lambda: board_lock().rmdir()})
    w.fakes.clock = DoneClock(w, "a1", partial(board_lock_refused, w))

    report = drive(w, pre)

    assert report["warnings"] == [
        refused("k1", w.ids["M"]), misreported(w, "a1", "aaaaaaaa"),
        refused(f"{pre.run_id}/{w.ids['a1']}/done", w.ids["a1"]), refused("k1", w.ids["M"], attempt=2),
        refused(run_end_key(w, pre.run_id), w.ids["M"]),
    ]


@pytest.mark.parametrize("where, raised", [
    pytest.param("factory", RuntimeError("no launcher"), id="the-supervisor-factory-raises"),
    pytest.param("lane", KeyboardInterrupt(), id="a-lanes-keyboard-interrupt"),
    pytest.param("lane", Killed(), id="a-lanes-plain-base-exception"),
])
def test_the_lanes_raising_leaves_no_final_row_and_no_comment(where, raised):
    w = two_stories()
    pre = of_a(w)

    def raising(*_: object) -> Any:
        raise raised

    playing(w, calls={("a1", "explore"): raising})

    with pytest.raises(type(raised)) as caught:
        drive(w, pre, raising if where == "factory" else None)

    assert (caught.value, run_rows(w), queued(w), posted(w), lease_rows(w)) == (raised, ["started"], [], [], [])
    assert stored(w, pre.run_id).stories[0].status == ("pending" if where == "factory" else "started")


def test_slots_given_are_the_supervisors_slots():
    w = two_stories()
    slots = CountingSlots()

    report = drive(w, of_a(w), slots=slots)

    assert (slots.acquired, report["completed"]) == (1, [w.ids["a1"], w.ids["a2"]])


@pytest.mark.parametrize("missing", ["task", "integrate"])
def test_construction_refuses_digests_missing_a_workflow(missing):
    w = two_stories()
    real = w.app.ports.runs.steps.workflow_digests
    before = data_files()

    with pytest.raises(ValueError, match="no digest given for workflow") as caught:
        w.engine(workflow_digests=lambda cap, edits: {
            name: digest for name, digest in real(cap, edits).items() if name != missing
        })

    assert (str(caught.value), data_files(), w.agent.launches) == (f"no digest given for workflow {missing!r}", before, [])


def test_a_clean_milestone_run_drives_closes_the_window_integrates_then_records_done_and_releases_last(monkeypatch):
    w = two_stories()
    pre = of_m(w)
    seen: list[tuple] = []
    pending: list[tuple] = []

    def look(what: str) -> None:
        seen.append((what, len(posted(w)), accepting(w), run_rows(w)))

    def started(title: str) -> None:
        look(title)
        if title == "a1":
            pending.extend(recorded_rows(w))

    def git_run(argv: Sequence[str], *args: Any, **given: Any) -> Any:
        if "merge" in argv and "--no-ff" in argv:
            look("merge")
        return real_run(argv, *args, **given)

    real_run = w.fakes.git.run
    monkeypatch.setattr(w.fakes.git, "run", git_run)
    playing(w, calls={(title, "explore"): partial(started, title) for title in ("a1", "a2", "b1")})
    w.fakes.clock = CommentClock(w, partial(look, "comment"))

    report = drive(w, pre)

    assert list(report.items()) == [
        ("done", True),
        ("run_id", pre.run_id),
        ("levels", [{"level": 0, "stories": [w.ids["A"], w.ids["B"]]}]),
        ("completed", [w.ids["a1"], w.ids["a2"], w.ids["b1"]]),
        ("tips", [{"story": w.ids["A"], "tip": branch(w, "a2")}, {"story": w.ids["B"], "tip": branch(w, "b1")}]),
        ("warnings", []),
        ("integrated", integrated(w, resolved=["B"])),
    ]
    assert seen == [
        ("a1", 0, [1], ["started"]), ("comment", 1, [1], ["started"]),
        ("a2", 1, [1], ["started"]), ("comment", 2, [1], ["started"]),
        ("b1", 2, [1], ["started"]), ("comment", 3, [1], ["started"]),
        ("merge", 3, [0], ["started"]), ("merge", 3, [0], ["started"]),
        ("comment", 4, [0], ["started", "done"]),
    ]
    latest = {card: status for card, status in pending if card is not None}
    assert latest == {
        w.ids[title]: status
        for title, status in (("A", "started"), ("a1", "started"), ("a2", "pending"), ("B", "pending"), ("b1", "pending"))
    }
    assert recorded_rows(w)[-2:] == [("integrate", "done"), (None, "done")]
    assert (suites(w)[-1], lease_rows(w)) == (str(INTEGRATED_WORKTREE), [])


def test_a_milestone_run_with_nothing_left_still_integrates_once():
    w = a_board(a_story("A", "a1", "a2", done=["A", "a1", "a2"]))
    finished(w, "a2")

    report = drive(w, of_m(w))

    assert (
        report["levels"], report["completed"], report["integrated"]["merged"], launched(w),
        merged_into_the_integration(w), suites(w), run_rows(w),
    ) == ([], [], [w.ids["A"]], [], [branch(w, "a2")], [str(INTEGRATED_WORKTREE)], ["started", "done"])


def test_the_engine_hands_the_runs_checker_to_integrate():
    ran: dict[str, list[tuple[str, ...]]] = {}
    for kind, checks in (("checked", CHECK), ("unchecked", None)):
        fresh_sandbox()
        w = a_board(a_story("A", "a1"))
        w.fakes.commands.answers = [NO_FINDINGS]
        assert drive(w, of_m(w, checks=checks))["done"] is True
        ran[kind] = [tuple(argv) for argv, cwd, _ in w.fakes.commands.calls if cwd == str(INTEGRATED_WORKTREE)]

    assert ran == {"checked": [("uv", "run", "pytest", "-q"), ("true",)], "unchecked": [("true",)]}


def an_unresolved_conflict(w: Wired, run: str) -> str:
    """The resolver of the merge of `b1` writes no valid result, twice; the detail `run` gives."""
    playing(w, {"resolve": [Garbles("not json")]})
    result = DATA / "unlit" / "runs" / run / w.ids["B"] / "resolve.2" / "result.json"
    return integrate_resolver_detail(
        branch(w, "b1"), INTEGRATED_BRANCH, INTEGRATED_WORKTREE,
        WalkEnd("escalated", "resolve", f"{result} is not valid JSON: Expecting value: line 1 column 1 (char 0)"),
    )


def a_red_final_verification(w: Wired, run: str) -> str:
    """The suite fails in its fifth run, the last one of a clean run of `two_stories`; the detail `run` gives."""
    verifying(w, *[GREEN_SUITE] * 4, RED_SUITE)
    detail = final_verification_failure(
        INTEGRATED_WORKTREE, SuiteVerdict("failed", "verification failed: true — exit 1 — 1 failed"),
    )
    assert detail is not None
    return detail


@pytest.mark.parametrize("arrange, story, files", [
    pytest.param(an_unresolved_conflict, "B", [BOTH_WRITE], id="conflict"),
    pytest.param(a_red_final_verification, None, [], id="final-verification"),
])
def test_an_integrate_escalation_records_escalated_and_reports_its_payload(arrange, story, files):
    w = two_stories()
    pre = of_m(w)
    detail = arrange(w, pre.run_id)

    report = drive(w, pre)

    expected = {
        "escalated": True, "phase": "integrate", "story": story and w.ids[story], "files": files,
        "detail": detail, "run_id": pre.run_id, "warnings": [],
    }
    assert (list(report.items()), run_rows(w)) == (list(expected.items()), ["started", "escalated"])
    [end] = w.posts()["M"]
    assert end == ended(w, report, total=3)
    assert any(line.startswith("integrate failed at integrate") for line in end.splitlines())


def built_by(w: Wired, built: list[Run]) -> IntegrationFactory:
    """The integrations of `w`, each run one is built for added to `built`."""

    def integrations(run: Run) -> IntegrationService:
        built.append(run)
        return w.integrations(run)

    return integrations


@pytest.mark.parametrize("steer, ended_as", [
    pytest.param(lambda w: asked_during(w, "a1", "validate_plan", "cancel"), "canceled", id="canceled"),
    pytest.param(lambda w: asked_during(w, "a1", "validate_plan", "pause"), "paused", id="paused"),
    pytest.param(blocked_at_the_review, "escalated", id="escalated"),
])
def test_integrate_is_never_reached_by_a_cancel_a_pause_or_an_escalated_lane(steer, ended_as):
    w = two_stories()
    built: list[Run] = []

    report = drive(w, of_m(w), steer(w).supervisors, integrations=built_by(w, built))

    assert (report[ended_as], "integrated" in report, built, git(REPO, "branch", "--list", INTEGRATED_BRANCH)) == (
        True, False, [], "",
    )


def test_a_story_run_never_builds_integrate():
    w = two_stories()
    built: list[Run] = []

    report = drive(w, of_a(w), integrations=built_by(w, built))

    assert (report["done"], "integrated" in report, built, git(REPO, "branch", "--list", INTEGRATED_BRANCH)) == (
        True, False, [], "",
    )


def a_worktree_that_is_a_file() -> None:
    """The folder of the integration worktree taken by a file, so `git` cannot add the worktree."""
    INTEGRATED_WORKTREE.parent.mkdir(parents=True)
    INTEGRATED_WORKTREE.write_text("not a worktree\n", encoding="utf-8")


def raising(error: BaseException) -> Callable[..., Any]:
    """A callable that raises `error`, whatever it is called with."""

    def call(*_: object) -> Any:
        raise error

    return call


@pytest.mark.parametrize("where, error, message", [
    pytest.param("factory", RuntimeError, "^integrate fell over$", id="factory"),
    pytest.param("integrate", WorkflowStepError, f"'{INTEGRATED_WORKTREE}' already exists", id="integrate"),
])
def test_an_integrate_that_raises_propagates_with_no_final_row_or_comment_and_releases(where, error, message):
    w = two_stories()
    integrations = raising(RuntimeError("integrate fell over")) if where == "factory" else None
    if where == "integrate":
        a_worktree_that_is_a_file()

    with pytest.raises(error, match=message):
        drive(w, of_m(w), integrations=integrations)

    assert (run_rows(w), [card for card, _body in posted(w)], len(queued(w)), lease_rows(w)) == (
        ["started"], [w.ids[title] for title in ("a1", "a2", "b1")], 3, [],
    )


def killed_in_the_first_lane(w: Wired) -> Steering:
    """The agent that explores `a1` raises `Killed`."""
    playing(w, calls={("a1", "explore"): raising(Killed())})
    return Steering(w)


def failing_to_integrate(w: Wired) -> Steering:
    """The lanes end clean, then `git` cannot add the integration worktree."""
    a_worktree_that_is_a_file()
    return Steering(w)


@pytest.mark.parametrize("steer, integrations, raised, rows", [
    pytest.param(Steering, None, None, ["started", "done"], id="clean"),
    pytest.param(blocked_at_the_review, None, None, ["started", "escalated"], id="escalated"),
    pytest.param(lambda w: asked_during(w, "a1", "explore", "pause"), None, None, ["started", "stopped"], id="paused"),
    pytest.param(lambda w: asked_during(w, "a1", "explore", "cancel"), None, None, ["started", "canceled"], id="canceled"),
    pytest.param(killed_in_the_first_lane, None, Killed, ["started"], id="lanes-raise"),
    pytest.param(failing_to_integrate, None, WorkflowStepError, ["started"], id="integrate-raises"),
    pytest.param(Steering, raising(KeyboardInterrupt()), KeyboardInterrupt, ["started"], id="keyboard-interrupt"),
])
def test_the_hold_is_released_on_every_exit(steer, integrations, raised, rows):
    w = two_stories()
    pre = of_m(w)
    held: list[tuple] = []
    steered = steer(w)

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        held.extend(lease_rows(w))
        return steered.supervisors(run, poster)

    with pytest.raises(raised) if raised is not None else nullcontext():
        drive(w, pre, supervisors, integrations=integrations)

    [token] = tokens(w)
    assert (run_rows(w), held, lease_rows(w)) == (rows, [(pre.run_id, token, 1)], [])
    with w.app.ports.runs.records.hold(EARLIER_RUN, pre.keys) as taken:
        assert lease_rows(w) == [(EARLIER_RUN, taken, 1)]


def test_a_cancel_during_integrate_waits_for_its_thread_before_the_hold_is_released(monkeypatch):
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
    pre = of_m(w)
    merge = Held(lambda argv, *_: "merge" in argv and "--no-ff" in argv)
    monkeypatch.setattr(w.fakes.git, "run", merge.before(w.fakes.git.run))
    engine = w.engine()

    async def whole() -> dict[str, Any]:
        with engine.recorded(pre) as recorded:
            return await engine.run(pre, recorded, commands=["true"])

    async def cancelled_mid_merge() -> tuple[bool, int]:
        task = asyncio.create_task(whole())
        assert await asyncio.to_thread(merge.entered.wait, HANG_GUARD)
        task.cancel()
        for _ in range(TURNS):
            await asyncio.sleep(0)
        waiting = (task.done(), len(lease_rows(w)))
        merge.go.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        return waiting

    waiting = asyncio.run(cancelled_mid_merge())

    assert (waiting, merge.released, lease_rows(w), run_rows(w)) == ((False, 1), [True], [], ["started"])
    assert (merged_into_the_integration(w), suites(w)[-1]) == (
        [branch(w, "a2"), branch(w, "b1")], str(INTEGRATED_WORKTREE),
    )
    assert [card for card, _body in posted(w)] == [w.ids[title] for title in ("a1", "a2", "b1")]


def test_a_cancel_during_integrate_aborts_its_resolver_before_the_hold_is_released():
    w = two_stories()
    pre = of_m(w)
    steer = Steering(w)
    entered, aborted = threading.Event(), threading.Event()
    seen: list[tuple[bool, int]] = []

    def resolving() -> None:
        steer.stop.on_abort(aborted.set)
        entered.set()
        seen.append((aborted.wait(HANG_GUARD), len(lease_rows(w))))

    playing(w, calls={("B", "resolve"): resolving})
    engine = w.engine(steer.supervisors)

    async def whole() -> dict[str, Any]:
        with engine.recorded(pre) as recorded:
            return await engine.run(pre, recorded, commands=["true"])

    async def cancelled_mid_resolve() -> None:
        task = asyncio.create_task(whole())
        assert await asyncio.to_thread(entered.wait, HANG_GUARD)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(cancelled_mid_resolve())

    assert (seen, lease_rows(w), run_rows(w)) == ([(True, 1)], [], ["started"])


def interrupted(w: Wired) -> Run:
    """The run `run_id(w)` of `M`, recorded `escalated` in the store with no story, and held by nobody."""
    run = Run(
        id=run_id(w), workflow=MILESTONE_WORKFLOW, repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
        status="escalated", started_at=SANDBOX_NOW, config=RunConfig(max_concurrent_stories=1), milestone_id=w.ids["M"],
    )
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)
    return run


def resumed(w: Wired) -> MilestonePreflight:
    """The preflight of the resume of the run `run_id(w)`."""
    return w.milestone_preflights().preflight(None, root=REPO, resume_run_id=run_id(w))


@pytest.mark.parametrize("status, message", [
    pytest.param("canceled", "run {run} was canceled; start new work with unlit run --milestone", id="reset"),
    pytest.param("done", "run {run} finished; start new work with unlit run --milestone", id="finished"),
])
def test_a_resumed_run_that_ended_before_the_hold_was_taken_is_refused_with_nothing_written(status, message, monkeypatch):
    w = two_stories()
    run = interrupted(w)
    pre = resumed(w)
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run.model_copy(update={"status": status}))
    before = len(events(w))
    ran: list[Sequence[str]] = []
    monkeypatch.setattr(w.fakes.git, "run", lambda argv, *_, **__: ran.append(argv))

    with pytest.raises(NotResumableError) as caught, w.engine().recorded(pre):
        pytest.fail("the recorded stage was entered")

    assert str(caught.value) == message.format(run=run.id)
    assert ([kind for _run, kind in events(w)[before:]], ran, lease_rows(w)) == (["lease_acquired"], [], [])


def test_the_supervisor_factory_gets_the_run_row_and_a_poster_bound_to_the_run_and_token():
    w = two_stories()
    pre = of_m(w)
    built: list[tuple[Run, str, str]] = []

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        built.append((run, poster.run_id, poster.token))
        return w.supervisors(run, poster)

    drive(w, pre, supervisors)

    [token] = tokens(w)
    assert built == [(pre.run_record, pre.run_id, token)]


def test_a_clean_run_leaves_a_done_comment_per_subtask_and_a_run_end_comment():
    w = two_stories()
    pre = of_m(w)

    report = drive(w, pre)

    assert posted(w) == [
        *(done_comment(w, title, pre.run_id) for title in ("a1", "a2", "b1")), (w.ids["M"], ended(w, report, total=3)),
    ]
    assert f"integrated: {INTEGRATED_BRANCH}" in posted(w)[-1][1].splitlines()


@pytest.mark.parametrize("lock", [pytest.param(None, id="posted"), pytest.param("refused", id="refused")])
def test_an_escalated_lane_comments_only_its_subtask_and_the_milestone(lock):
    w = two_stories()
    pre = of_m(w)
    calls: dict[tuple[str, str], Call] = {} if lock is None else {("a1", "review"): partial(board_lock_refused, w)}
    playing(w, {"review": [BLOCKED]}, calls)

    report = drive(w, pre)

    escalation = escalation_comment(w, pre.run_id)
    escalation_key = escalation[1].splitlines()[-1].removeprefix("unlit-key: ")
    expected = {
        None: ([escalation, (w.ids["M"], ended(w, report, total=3))], []),
        "refused": ([], [refused(escalation_key, w.ids["a1"]), refused(run_end_key(w, pre.run_id), w.ids["M"])]),
    }[lock]
    assert (posted(w), report["warnings"]) == expected


def test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens():
    rig = a_milestone_rig()
    rig.records.checkpoints = (TURN_A1,)
    pre = rig.resumed_preflight(a_recorded_milestone_run([INTERRUPTED_A]))
    before = len(rig.journal)

    with rig.engine().recorded(pre) as recorded:
        inside = rig.journal[before:]

    assert [entry[0] for entry in inside] == [
        "hold", "refresh_repository", "record_run", "record_story", "record_subtask", "record_subtask",
        "record_story", "record_subtask", "record_attempt", "record_subtask",
    ]
    assert (inside[0], inside[1], inside[2]) == (
        ("hold", MILESTONE_RUN_ID, tuple(pre.keys)), ("refresh_repository", ROOT), ("record_run", pre.run_record),
    )
    assert inside[-2:] == [
        ("record_attempt", A, A1, "review", ORPHAN.model_copy(update={"status": "harness_error"})),
        ("record_subtask", A, INTERRUPTED_A1.model_copy(update={"status": "started"})),
    ]
    assert (recorded.checkpoints, recorded.took_over, rig.journal[-1]) == ({A1: TURN_A1}, None, ("release", TOKEN))


def test_a_resume_reads_the_checkpoints_of_its_own_run_with_nothing_held():
    rig = a_milestone_rig()
    closed_by_another_run = a_checkpoint(A1, 9, "done", digest=TASK_DIGEST, run_id="20260101T000000Z-0000beef")
    rig.records.checkpoints = (TURN_A1, closed_by_another_run)
    pre = rig.resumed_preflight(a_recorded_milestone_run([INTERRUPTED_A]))
    reads: list[tuple[str, str, bool, bool]] = []
    answer = rig.records.run_checkpoint

    def watched(run_id: str, card_id: str, *, turn_only: bool = False):
        reads.append((run_id, card_id, turn_only, rig.records.holding))
        return answer(run_id, card_id, turn_only=turn_only)

    rig.records.run_checkpoint = watched

    with rig.engine().recorded(pre) as recorded:
        pass

    assert recorded.checkpoints == {A1: TURN_A1}
    assert (MILESTONE_RUN_ID, A1, False, False) in reads
    assert [entry for entry in reads if entry[0] != MILESTONE_RUN_ID or entry[3]] == []


@pytest.mark.parametrize("checkpoint", [
    pytest.param(a_checkpoint(A1, 4, "turn", phase="review", digest="task-digest-0", run_id=MILESTONE_RUN_ID),
                 id="task"),
    pytest.param(a_checkpoint(f"base-{C}", 2, "turn", phase="resolve", workflow="integrate",
                              digest="integrate-digest-0", run_id=MILESTONE_RUN_ID), id="integrate-resolver"),
])
def test_a_stale_checkpoint_refuses_the_resume_before_the_hold(checkpoint):
    rig = a_milestone_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[A, B])
    rig.records.checkpoints = (checkpoint,)
    pre = rig.resumed_preflight(a_recorded_milestone_run())
    before = len(rig.journal)

    with pytest.raises(CheckpointMismatchError), rig.engine().recorded(pre):
        pass

    assert (rig.journal[before:], rig.outbox.calls, rig.built) == ([], [], [])


def test_a_resume_of_a_live_run_is_refused_before_git():
    rig = a_milestone_rig()
    rig.records.refusal = LeaseHolder(run_id=MILESTONE_RUN_ID, pid=4242, host="box", heartbeat_at=BEAT)
    pre = rig.resumed_preflight(a_recorded_milestone_run())
    before = len(rig.journal)

    with pytest.raises(RunIsLiveError) as raised, rig.engine().recorded(pre):
        pass

    assert (type(raised.value.__cause__), rig.journal[before:]) == (
        LeaseHeldError, [("hold", MILESTONE_RUN_ID, tuple(pre.keys))],
    )


def test_a_failed_refresh_on_resume_propagates_with_nothing_recorded_and_the_hold_released():
    rig = a_milestone_rig()
    failure = WorkflowStepError("fetch failed")
    rig.steps.refreshed = failure
    pre = rig.resumed_preflight(a_recorded_milestone_run())
    before = len(rig.journal)

    with pytest.raises(WorkflowStepError) as raised, rig.engine().recorded(pre):
        pass

    assert (raised.value, rig.journal[before:]) == (
        failure, [("hold", MILESTONE_RUN_ID, tuple(pre.keys)), ("refresh_repository", ROOT), ("release", TOKEN)],
    )


@pytest.mark.parametrize("arrange", [
    pytest.param(lambda rig: None, id="clean"),
    pytest.param(lambda rig: setattr(rig.records, "controls", ("pause",)), id="paused"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: requesting("cancel", STOPPED_AT_IMPLEMENT)}), id="canceled"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: ESCALATED}), id="escalated"),
    pytest.param(lambda rig: setattr(rig.steps, "verdict", SuiteVerdict("failed", RED)), id="integrate-escalated"),
])
@pytest.mark.parametrize("displaced, reported", [
    pytest.param(None, None, id="a-free-lease"),
    pytest.param(DEAD_LEASE, TOOK_OVER, id="a-dead-lease"),
])
def test_a_resume_reports_resumed_and_took_over_on_every_shape(arrange, displaced, reported):
    rig = a_milestone_rig()
    arrange(rig)
    rig.records.displaced = displaced

    report = rig.run_engine(rig.resumed_preflight(a_recorded_milestone_run()))

    assert (report["resumed"], report.get("took_over"), "took_over" in report) == (True, reported, reported is not None)
    assert rig.posts()[-1] == post(run_end(report, total=3, run_id=MILESTONE_RUN_ID))


def test_a_resumed_lane_is_handed_the_validated_checkpoint():
    rig = a_milestone_rig()
    rig.records.checkpoints = (TURN_A1,)

    rig.run_engine(rig.resumed_preflight(a_recorded_milestone_run()))

    assert [(entry[1], entry[-1]) for entry in rig.driven()] == [(A1, TURN_A1), (A2, None), (B1, None)]


def test_construction_asks_the_digests_of_a_run_with_no_checker():
    rig = a_rig()

    def task_only_when_checked(cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]:
        return {"integrate": DIGESTS["integrate"]} if (cap, edits) == (None, None) else dict(DIGESTS)

    with pytest.raises(ValueError, match="no digest given for workflow") as caught:
        rig.engine(task_only_when_checked)

    assert (str(caught.value), rig.journal, rig.outbox.calls) == ("no digest given for workflow 'task'", [], [])


def test_a_checked_resume_reads_its_checkpoints_against_the_digests_of_its_cap():
    rig = a_milestone_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[A, B])
    turn = a_checkpoint(A1, 4, "turn", phase="review", digest=checked_task_digest(3), run_id=MILESTONE_RUN_ID)
    resolver = a_checkpoint(
        f"base-{C}", 2, "turn", phase="resolve", workflow="integrate", digest=DIGESTS["integrate"],
        run_id=MILESTONE_RUN_ID,
    )
    rig.records.checkpoints = (turn, resolver)
    pre = rig.resumed_preflight(a_capped_milestone_run(3))

    with rig.engine().recorded(pre) as recorded:
        pass

    assert recorded.checkpoints == {A1: turn, f"base-{C}": resolver}


@pytest.mark.parametrize("cap, digest", [
    pytest.param(3, TASK_DIGEST, id="a-checked-run-under-the-unchecked-digest"),
    pytest.param(None, checked_task_digest(2), id="an-unchecked-run-under-a-checked-digest"),
    pytest.param(3, checked_task_digest(2), id="a-checked-run-under-another-cap-s-digest"),
])
def test_a_checkpoint_of_another_cap_refuses_the_resume_before_the_hold(cap, digest):
    rig = a_milestone_rig()
    rig.records.checkpoints = (a_checkpoint(A1, 4, "turn", phase="review", digest=digest, run_id=MILESTONE_RUN_ID),)
    pre = rig.resumed_preflight(a_capped_milestone_run(cap))
    before = len(rig.journal)

    with pytest.raises(CheckpointMismatchError), rig.engine().recorded(pre):
        pass

    assert (rig.journal[before:], rig.outbox.calls, rig.built) == ([], [], [])


@pytest.mark.parametrize("digest, continued", [
    pytest.param(checked_task_digest(2), True, id="under-its-cap-s-digest"),
    pytest.param(TASK_DIGEST, False, id="under-the-unchecked-digest"),
])
def test_a_fresh_checked_run_continues_only_an_open_checkpoint_of_its_cap(digest, continued):
    rig = a_rig()
    open_turn = a_checkpoint(A1, 4, "turn", phase="review", digest=digest, run_id=OTHER_RUN)
    rig.records.open_checkpoints[(A1, "task")] = open_turn

    rig.run_story(checks=CheckConfig(commands=["c"], max_fixes=2))

    assert [(entry[1], entry[-1]) for entry in rig.driven()] == [(A1, open_turn if continued else None), (A2, None)]


CAPPED = CheckConfig(commands=["c"], max_fixes=3)


def an_edited_milestone_run(cap: int | None = 3) -> Run:
    run = a_capped_milestone_run(cap)
    return run.model_copy(update={"config": run.config.model_copy(update={"task_edits": dict(EDITS)})})


@pytest.mark.parametrize("digest, continued", [
    pytest.param(edited_task_digest(3, EDITS), True, id="under-its-own-workflow-s-digest"),
    pytest.param(checked_task_digest(3), False, id="under-the-unedited-digest-of-its-cap"),
    pytest.param(TASK_DIGEST, False, id="under-the-digest-of-no-checker-and-no-edits"),
])
def test_the_lanes_get_the_digest_of_the_runs_own_workflow(digest, continued):
    rig = a_rig()
    asked = AskedDigests(rig.workflow_digests)
    rig.workflow_digests = asked
    open_turn = a_checkpoint(A1, 4, "turn", phase="review", digest=digest, run_id=OTHER_RUN)
    rig.records.open_checkpoints[(A1, "task")] = open_turn

    rig.run_engine(rig.preflight(checks=CAPPED, task_edits=EDITS))

    assert [(entry[1], entry[-1]) for entry in rig.driven()] == [(A1, open_turn if continued else None), (A2, None)]
    assert asked.calls == [(None, None), (3, EDITS)]


@pytest.mark.parametrize("digest, continued", [
    pytest.param(edited_task_digest(3, EDITS), True, id="under-its-own-workflow-s-digest"),
    pytest.param(checked_task_digest(3), False, id="under-the-unedited-digest-of-its-cap"),
])
def test_a_resume_reads_its_checkpoints_by_the_runs_own_workflow(digest, continued):
    rig = a_milestone_rig()
    asked = AskedDigests(rig.workflow_digests)
    turn = a_checkpoint(A1, 4, "turn", phase="review", digest=digest, run_id=MILESTONE_RUN_ID)
    rig.records.checkpoints = (turn,)
    pre = rig.resumed_preflight(an_edited_milestone_run())
    engine = rig.engine(asked)
    before = len(rig.journal)

    expected = nullcontext() if continued else pytest.raises(CheckpointMismatchError)
    with expected, engine.recorded(pre) as recorded:
        pass

    if continued:
        assert recorded.checkpoints == {A1: turn}
    else:
        assert (rig.journal[before:], rig.outbox.calls, rig.built) == ([], [], [])
    assert asked.calls == [(None, None), (3, EDITS)]


def test_recorded_edits_that_no_longer_resolve_refuse_the_resume():
    rig = a_milestone_rig()
    rig.records.checkpoints = (TURN_A1,)
    pre = rig.resumed_preflight(an_edited_milestone_run(None))
    engine = rig.engine(refusing_edits)
    before = len(rig.journal)

    with pytest.raises(CheckpointMismatchError) as caught, engine.recorded(pre):
        pass

    assert str(caught.value) == (
        f"the workflow run {MILESTONE_RUN_ID!r} recorded no longer resolves ({NO_LONGER_RESOLVES}); start new work"
        " with unlit run --milestone"
    )
    assert (type(caught.value.__cause__), caught.value.__cause__.problems) == (InvalidWorkflowError, PROBLEMS)
    assert (rig.journal[before:], rig.outbox.calls, rig.built, rig.driven()) == ([], [], [], [])


def test_a_fresh_run_whose_edits_no_longer_resolve_drives_nothing():
    rig = a_rig()
    rig.workflow_digests = refusing_edits

    with pytest.raises(CheckpointMismatchError) as caught:
        rig.run_engine(rig.preflight(task_edits=EDITS))

    assert str(caught.value) == (
        f"the workflow run {RUN_ID!r} recorded no longer resolves ({NO_LONGER_RESOLVES}); start new work"
        " with unlit run --story"
    )
    assert type(caught.value.__cause__) is InvalidWorkflowError
    assert (rig.driven(), [run.status for run in rig.runs()], rig.posts(), rig.journal[-1]) == (
        [], ["started"], [], ("release", TOKEN),
    )


FAST = {"name": "fast", "remove": ["validate_plan"]}


@pytest.mark.parametrize("task_edits, workflow, flag", [
    pytest.param(FAST, "fast", " --workflow fast", id="a-named-flow"),
    pytest.param({"name": "task", "remove": ["validate_plan"]}, None, "", id="the-flow-task"),
    pytest.param(None, None, "", id="no-flow"),
])
def test_a_canceled_story_run_relaunches_its_own_flow(task_edits, workflow, flag):
    rig = a_rig()
    rig.driver.drives[A1] = requesting("cancel", STOPPED_AT_IMPLEMENT)

    rig.run_engine(rig.preflight(task_edits=task_edits))

    assert rig.posts() == [
        post(compose_canceled(
            run_id=RUN_ID, card_id=A1, before_phase="implement", branch=A1_BRANCH, relaunch=f"{RELAUNCH}{flag}",
        )),
        post(compose_run_end(
            run_id=RUN_ID, milestone_id=MILESTONE, token=TOKEN, payload={**CANCELED, "total": 2}, story_id=A,
            branch_prefix=PREFIX, base_branch="main", workflow=workflow,
        )),
    ]


def a_saved_repair(digest: str, reason: str = "turn", run_id: str = MILESTONE_RUN_ID) -> RunCheckpoint:
    return a_checkpoint("check", 5, reason, phase="fix", workflow="repair", digest=digest, run_id=run_id)


def test_a_checked_resume_reads_the_repair_walk_s_checkpoint_and_integrate_resumes_it():
    rig = a_milestone_rig()
    saved = a_saved_repair(repair_digest(3))
    rig.records.checkpoints = (saved,)
    rig.integrate_repairs.append(WalkEnd("done"))
    pre = rig.resumed_preflight(a_capped_milestone_run(3))

    with rig.engine().recorded(pre) as recorded:
        pass
    rig.run_engine(pre)

    repairs = [entry for entry in rig.journal if entry[0] == "walk_repair"]
    assert (recorded.repair_from, recorded.checkpoints) == (saved, {})
    assert ([entry[-1] for entry in repairs], "check" in rig.names(frozenset({"check"}))) == ([saved], False)
    assert rig.runs()[-1].status == "done"


@pytest.mark.parametrize("cap, saved, read", [
    pytest.param(None, a_saved_repair("repair-digest-2"), None, id="a-run-with-no-checker-reads-no-repair"),
    pytest.param(3, a_saved_repair(repair_digest(3), reason="done"), None, id="a-repair-saved-done-starts-fresh"),
    pytest.param(3, a_saved_repair(repair_digest(3), run_id=OTHER_RUN), None, id="another-run-s-repair-is-not-read"),
])
def test_a_resume_continues_only_its_own_open_repair_walk(cap, saved, read):
    rig = a_milestone_rig()
    rig.records.checkpoints = (saved,)
    pre = rig.resumed_preflight(a_capped_milestone_run(cap))

    with rig.engine().recorded(pre) as recorded:
        pass

    assert recorded.repair_from == read


def test_a_repair_checkpoint_of_another_cap_refuses_the_resume_before_the_hold():
    rig = a_milestone_rig()
    rig.records.checkpoints = (a_saved_repair(repair_digest(2)),)
    pre = rig.resumed_preflight(a_capped_milestone_run(3))
    before = len(rig.journal)

    with pytest.raises(CheckpointMismatchError), rig.engine().recorded(pre):
        pass

    assert (rig.journal[before:], rig.built) == ([], [])


def test_a_resumed_story_run_reads_no_repair_walk_even_one_of_its_own_under_another_cap():
    rig = a_milestone_rig()
    rig.records.checkpoints = (a_saved_repair(repair_digest(2)),)
    run = a_capped_milestone_run(3)
    story_run = run.model_copy(update={"config": run.config.model_copy(update={"story_id": A})})
    pre = rig.resumed_preflight(story_run)

    with rig.engine().recorded(pre) as recorded:
        pass

    assert (pre.run_record.config.story_id, recorded.repair_from) == (A, None)
