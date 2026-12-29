import asyncio
import contextlib
import json
import os
import threading
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from dataclasses import dataclass, field, replace
from datetime import timedelta
from functools import partial
from typing import Any, Literal

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import DATA, HERE, NOW, REPO, SANDBOX, fresh_sandbox
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Answers, Garbles, Passes, Play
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
    CallingAgent,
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
    busy_at_the_next_story_write,
    data_files,
    ended,
    finished,
    integrated,
    joined,
    launched,
    lease_rows,
    merged_into_the_integration,
    misreported,
    phases,
    playing,
    posted,
    refused,
    run_id,
    run_rows,
    stored,
    suites,
    tokens,
    two_stories,
    two_stories_and_their_dependent,
    verifying,
    written,
)
from tests.modules.runs.application.wired import (
    TASK_PHASES,
    CardSeed,
    Wired,
    WorkflowDigests,
    a_lease_row,
    deleted,
    events,
    git,
    marked,
    rechained,
    saved,
    unscripted,
)
from tests.modules.runs.builders import a_checkpoint
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command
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
from unlit.modules.runs.application.ports.graph_runner import GraphRunner
from unlit.modules.runs.application.services.board_milestone_service import Pause
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.milestone_engine_service import IntegrationFactory, SuperviseFactory
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.replan_service import BOARD_WAIT_POLLS, ReplanService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.domain.bases import BASES_STORY_ID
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
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW, RunCheckpoint
from unlit.modules.runs.domain.steps import SuiteVerdict, WalkEnd
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

TURNS = 20


class CountingSlots(asyncio.Semaphore):
    def __init__(self) -> None:
        super().__init__(1)
        self.acquired = 0

    async def acquire(self) -> Literal[True]:
        self.acquired += 1
        return await super().acquire()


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
    integrations: IntegrationFactory | None = None, workflow_digests: WorkflowDigests | None = None,
    replans: ReplanService | None = None, **given: Any,
) -> dict[str, Any]:
    """The report of the run `pre`, recorded and driven by one engine of `w`, built with `supervisors`, `integrations`,
    `workflow_digests` and, only when one is given, `replans`, with the suite `true` and `given`."""
    engine = (
        w.engine(supervisors, workflow_digests, integrations) if replans is None
        else w.engine(supervisors, workflow_digests, integrations, replans)
    )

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
    """A clock at `NOW` that calls `call` once for each comment `unlit` puts on the board of `w`, at its first reading after
    the comment is there."""

    def __init__(self, w: Wired, call: Call) -> None:
        super().__init__(NOW)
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
    dead = LeaseHolder(run_id=pre.run_id, pid=os.getpid(), host="old-box", heartbeat_at=NOW - timedelta(minutes=5))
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


def a_claim_of_the_story(pre: MilestonePreflight) -> tuple[str, Sequence[str]]:
    return EARLIER_RUN, [f"card:{pre.run_record.config.story_id}"]


@pytest.mark.parametrize("held, error, cause, message", [
    pytest.param(its_own_lease, RunIsLiveError, LeaseHeldError,
                 "run {run} is still running in pid {pid} on {host} (heartbeat 12s ago); wait for it to exit, or"
                 " `unlit status {run}`",
                 id="lease-held"),
    pytest.param(a_claim_of_the_story, ClaimedError, ClaimHeldError,
                 "card {story} is being driven by run {run} (pid {pid} on {host}, heartbeat 12s ago); wait for"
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
        message.format(run=run, pid=os.getpid(), host=HERE, story=w.ids["A"]), cause,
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


def interrupted(w: Wired, **config: Any) -> Run:
    """The run `run_id(w)` of `M`, recorded `escalated` in the store with the settings `config` and no story, and held by
    nobody."""
    run = Run(
        id=run_id(w), workflow=MILESTONE_WORKFLOW, repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
        status="escalated", started_at=NOW, config=RunConfig(max_concurrent_stories=1, **config),
        milestone_id=w.ids["M"],
    )
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)
    return run


def resumed(w: Wired) -> MilestonePreflight:
    """The preflight of the resume of the run `run_id(w)`."""
    return w.milestone_preflights().preflight(None, root=REPO, resume_run_id=run_id(w))


def digests(w: Wired, cap: int | None = None, edits: Mapping[str, object] | None = None) -> Mapping[str, str]:
    """The digest of each workflow of a run with the cap `cap` and the task edits `edits`, by name."""
    return w.app.ports.runs.steps.workflow_digests(cap, edits)


def capped(cap: int | None) -> dict[str, Any]:
    """The settings of a run whose checker has the cap `cap`; of a run with no checker when it is `None`."""
    return {} if cap is None else {"check": CheckConfig(commands=["c"], max_fixes=cap)}


def refused_resume(w: Wired, error: type[Exception], workflow_digests: WorkflowDigests | None = None) -> Exception:
    """The `error` the recorded stage of the resume of `run_id(w)` raises on entry, with no event written and no agent
    launched."""
    pre = resumed(w)
    before = events(w)

    with pytest.raises(error) as caught, w.engine(workflow_digests=workflow_digests).recorded(pre):
        pytest.fail("the recorded stage was entered")

    assert (events(w), w.agent.launches, queued(w)) == (before, [], [])
    return caught.value


def checkpoints_read(w: Wired, workflow_digests: WorkflowDigests | None = None) -> Mapping[str, RunCheckpoint] | None:
    """The checkpoints the recorded stage of the resume of `run_id(w)` hands the engine."""
    with w.engine(workflow_digests=workflow_digests).recorded(resumed(w)) as recorded:
        return recorded.checkpoints


def git_seen(w: Wired, monkeypatch: pytest.MonkeyPatch) -> list[tuple[list[str], int, int]]:
    """Each `git` the program runs from now on: its argv, the leases held and the events written when it starts."""
    seen: list[tuple[list[str], int, int]] = []
    real = w.fakes.git.run

    def run(argv: Sequence[str], *args: Any, **given: Any) -> Any:
        seen.append((list(argv), len(lease_rows(w)), len(events(w))))
        return real(argv, *args, **given)

    monkeypatch.setattr(w.fakes.git, "run", run)
    return seen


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
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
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


def killed_at_the_review(a_cards: Sequence[str] = ("a1", "a2")) -> Wired:
    """A board of `A` (the subtasks `a_cards` in order, `a1` first) and of `B` (`b1`), blocked by `A`, whose run of `M`
    died while the review of `a1` ran: the attempt and the checkpoint of that review are open, and the rows of the run
    and of `a1` are then recorded `escalated`. The agents pass from now on."""
    w = a_board(a_story("A", *a_cards), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("a1", "review"): raising(Killed())})
    with pytest.raises(Killed):
        drive(w, of_m(w))
    run = stored(w)
    [a1_row] = [row for story in run.stories for row in story.subtasks if row.card_id == w.ids["a1"]]
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run.model_copy(update={"status": "escalated"}))
        records.record_subtask(w.ids["A"], a1_row.model_copy(update={"status": "escalated"}))
    playing(w)
    return w


def test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens(monkeypatch):
    w = killed_at_the_review()
    turn = w.app.ports.runs.records.run_checkpoint(run_id(w), w.ids["a1"])
    pre = resumed(w)
    before = len(events(w))
    seen = git_seen(w, monkeypatch)

    with w.engine().recorded(pre) as recorded:
        kinds = [kind for _run, kind in events(w)[before:]]
        [orphan], reopened = written(w, "attempt_upsert")[-1:], recorded_rows(w)[-1]
        claims, status = written(w, "lease_acquired")[-1]["claims"], stored(w).status

    assert kinds == [
        "lease_acquired", "run_upsert", "story_upsert", "subtask_upsert", "subtask_upsert", "story_upsert",
        "subtask_upsert", "attempt_upsert", "subtask_upsert",
    ]
    assert seen and {(held, written_by_then) for _argv, held, written_by_then in seen} == {(1, before + 1)}
    assert (claims, status) == (list(pre.keys), pre.run_record.status)
    assert (orphan["n"], orphan["status"], reopened) == (1, "harness_error", (w.ids["a1"], "started"))
    assert (turn is not None, recorded.checkpoints, recorded.took_over, lease_rows(w)) == (True, {w.ids["a1"]: turn}, None, [])


def test_a_resume_reads_the_checkpoints_of_its_own_run_with_nothing_held():
    w = two_stories()
    run, earlier = interrupted(w), EARLIER_RUN
    a1, a2, digest = w.ids["a1"], w.ids["a2"], digests(w)["task"]
    saved(w, a_checkpoint(a1, 3, "turn", phase="plan", digest="digest-0", run_id=run.id))
    with w.app.ports.runs.records.hold(run.id, ()):
        refused_resume(w, CheckpointMismatchError)
    saved(w, a_checkpoint(a1, 4, "turn", phase="review", digest=digest, run_id=run.id))
    saved(w, a_checkpoint(a1, 9, "done", digest=digest, run_id=earlier))
    saved(w, a_checkpoint(a2, 9, "turn", phase="review", digest=digest, run_id=earlier))

    read = checkpoints_read(w)

    assert read is not None
    assert [(card, point.run_id, point.seq) for card, point in read.items()] == [(a1, run.id, 4)]


@pytest.mark.parametrize("card, workflow, phase", [
    pytest.param(lambda w: w.ids["a1"], "task", "review", id="task"),
    pytest.param(lambda w: f"base-{w.ids['C']}", "integrate", "resolve", id="integrate-resolver"),
])
def test_a_stale_checkpoint_refuses_the_resume_before_the_hold(card, workflow, phase):
    w = two_stories_and_their_dependent()
    run = interrupted(w)
    saved(w, a_checkpoint(card(w), 4, "turn", phase=phase, workflow=workflow, digest="digest-0", run_id=run.id))

    with w.app.ports.runs.records.hold(run.id, ()):
        refusal = refused_resume(w, CheckpointMismatchError)

    assert f"but workflow {workflow!r} now has digest {digests(w)[workflow]}" in str(refusal)


def test_a_resume_of_a_live_run_is_refused_before_git(monkeypatch):
    w = two_stories()
    run = interrupted(w)
    pre = resumed(w)

    with w.app.ports.runs.records.hold(run.id, ()) as token:
        before = len(events(w))
        seen = git_seen(w, monkeypatch)
        with pytest.raises(RunIsLiveError) as raised, w.engine().recorded(pre):
            pytest.fail("the recorded stage was entered")
        left = [kind for _run, kind in events(w)[before:]], lease_rows(w)

    assert (type(raised.value.__cause__), seen, left) == (LeaseHeldError, [], (["claim_conflict"], [(run.id, token, 1)]))


def test_a_failed_refresh_on_resume_propagates_with_nothing_recorded_and_the_hold_released():
    w = two_stories()
    run = interrupted(w)
    pre = resumed(w)
    before = len(events(w))
    git(REPO, "remote", "add", "origin", str(SANDBOX / "missing.git"))

    with pytest.raises(WorkflowStepError, match=r"fetch', 'origin'"), w.engine().recorded(pre):
        pytest.fail("the recorded stage was entered")

    assert ([kind for _run, kind in events(w)[before:]], stored(w), lease_rows(w)) == (["lease_acquired"], run, [])


def a_red_suite_after_the_lanes(w: Wired) -> Steering:
    """The suite fails in its fifth run, the last one of a clean run of `two_stories`."""
    verifying(w, *[GREEN_SUITE] * 4, RED_SUITE)
    return Steering(w)


@pytest.mark.parametrize("arrange, status", [
    pytest.param(Steering, "done", id="clean"),
    pytest.param(lambda w: asked_during(w, "a1", "explore", "pause"), "stopped", id="paused"),
    pytest.param(lambda w: asked_during(w, "a1", "explore", "cancel"), "canceled", id="canceled"),
    pytest.param(blocked_at_the_review, "escalated", id="escalated"),
    pytest.param(a_red_suite_after_the_lanes, "escalated", id="integrate-escalated"),
])
@pytest.mark.parametrize("displaced", [
    pytest.param(False, id="a-free-lease"),
    pytest.param(True, id="a-dead-lease"),
])
def test_a_resume_reports_resumed_and_took_over_on_every_shape(arrange, status, displaced):
    w = two_stories()
    interrupted(w)
    heartbeat = NOW - timedelta(minutes=5)
    if displaced:
        a_lease_row(w, LeaseHolder(run_id=run_id(w), pid=os.getpid(), host="old-box", heartbeat_at=heartbeat))

    report = drive(w, resumed(w), arrange(w).supervisors)

    took_over = {"took_over": {"pid": os.getpid(), "host": "old-box", "heartbeat_at": heartbeat.isoformat()}}
    assert {key: report[key] for key in ("resumed", "took_over") if key in report} == {
        "resumed": True, **(took_over if displaced else {}),
    }
    assert (stored(w).status, w.posts()["M"]) == (status, [ended(w, report, total=3, token=tokens(w)[-1])])


def test_a_resumed_lane_is_handed_the_validated_checkpoint():
    w = killed_at_the_review()
    theirs = a_checkpoint(w.ids["b1"], 9, "turn", phase="review", digest=digests(w)["task"], run_id=EARLIER_RUN)
    saved(w, theirs)

    drive(w, resumed(w))

    assert phases(w) == [
        ("a1", "review"), *((title, phase) for title in ("a2", "b1") for phase in TASK_PHASES),
    ]


def test_construction_asks_the_digests_of_a_run_with_no_checker():
    w = two_stories()
    before = data_files()

    def task_only_when_checked(cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]:
        known = digests(w, cap, edits)
        return {"integrate": known["integrate"]} if (cap, edits) == (None, None) else known

    with pytest.raises(ValueError, match="no digest given for workflow") as caught:
        w.engine(workflow_digests=task_only_when_checked)

    assert (str(caught.value), data_files(), w.agent.launches) == ("no digest given for workflow 'task'", before, [])


def test_a_checked_resume_reads_its_checkpoints_against_the_digests_of_its_cap():
    w = two_stories_and_their_dependent()
    interrupted(w, **capped(3))
    resolver = f"base-{w.ids['C']}"
    saved(
        w,
        a_checkpoint(w.ids["a1"], 4, "turn", phase="review", digest=digests(w, 3)["task"], run_id=run_id(w)),
        a_checkpoint(
            resolver, 2, "turn", phase="resolve", workflow="integrate", digest=digests(w)["integrate"], run_id=run_id(w),
        ),
    )

    read = checkpoints_read(w)

    assert read is not None
    assert {card: (point.workflow, point.seq) for card, point in read.items()} == {
        w.ids["a1"]: ("task", 4), resolver: ("integrate", 2),
    }


@pytest.mark.parametrize("cap, saved_under", [
    pytest.param(3, None, id="a-checked-run-under-the-unchecked-digest"),
    pytest.param(None, 2, id="an-unchecked-run-under-a-checked-digest"),
    pytest.param(3, 2, id="a-checked-run-under-another-cap-s-digest"),
])
def test_a_checkpoint_of_another_cap_refuses_the_resume_before_the_hold(cap, saved_under):
    w = two_stories()
    interrupted(w, **capped(cap))
    theirs, ours = digests(w, saved_under)["task"], digests(w, cap)["task"]
    saved(w, a_checkpoint(w.ids["a1"], 4, "turn", phase="review", digest=theirs, run_id=run_id(w)))

    refusal = refused_resume(w, CheckpointMismatchError)

    assert f"was saved under digest {theirs}, but workflow 'task' now has digest {ours}" in str(refusal)


EDITS: dict[str, object] = {"remove": ["validate_plan"]}
UNRESOLVED: dict[str, object] = {"remove": ["no_such_phase"]}
"""Task edits the `task` workflow refuses."""
NO_STEP = "names no built-in step; they are: explore, spec, validate_spec, plan, validate_plan, implement, review"
PROBLEMS = (("remove[0]", NO_STEP),)
NO_LONGER_RESOLVES = f"remove[0]: {NO_STEP}"


STARTED_AGAIN = ["explore", "implement", "review"]
"""The phases the `task` workflow launches, started at its first, on a branch that has a validated plan."""
EDITED_AGAIN = [phase for phase in TASK_PHASES if phase != "validate_plan"]
"""The phases the `task` workflow edited with `EDITS` launches, started at its first."""


def walked_after_a_killed_run(
    w: Wired, first: Mapping[str, Any], second: Mapping[str, Any], workflow_digests: WorkflowDigests | None = None,
) -> list[str]:
    """The phases of `a1` a fresh run of `A` with the settings `second` launches, after the process of a run of `A` with the
    settings `first` died while the review of `a1` ran."""
    w.fakes.commands.answers = [NO_FINDINGS]
    playing(w, calls={("a1", "review"): raising(Killed())})
    with pytest.raises(Killed):
        drive(w, of_a(w, **first))
    w.fakes.clock.advance(60)
    agent = w.fakes.launcher.agent
    assert isinstance(agent, CallingAgent)
    agent.calls.clear()
    earlier = len(agent.launches)

    report = drive(w, of_a(w, **second), workflow_digests=workflow_digests)

    assert report["done"] is True
    return [phase for title, phase in phases(w)[earlier:] if title == "a1"]


@pytest.mark.parametrize("first, walked", [
    pytest.param({"checks": CHECK}, ["review"], id="under-its-cap-s-digest"),
    pytest.param({}, STARTED_AGAIN, id="under-the-unchecked-digest"),
])
def test_a_fresh_checked_run_continues_only_an_open_checkpoint_of_its_cap(first, walked):
    assert walked_after_a_killed_run(two_stories(), first, {"checks": CHECK}) == walked


@dataclass
class AskedDigests:
    """The digests of `w`'s workflows, every `(cap, edits)` asked for kept in `calls`, in order."""

    w: Wired
    calls: list[tuple[int | None, Mapping[str, object] | None]] = field(default_factory=list)

    def __call__(self, cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]:
        self.calls.append((cap, edits))
        return digests(self.w, cap, edits)


@pytest.mark.parametrize("first, walked", [
    pytest.param({"checks": CHECK, "task_edits": EDITS}, ["review"], id="under-its-own-workflow-s-digest"),
    pytest.param({"checks": CHECK}, EDITED_AGAIN, id="under-the-unedited-digest-of-its-cap"),
    pytest.param({}, EDITED_AGAIN, id="under-the-digest-of-no-checker-and-no-edits"),
])
def test_the_lanes_get_the_digest_of_the_runs_own_workflow(first, walked):
    w = two_stories()
    asked = AskedDigests(w)

    assert walked_after_a_killed_run(w, first, {"checks": CHECK, "task_edits": EDITS}, asked) == walked
    assert asked.calls == [(None, None), (CHECK.max_fixes, EDITS)]


@pytest.mark.parametrize("edits, continued", [
    pytest.param(EDITS, True, id="under-its-own-workflow-s-digest"),
    pytest.param(None, False, id="under-the-unedited-digest-of-its-cap"),
])
def test_a_resume_reads_its_checkpoints_by_the_runs_own_workflow(edits, continued):
    w = two_stories()
    asked = AskedDigests(w)
    interrupted(w, **capped(3), task_edits=EDITS)
    saved(w, a_checkpoint(w.ids["a1"], 4, "turn", phase="review", digest=digests(w, 3, edits)["task"], run_id=run_id(w)))

    if continued:
        assert list(checkpoints_read(w, asked) or ()) == [w.ids["a1"]]
    else:
        refused_resume(w, CheckpointMismatchError, asked)
    assert asked.calls == [(None, None), (3, EDITS)]


def no_longer_resolves(run: str, work: str) -> str:
    """The refusal of the run `run`, recorded with `UNRESOLVED`, whose new work is started with `work`."""
    return f"the workflow run {run!r} recorded no longer resolves ({NO_LONGER_RESOLVES}); start new work with {work}"


def test_recorded_edits_that_no_longer_resolve_refuse_the_resume():
    w = two_stories()
    interrupted(w, task_edits=UNRESOLVED)
    saved(w, a_checkpoint(w.ids["a1"], 4, "turn", phase="review", digest=digests(w)["task"], run_id=run_id(w)))

    refusal = refused_resume(w, CheckpointMismatchError)

    assert str(refusal) == no_longer_resolves(run_id(w), "unlit run --milestone")
    cause = refusal.__cause__
    assert isinstance(cause, InvalidWorkflowError)
    assert cause.problems == PROBLEMS


def test_a_fresh_run_whose_edits_no_longer_resolve_drives_nothing():
    w = two_stories()
    pre = of_a(w, task_edits=UNRESOLVED)

    with pytest.raises(CheckpointMismatchError) as caught:
        drive(w, pre)

    assert str(caught.value) == no_longer_resolves(pre.run_id, "unlit run --story")
    assert type(caught.value.__cause__) is InvalidWorkflowError
    assert (w.agent.launches, run_rows(w), queued(w), lease_rows(w)) == ([], ["started"], [], [])


@pytest.mark.parametrize("task_edits, workflow, flag", [
    pytest.param({"name": "fast", "remove": ["validate_plan"]}, "fast", " --workflow fast", id="a-named-flow"),
    pytest.param({"name": "task", "remove": ["validate_plan"]}, None, "", id="the-flow-task"),
    pytest.param(None, None, "", id="no-flow"),
])
def test_a_canceled_story_run_relaunches_its_own_flow(task_edits, workflow, flag):
    w = two_stories()
    pre = of_a(w, task_edits=task_edits)

    report = drive(w, pre, asked_during(w, "a1", "explore", "cancel").supervisors)

    [token] = tokens(w)
    canceled = compose_canceled(
        run_id=pre.run_id, card_id=w.ids["a1"], before_phase=report["stopped"][0]["before_phase"], branch=branch(w, "a1"),
        relaunch=f"unlit run --story {w.ids['A']} --branch-prefix {PREFIX} --base-branch main{flag}",
    )
    end = compose_run_end(
        run_id=pre.run_id, milestone_id=w.ids["M"], token=token, payload={**report, "total": 2}, story_id=w.ids["A"],
        branch_prefix=PREFIX, base_branch="main", workflow=workflow,
    )
    assert (report["stopped"], posted(w)) == (
        [{"story": w.ids["A"], "subtask": w.ids["a1"], "before_phase": "mark_in_progress"}],
        [(w.ids["a1"], canceled.body), (w.ids["M"], end.body)],
    )


FOUND = a_result(json.dumps({"findings": [{"file": "src/app.py", "line": 3, "message": "unused import"}]}), 1)
"""What a checker prints that found one thing."""


def test_a_checked_resume_reads_the_repair_walk_s_checkpoint_and_integrate_resumes_it():
    w = a_board(a_story("A", "a1"))
    check, clean = NO_FINDINGS
    w.fakes.commands.answers = [(check, [clean, FOUND, clean])]
    playing(w, {"fix": [Garbles("not json")]})
    first = drive(w, of_m(w, checks=CHECK))
    turn = w.app.ports.runs.records.run_checkpoint(run_id(w), "check", turn_only=True)
    playing(w)
    checked = [cwd for argv, cwd, _ in w.fakes.commands.calls if argv == check]
    pre = resumed(w)

    with w.engine().recorded(pre) as recorded:
        pass
    report = drive(w, pre)

    agent = w.fakes.launcher.agent
    assert agent is not None
    assert (first["escalated"], first["phase"], turn is not None) == (True, "integrate", True)
    assert (recorded.repair_from, recorded.checkpoints) == (turn, {})
    assert (report["done"], [launch.phase for launch in agent.launches], stored(w).status) == (True, ["fix"], "done")
    assert [cwd for argv, cwd, _ in w.fakes.commands.calls if argv == check] == [*checked, str(INTEGRATED_WORKTREE)]


def a_repair(w: Wired, cap: int, reason: str = "turn", run: str | None = None) -> RunCheckpoint:
    """A checkpoint at `fix` of the repair walk of `run` (`run_id(w)` when none is given), under the digest of the cap
    `cap`."""
    return a_checkpoint(
        "check", 5, reason, phase="fix", workflow="repair", digest=digests(w, cap)["repair"], run_id=run or run_id(w),
    )


@pytest.mark.parametrize("cap, repair", [
    pytest.param(None, lambda w: a_repair(w, 2), id="a-run-with-no-checker-reads-no-repair"),
    pytest.param(3, lambda w: a_repair(w, 3, reason="done"), id="a-repair-saved-done-starts-fresh"),
    pytest.param(3, lambda w: a_repair(w, 3, run=EARLIER_RUN), id="another-run-s-repair-is-not-read"),
])
def test_a_resume_continues_only_its_own_open_repair_walk(cap, repair):
    w = two_stories()
    interrupted(w, **capped(cap))
    saved(w, repair(w))

    with w.engine().recorded(resumed(w)) as recorded:
        pass

    assert recorded.repair_from is None


def test_a_repair_checkpoint_of_another_cap_refuses_the_resume_before_the_hold():
    w = two_stories()
    interrupted(w, **capped(3))
    saved(w, a_repair(w, 2))

    refusal = refused_resume(w, CheckpointMismatchError)

    assert f"but workflow 'repair' now has digest {digests(w, 3)['repair']}" in str(refusal)


def test_a_resumed_story_run_reads_no_repair_walk_even_one_of_its_own_under_another_cap():
    w = two_stories()
    interrupted(w, **capped(3), story_id=w.ids["A"])
    saved(w, a_repair(w, 2))
    pre = resumed(w)

    with w.engine().recorded(pre) as recorded:
        pass

    assert (pre.run_record.config.story_id, recorded.repair_from) == (w.ids["A"], None)


def test_a_resume_with_a_card_under_a_done_story_shows_the_story_in_progress_before_any_lane_runs():
    w = killed_at_the_review()
    marked(w, "B", "done")

    with w.engine().recorded(resumed(w)) as recorded:
        statuses = w.statuses()

    assert (statuses["B"], statuses["b1"], recorded.warnings) == ("in_progress", "todo", ())


def test_a_resume_with_no_such_story_writes_no_story():
    w = killed_at_the_review()
    pre = resumed(w)
    statuses = w.statuses()

    with w.engine().recorded(pre) as recorded:
        assert (w.statuses(), recorded.warnings) == (statuses, ())


@pytest.mark.parametrize("resume", [pytest.param(False, id="fresh"), pytest.param(True, id="story resume")])
def test_a_fresh_run_and_a_story_resume_write_no_story(resume):
    w = a_board(a_story("A", "a1"), a_story("B", "b1"))
    marked(w, "B", "done")
    statuses = w.statuses()
    if resume:
        interrupted(w, story_id=w.ids["A"])
        pre = resumed(w)
    else:
        pre = of_m(w)

    with w.engine().recorded(pre) as recorded:
        assert (w.statuses(), recorded.warnings) == (statuses, ())


def test_a_resume_marks_a_built_card_the_board_missed_before_it_records_the_plan():
    w = killed_at_the_review()
    [a1_row] = [row for story in stored(w).stories for row in story.subtasks if row.card_id == w.ids["a1"]]
    records = w.app.ports.runs.records
    with records.hold(run_id(w), ()):
        records.record_subtask(w.ids["A"], a1_row.model_copy(update={"status": "done"}))
    pre = resumed(w)
    before = len(events(w))

    with w.engine().recorded(pre) as recorded:
        statuses, kinds = w.statuses(), [kind for _run, kind in events(w)[before:]]

    assert (statuses["a1"], recorded.warnings) == (
        "done", (f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'",),
    )
    assert kinds[:4] == ["lease_acquired", "run_upsert", "warning", "story_upsert"]


def test_a_story_the_board_refuses_to_open_again_is_the_first_warning_of_the_report():
    w = killed_at_the_review()
    marked(w, "B", "done")
    pre = resumed(w)
    with w.app.ports.runs.records.hold(EARLIER_RUN, ()):
        w.app.ports.runs.outbox.enqueue_comment(run_id=EARLIER_RUN, card_id=w.ids["B"], key="k1", body="leftover", now=NOW)
    deleted(w, "B")

    report = drive(w, pre)

    reopening, flushing = report["warnings"][:2]
    assert reopening.startswith(f"could not open story {w.ids['B']} again: ")
    assert flushing.startswith(f"board comment k1 on card {w.ids['B']} not posted")


def test_a_board_lock_refused_at_the_story_write_propagates_with_the_run_row_kept_and_no_plan_rows():
    w = killed_at_the_review()
    marked(w, "B", "done")
    pre = resumed(w)
    before = len(events(w))
    board_lock_refused(w)

    with pytest.raises(RuntimeError, match="Is a directory"), w.engine().recorded(pre):
        pytest.fail("the recorded stage was entered")

    assert ([kind for _run, kind in events(w)[before:]], stored(w).status, lease_rows(w)) == (
        ["lease_acquired", "run_upsert"], "started", [],
    )


UNWATCHED = ["allow_no_verification", "commands", "max_concurrent", "repo_dir", "slots", "stop", "task_digest"]
"""The keywords of a `supervise` call that hands its lanes no watch, sorted."""


class KeywordsSeen(SuperviseService):
    """A supervisor that adds the sorted keywords of each `supervise` call to `seen` before it supervises."""

    def __init__(self, graph: GraphRunner, lane: LaneService, seen: list[list[str]]) -> None:
        super().__init__(graph, lane)
        self.seen = seen

    async def supervise(self, plan: SupervisorPlan, **given: Any) -> list[LaneOutcome]:
        self.seen.append(sorted(given))
        return await super().supervise(plan, **given)


def seeing(w: Wired, seen: list[list[str]]) -> SuperviseFactory:
    """The supervisors of `w`, each adding the keywords of its calls to `seen`."""
    return lambda run, poster: KeywordsSeen(w.app.ports.runs.graph, w.lanes(run, poster), seen)


def joining_a3(w: Wired, then: Call = lambda: None) -> None:
    """While `a1` is implemented, `a3` joins the story `A`, blocked by `a2`; then `then` is called."""

    def join() -> None:
        joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))
        then()

    playing(w, calls={("a1", "implement"): join})


def calling(w: Wired, title: str, phase: str, call: Call) -> None:
    """From now on the agent of `w` calls `call` before it plays a launch of `phase` for the card `title`, a title
    `w.ids` holds when this is called."""
    agent = w.fakes.launcher.agent
    assert isinstance(agent, CallingAgent)
    agent.calls[(w.ids[title], phase)] = call


def asked_at_a3(w: Wired, steer: Steering, command: Command) -> Call:
    """A call that, made once `a3` joined, has `command` asked of the run's own stop while the agent explores `a3`."""
    return lambda: calling(w, "a3", "explore", lambda: steer.stop.request(command))


def test_a_card_added_to_a_running_story_is_run_by_the_same_run():
    w = a_board(a_story("A", "a1", "a2"))
    joining_a3(w)
    pre = of_m(w)
    built: list[Run] = []
    seen: list[list[str]] = []

    report = drive(w, pre, seeing(w, seen), integrations=built_by(w, built), replans=w.replans())

    assert (run_rows(w), len(built), report["integrated"]["merged"], "resumed" in report, len(tokens(w))) == (
        ["started", "done"], 1, [w.ids["A"]], False, 1,
    )
    assert report["completed"] == [w.ids["a1"], w.ids["a2"], w.ids["a3"]]
    assert phases(w).count(("a3", "implement")) == 1
    assert seen == [[*UNWATCHED, "watch"], [*UNWATCHED, "watch"]]


def test_a_cancel_after_a_replan_comments_with_the_branch_of_the_added_card():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)
    joining_a3(w, then=asked_at_a3(w, steer, "cancel"))
    pre = of_m(w)

    report = drive(w, pre, steer.supervisors, replans=w.replans())

    [parked] = report["stopped"]
    comment = compose_canceled(
        run_id=pre.run_id, card_id=w.ids["a3"], before_phase=parked["before_phase"], branch=branch(w, "a3"),
        relaunch=f"unlit run --milestone {w.ids['M']} --branch-prefix {PREFIX} --base-branch main",
    ).body
    assert (run_rows(w), merged_into_the_integration(w), parked["subtask"]) == (
        ["started", "canceled"], [], w.ids["a3"],
    )
    assert (w.ids["a3"], comment) in posted(w)
    assert (len(steer.stops), steer.stops[0] is steer.stops[1]) == (2, True)


def test_a_pause_in_a_round_after_a_replan_stops_the_run_under_the_same_stop():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)
    joining_a3(w, then=asked_at_a3(w, steer, "pause"))
    built: list[Run] = []

    report = drive(w, of_m(w), steer.supervisors, integrations=built_by(w, built), replans=w.replans())

    assert (run_rows(w), report["paused"], built, len(steer.stops), steer.stops[0] is steer.stops[1]) == (
        ["started", "stopped"], True, [], 2, True,
    )


@pytest.mark.parametrize("steer, status", [
    pytest.param(Steering, "done", id="unchanged"),
    pytest.param(blocked_at_the_review, "escalated", id="escalated"),
])
def test_a_round_that_changes_nothing_or_escalates_is_the_last_round(steer, status):
    w = a_board(a_story("A", "a1", "a2"))
    steering = steer(w)

    report = drive(w, of_m(w), steering.supervisors, replans=w.replans())

    assert (run_rows(w), report[status], len(steering.stops)) == (["started", status], True, 1)


def test_a_story_run_given_replans_does_not_plan_again():
    w = a_board(a_story("A", "a1", "a2"))
    joining_a3(w)
    seen: list[list[str]] = []

    report = drive(w, of_a(w), seeing(w, seen), replans=w.replans())

    assert (run_rows(w), "a3" in launched(w), report["completed"], seen) == (
        ["started", "done"], False, [w.ids["a1"], w.ids["a2"]], [UNWATCHED],
    )


def test_a_milestone_run_without_replans_is_supervised_once_with_no_watch():
    w = a_board(a_story("A", "a1", "a2"))
    joining_a3(w)
    seen: list[list[str]] = []

    report = drive(w, of_m(w), seeing(w, seen))

    assert (run_rows(w), "a3" in launched(w), report["completed"], seen) == (
        ["started", "done"], False, [w.ids["a1"], w.ids["a2"]], [UNWATCHED],
    )



class Answered(ReplanService):
    """The replan `w.replans()` builds, adding what each `replan` answered to `answers`."""

    def __init__(self, w: Wired, answers: list[object]) -> None:
        ports = w.app.ports.runs
        super().__init__(
            w.milestone_preflights(), ports.board, ports.records, unscripted(w), PlanWatchService, w.fakes.clock,
        )
        self.answers = answers

    async def replan(self, pre: MilestonePreflight, *args: Any, **given: Any) -> Any:
        answer = await super().replan(pre, *args, **given)
        self.answers.append(answer is pre or answer)
        return answer


@pytest.mark.parametrize("plays, command", [
    pytest.param({"review": [BLOCKED]}, None, id="escalated"),
    pytest.param({}, "pause", id="paused"),
    pytest.param({}, "cancel", id="canceled"),
])
def test_a_round_that_escalates_or_is_stopped_is_not_planned_again(plays, command):
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)

    def join() -> None:
        joined(w, CardSeed("a3", parent="A"))
        if command is not None:
            steer.stop.request(command)

    playing(w, plays, calls={("a1", "implement"): join})
    answers: list[object] = []

    drive(w, of_m(w), steer.supervisors, replans=Answered(w, answers))

    assert (answers, "a3" in launched(w), len(steer.stops)) == ([], False, 1)


def test_a_card_canceled_before_it_starts_is_never_driven():
    w = a_board(a_story("A", "a1", "a2", "a3"))
    playing(w, calls={("a1", "implement"): lambda: marked(w, "a3", "canceled")})

    report = drive(w, of_m(w), replans=w.replans())

    assert (launched(w), (w.ids["a3"], "started") in recorded_rows(w)) == (["a1", "a2"], False)
    assert report["completed"] == [w.ids["a1"], w.ids["a2"]]
    assert (merged_into_the_integration(w), report["integrated"]["merged"]) == ([branch(w, "a2")], [w.ids["A"]])
    assert (w.statuses()["a3"], w.posts()["a3"]) == ("canceled", [])
    assert run_rows(w) == ["started", "done"]


def test_a_card_inserted_before_a_card_not_started_runs_in_the_new_order():
    w = a_board(a_story("A", "a1", "a2"))

    def insert() -> None:
        joined(w, CardSeed("a2b", parent="A", blocked_by=["a1"]))
        rechained(w, "a2", "a2b")

    playing(w, calls={("a1", "implement"): insert})

    report = drive(w, of_m(w), replans=w.replans())

    assert launched(w) == ["a1", "a2b", "a2"]
    assert (phases(w).count(("a2", "implement")), phases(w).count(("a2b", "implement"))) == (1, 1)
    bases = [(row.card_id, row.base_branch) for story in stored(w).stories for row in story.subtasks]
    assert sorted(bases) == sorted([
        (w.ids["a1"], "main"), (w.ids["a2b"], branch(w, "a1")), (w.ids["a2"], branch(w, "a2b")),
    ])
    assert report["completed"] == [w.ids["a1"], w.ids["a2b"], w.ids["a2"]]
    assert (merged_into_the_integration(w), run_rows(w)) == ([branch(w, "a2")], ["started", "done"])


def test_a_story_added_meanwhile_is_run_and_integrated():
    w = a_board(a_story("A", "a1", "a2"))
    playing(w, calls={("a1", "implement"): lambda: joined(w, *a_story("B", "b1"))})

    report = drive(w, of_m(w), replans=w.replans())

    bases = [(row.card_id, row.base_branch) for story in stored(w).stories for row in story.subtasks]
    assert ("b1" in launched(w), phases(w).count(("b1", "implement"))) == (True, 1)
    assert {w.ids["a1"], w.ids["a2"], w.ids["b1"]} <= set(report["completed"])
    assert (w.ids["b1"], "main") in bases
    assert report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]
    assert merged_into_the_integration(w) == [branch(w, "a2"), branch(w, "b1")]
    assert (w.statuses()["b1"], run_rows(w)) == ("done", ["started", "done"])


def test_a_card_added_after_the_last_lane_ended_is_run_before_integrate(monkeypatch):
    w = a_board(a_story("A", "a1", "a2"))
    pre = of_m(w)
    built: list[Run] = []
    held = Held(lambda _watch, subtask: subtask is None)
    monkeypatch.setattr(PlanWatchService, "pick", held.before(PlanWatchService.pick))

    with ThreadPoolExecutor(max_workers=1) as pool:
        ran = pool.submit(drive, w, pre, integrations=built_by(w, built), replans=w.replans())
        try:
            assert held.entered.wait(HANG_GUARD)
            assert (launched(w), w.statuses()["a2"], built) == (["a1", "a2"], "done", [])
            joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))
        finally:
            held.go.set()
        report = ran.result()

    assert held.released == [True]
    assert launched(w) == ["a1", "a2", "a3"]
    assert [phase for title, phase in phases(w) if title == "a3"] == list(TASK_PHASES)
    assert report["completed"] == [w.ids["a1"], w.ids["a2"], w.ids["a3"]]
    assert (len(built), merged_into_the_integration(w), report["integrated"]["merged"]) == (
        1, [branch(w, "a3")], [w.ids["A"]],
    )
    assert (run_rows(w), w.statuses()["a3"]) == (["started", "done"], "done")


def test_with_two_lanes_every_card_is_driven_once_and_the_report_carries_all_of_them():
    w = a_board(a_story("A", "a1"), a_story("B", "b1"))
    b_in_hand, added = threading.Event(), threading.Event()
    waits: list[bool] = []

    def hold_b() -> None:
        b_in_hand.set()
        waits.append(added.wait(HANG_GUARD))

    def add_a2() -> None:
        waits.append(b_in_hand.wait(HANG_GUARD))
        joined(w, CardSeed("a2", parent="A", blocked_by=["a1"]))
        added.set()

    playing(w, calls={("b1", "implement"): hold_b, ("a1", "implement"): add_a2})

    report = drive(w, of_m(w, max_concurrent=2), replans=w.replans())

    assert waits == [True, True]
    assert sorted(launched(w)) == ["a1", "a2", "b1"]
    for title in ("a1", "a2", "b1"):
        assert [phase for card, phase in phases(w) if card == title] == list(TASK_PHASES)
    assert len(report["completed"]) == 3
    assert sorted(report["completed"]) == sorted(w.ids[title] for title in ("a1", "a2", "b1"))
    assert report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]
    assert sorted(merged_into_the_integration(w)) == sorted([branch(w, "a2"), branch(w, "b1")])
    assert run_rows(w) == ["started", "done"]


def test_a_story_run_never_plans_again():
    w = a_board(a_story("A", "a1", "a2"))
    joining_a3(w)
    steer = Steering(w)
    answers: list[object] = []

    report = drive(w, of_a(w), steer.supervisors, replans=Answered(w, answers))

    assert (answers, len(steer.stops)) == ([], 1)
    assert ("a3" in launched(w), report["completed"]) == (False, [w.ids["a1"], w.ids["a2"]])
    assert (w.statuses()["a3"], run_rows(w)) == ("todo", ["started", "done"])


def test_an_engine_with_no_replans_plans_once():
    w = a_board(a_story("A", "a1", "a2"))
    joining_a3(w)
    steer = Steering(w)

    report = drive(w, of_m(w), steer.supervisors, replans=None)

    assert len(steer.stops) == 1
    assert ("a3" in launched(w), phases(w).count(("a3", "implement"))) == (False, 0)
    assert report["completed"] == [w.ids["a1"], w.ids["a2"]]
    assert merged_into_the_integration(w) == [branch(w, "a2")]
    assert (w.statuses()["a3"], run_rows(w)) == ("todo", ["started", "done"])


Rows = dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]


class RowsSeen(SuperviseService):
    """A supervisor that adds the rows of the plan of each `supervise` call to `seen` before it supervises."""

    def __init__(self, graph: GraphRunner, lane: LaneService, seen: list[Rows]) -> None:
        super().__init__(graph, lane)
        self.seen = seen

    async def supervise(self, plan: SupervisorPlan, **given: Any) -> list[LaneOutcome]:
        self.seen.append(plan.rows)
        return await super().supervise(plan, **given)


def rows_seen(w: Wired, seen: list[Rows]) -> SuperviseFactory:
    """The supervisors of `w`, each adding the rows of the plan of its calls to `seen`."""
    return lambda run, poster: RowsSeen(w.app.ports.runs.graph, w.lanes(run, poster), seen)


def test_the_rows_of_a_story_the_new_plan_does_not_plan_are_still_there():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))})
    seen: list[Rows] = []

    drive(w, of_m(w), rows_seen(w, seen), replans=w.replans())

    assert len(seen) == 2
    rows = seen[1]
    a, b = w.ids["A"], w.ids["B"]
    assert rows[a][1][w.ids["a1"]].branch == branch(w, "a1")
    assert set(rows[b][1]) == {w.ids["b1"], w.ids["b2"]}
    assert rows[b][1][w.ids["b2"]].branch == branch(w, "b2")


def test_a_subtask_planned_in_both_rounds_has_the_new_rounds_row_and_a_built_one_keeps_its_own():
    w = a_board(a_story("A", "a1", "a2"))

    def insert() -> None:
        joined(w, CardSeed("a2b", parent="A", blocked_by=["a1"]))
        rechained(w, "a2", "a2b")

    playing(w, calls={("a1", "implement"): insert})
    seen: list[Rows] = []

    drive(w, of_m(w), rows_seen(w, seen), replans=w.replans())

    a, a2 = w.ids["A"], w.ids["a2"]
    assert [rows[a][1][a2].base_branch for rows in seen] == [branch(w, "a1"), branch(w, "a2b")]
    assert list(seen[1][a][1]) == [w.ids["a1"], a2, w.ids["a2b"]]
    assert seen[1][a][0].tip_branch == branch(w, "a2")


def test_a_card_added_under_a_done_story_is_built_and_the_story_is_in_progress_before_its_lane_starts():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", done=["B", "b1"]))
    finished(w, "b1")
    seen: list[str] = []

    def add_b2() -> None:
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))
        calling(w, "b2", "explore", lambda: seen.append(w.statuses()["B"]))

    playing(w, calls={("a1", "implement"): add_b2})

    report = drive(w, of_m(w), replans=w.replans())

    assert seen == ["in_progress"]
    assert [phase for title, phase in phases(w) if title == "b2"] == list(TASK_PHASES)
    assert w.ids["b2"] in report["completed"]
    assert run_rows(w) == ["started", "done"]


def test_a_story_whose_last_open_card_was_canceled_is_rolled_up():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", "b2", blocked_by=["A"], done=["b1"]))
    finished(w, "b1")
    playing(w, calls={("a1", "implement"): lambda: marked(w, "b2", "canceled")})

    drive(w, of_m(w), replans=w.replans())

    assert "b2" not in launched(w)
    assert (w.statuses()["B"], run_rows(w)) == ("done", ["started", "done"])


def test_a_built_card_the_board_shows_in_progress_is_marked_before_the_next_round_and_not_driven():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    seen: list[str] = []

    def undo_a1_and_add_b2() -> None:
        marked(w, "a1", "in_progress")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))
        calling(w, "b2", "explore", lambda: seen.append(w.statuses()["a1"]))

    playing(w, calls={("b1", "implement"): undo_a1_and_add_b2})

    report = drive(w, of_m(w), replans=w.replans())

    mark = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"
    assert (seen, phases(w).count(("a1", "implement")), report["warnings"].count(mark)) == (["done"], 1, 1)


KNOWN = "on the board since the run started: "


def joining_a2_then_a3(w: Wired) -> None:
    """While `a1` is implemented, `a2` joins the story `A`, blocked by `a1`; while `a2` is implemented, `a3` joins it,
    blocked by `a2`: two replans."""

    def add_a2() -> None:
        joined(w, CardSeed("a2", parent="A", blocked_by=["a1"]))
        calling(w, "a2", "implement", lambda: joined(w, CardSeed("a3", parent="A", blocked_by=["a2"])))

    playing(w, calls={("a1", "implement"): add_a2})


def test_a_fault_from_the_start_is_one_notice_and_one_warning_over_two_replans():
    w = a_board(a_story("A", "a1"), a_story("C", "c1", "c2", done=["C", "c1"]))
    finished(w, "c2")
    joining_a2_then_a3(w)

    report = drive(w, of_m(w), replans=w.replans())

    [told] = [payload for payload in written(w, "warning") if payload.get("code") == "board_fault_known"]
    assert told["text"].startswith(KNOWN)
    assert report["warnings"].count(told["text"]) == 1
    assert ("c2" not in launched(w), w.statuses()["C"]) == (True, "done")
    assert report["completed"] == [w.ids["a1"], w.ids["a2"], w.ids["a3"]]


def test_two_faults_from_the_start_are_one_notice_each_in_the_order_met():
    w = a_board(
        a_story("A", "a1"), a_story("C", "c1", "c2", done=["C", "c1"]), a_story("D", "d1", "d2", done=["D", "d1"]),
    )
    finished(w, "c2", "d2")
    joining_a2_then_a3(w)

    report = drive(w, of_m(w), replans=w.replans())

    told = [payload["text"] for payload in written(w, "warning") if payload.get("code") == "board_fault_known"]
    assert [text[:len(KNOWN)] for text in told] == [KNOWN, KNOWN]
    assert (w.ids["c1"] in told[0], w.ids["d1"] in told[1]) == (True, True)
    assert [text for text in report["warnings"] if text.startswith(KNOWN)] == told


def test_a_cancel_after_a_replan_reports_the_replans_warnings():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    steer = Steering(w)

    def undo_a1_and_add_b2() -> None:
        marked(w, "a1", "in_progress")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))
        calling(w, "b2", "explore", lambda: steer.stop.request("cancel"))

    playing(w, calls={("b1", "implement"): undo_a1_and_add_b2})

    report = drive(w, of_m(w), steer.supervisors, replans=w.replans())

    mark = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"
    assert (run_rows(w), report["warnings"].count(mark)) == (["started", "canceled"], 1)


@dataclass(frozen=True)
class PlanSeen:
    resuming: bool
    checkpoints: frozenset[str]


class PlansSeen(SuperviseService):
    """A supervisor that adds, for the plan of each `supervise` call, whether it is `resuming` and the card ids of its
    checkpoints to `seen` before it supervises."""

    def __init__(self, graph: GraphRunner, lane: LaneService, seen: list[PlanSeen]) -> None:
        super().__init__(graph, lane)
        self.seen = seen

    async def supervise(self, plan: SupervisorPlan, **given: Any) -> list[LaneOutcome]:
        self.seen.append(PlanSeen(plan.resuming, frozenset(plan.checkpoints)))
        return await super().supervise(plan, **given)


def plans_seen(w: Wired, seen: list[PlanSeen]) -> SuperviseFactory:
    """The supervisors of `w`, each adding what the plan of its calls resumes to `seen`."""
    return lambda run, poster: PlansSeen(w.app.ports.runs.graph, w.lanes(run, poster), seen)


def reset_a1_and_add_b2(w: Wired) -> None:
    """While `b1` is implemented, `a1` is set back to `todo` and `b2` joins `B`, blocked by `b1`: the run plans again."""

    def reset_and_add() -> None:
        marked(w, "a1", "todo")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))

    playing(w, calls={("b1", "implement"): reset_and_add})


def test_a_resumed_runs_checkpoint_is_continued_once_and_not_after_a_replan():
    """Round 2 starts `a1` at `explore`; the phases of its earlier validated spec and plan are skipped by the workflow."""
    w = killed_at_the_review(a_cards=("a1",))
    reset_a1_and_add_b2(w)

    drive(w, resumed(w), replans=w.replans())

    assert [step for step in phases(w) if step[0] == "a1"] == [
        ("a1", "review"), ("a1", "explore"), ("a1", "implement"), ("a1", "review"),
    ]
    assert ("b2" in launched(w), stored(w).status) == (True, "done")


def test_a_resumed_run_is_resuming_in_every_round_with_the_recorded_checkpoints_less_the_taken_cards():
    w = killed_at_the_review(a_cards=("a1",))
    pre = resumed(w)
    reset_a1_and_add_b2(w)
    seen: list[PlanSeen] = []

    drive(w, pre, plans_seen(w, seen), replans=w.replans())

    first, second = seen
    assert (first.resuming, w.ids["a1"] in first.checkpoints) == (True, True)
    assert second == PlanSeen(True, first.checkpoints - {w.ids["a1"], w.ids["b1"]})


def test_a_fresh_run_is_resuming_in_no_round():
    w = a_board(a_story("A", "a1"))
    joining_a2_then_a3(w)
    seen: list[PlanSeen] = []

    drive(w, of_m(w), plans_seen(w, seen), replans=w.replans())

    assert seen == [PlanSeen(False, frozenset())] * 3


def test_the_reports_levels_hold_a_story_finished_before_the_replan():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))})

    report = drive(w, of_m(w), replans=w.replans())

    assert report["levels"] == [{"level": 0, "stories": [w.ids["B"], w.ids["A"]]}]
    assert phases(w).count(("a1", "implement")) == 1
    assert sorted(report["completed"]) == sorted(w.ids[title] for title in ("a1", "b1", "b2"))


def lifting(seconds: list[float], lifts: Mapping[int, Call] | None = None) -> Pause:
    """A replan's pause that never sleeps: it adds each `seconds` it is handed to `seconds`, then makes the call `lifts`
    holds for that pause's number, from 1, when there is one."""
    steps = dict(lifts or {})

    async def pause(given: float) -> None:
        seconds.append(given)
        steps.get(len(seconds), lambda: None)()

    return pause


def after_the_swap(w: Wired, monkeypatch: pytest.MonkeyPatch, then: Call) -> None:
    """The program's next `records.reclaim`, which only a replan's swap makes, calls `then` once it has swapped; every
    later call goes straight to the store."""
    records = w.app.ports.runs.records
    real = records.reclaim

    def swapped(*args: Any, **kwargs: Any) -> Any:
        monkeypatch.setattr(records, "reclaim", real)
        answer = real(*args, **kwargs)
        then()
        return answer

    monkeypatch.setattr(records, "reclaim", swapped)


def busy_after_the_mark_of(w: Wired, monkeypatch: pytest.MonkeyPatch, title: str) -> None:
    """The program's next `steps.set_card_status` of the card `title` makes the next `record_story` meet a busy store
    (`busy_at_the_next_story_write`) once it has written; every later status write goes straight to the board."""
    steps = w.app.ports.runs.steps
    real = steps.set_card_status

    def marked_then_busy(repo: Any, card_id: str, status: str) -> None:
        real(repo, card_id, status)
        if card_id == w.ids[title]:
            monkeypatch.setattr(steps, "set_card_status", real)
            busy_at_the_next_story_write(w, monkeypatch)

    monkeypatch.setattr(steps, "set_card_status", marked_then_busy)


def undoing_a1_and_adding_b2(w: Wired, then: Call = lambda: None) -> None:
    """While `b1` is implemented, `a1` is set back to `in_progress` and `b2` joins `B`, blocked by `b1`, then `then` is
    called: the run plans again and its preparation writes the mark of `a1` again."""

    def undo_and_add() -> None:
        marked(w, "a1", "in_progress")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))
        then()

    playing(w, calls={("b1", "implement"): undo_and_add})


def notices(w: Wired, code: str) -> list[dict[str, Any]]:
    """The payload of each `warning` notice with `code` the store holds, of every run, oldest first."""
    return [payload for payload in written(w, "warning") if payload.get("code") == code]


def test_a_busy_store_while_the_plan_is_recorded_is_waited_for_and_the_run_goes_on(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    joining_a3(w)
    after_the_swap(w, monkeypatch, partial(busy_at_the_next_story_write, w, monkeypatch))
    seconds: list[float] = []

    drive(w, of_m(w), replans=w.replans(lifting(seconds)))

    assert [phase for title, phase in phases(w) if title == "a3"] == list(TASK_PHASES)
    assert (run_rows(w)[-1], len(notices(w, "board_change_refused")), len(notices(w, "board_replan")), seconds) == (
        "done", 1, 1, [60.0],
    )


def test_a_board_lock_held_while_a_round_is_prepared_is_waited_for_and_the_mark_is_written(
    monkeypatch: pytest.MonkeyPatch,
):
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    undoing_a1_and_adding_b2(w)
    after_the_swap(w, monkeypatch, partial(board_lock_refused, w))
    seconds: list[float] = []

    drive(w, of_m(w), replans=w.replans(lifting(seconds, {1: lambda: board_lock().rmdir()})))

    [notice] = notices(w, "board_change_refused")
    assert notice["text"] == f"BoardLockError: [Errno 21] Is a directory: '{board_lock()}'"
    assert (run_rows(w)[-1], w.statuses()["a1"], phases(w).count(("b2", "implement")), seconds) == (
        "done", "done", 1, [60.0],
    )


def test_a_mark_repaired_before_the_plan_rows_were_refused_is_warned_of_once(monkeypatch: pytest.MonkeyPatch):
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    undoing_a1_and_adding_b2(w, lambda: busy_after_the_mark_of(w, monkeypatch, "a1"))
    seconds: list[float] = []

    report = drive(w, of_m(w), replans=w.replans(lifting(seconds)))

    mark = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"
    assert (report["warnings"].count(mark), len(notices(w, "board_change_refused")), run_rows(w)[-1], seconds) == (
        1, 1, "done", [60.0],
    )


def test_a_fault_told_by_a_preparation_after_a_refused_one_is_one_notice_and_one_warning(
    monkeypatch: pytest.MonkeyPatch,
):
    w = a_board(a_story("A", "a1"), a_story("C", "c1", "c2", done=["C", "c1"]))
    finished(w, "c2")
    joining_a2_then_a3(w)
    after_the_swap(w, monkeypatch, partial(busy_at_the_next_story_write, w, monkeypatch))
    seconds: list[float] = []

    report = drive(w, of_m(w), replans=w.replans(lifting(seconds)))

    [told] = notices(w, "board_fault_known")
    assert (report["warnings"].count(told["text"]), len(notices(w, "board_change_refused")), seconds) == (
        1, 1, [60.0],
    )
    assert report["completed"] == [w.ids["a1"], w.ids["a2"], w.ids["a3"]]


def unchained_a3_while_a1_is_implemented(w: Wired) -> None:
    """While `a1` is implemented, `a3` joins the story `A` with no blocker, so `A` is not one chain and every read of
    the board is refused with a `CardShapeError` until `a3` is chained."""
    playing(w, calls={("a1", "implement"): lambda: joined(w, CardSeed("a3", parent="A"))})


def never_integrated(run: Run) -> IntegrationService:
    """An integration factory that fails the test it is called in."""
    pytest.fail(f"the run {run.id} built its integration")


def test_an_unsound_board_is_waited_for_and_the_run_then_goes_on():
    w = a_board(a_story("A", "a1", "a2"))
    unchained_a3_while_a1_is_implemented(w)
    seconds: list[float] = []

    report = drive(w, of_m(w), replans=w.replans(lifting(seconds, {1: lambda: rechained(w, "a3", "a2")})))

    [notice] = notices(w, "board_change_refused")
    assert (run_rows(w)[-1], seconds, notice["text"].startswith("CardShapeError: ")) == ("done", [60.0], True)
    assert [phase for title, phase in phases(w) if title == "a3"] == list(TASK_PHASES)
    assert w.ids["a3"] in report["completed"]


def test_a_board_never_fixed_ends_the_run_escalated_without_integrate_and_reports_what_was_built():
    w = a_board(a_story("A", "a1", "a2"))
    unchained_a3_while_a1_is_implemented(w)
    pre = of_m(w)
    seconds: list[float] = []

    report = drive(w, pre, integrations=never_integrated, replans=w.replans(lifting(seconds)))

    *_, notice = notices(w, "board_change_refused")
    text = notice["text"]
    expected = {
        "escalated": True, "phase": "replan", "story": None, "files": [], "detail": text, "run_id": run_id(w),
        "completed": [w.ids["a1"]], "warnings": [],
    }
    assert (list(report.items()), text.startswith("CardShapeError: ")) == (list(expected.items()), True)
    assert (run_rows(w), seconds) == (["started", "escalated"], [60.0] * (BOARD_WAIT_POLLS - 1))
    comment = ended(w, report, sum(len(story.subtasks) for story in pre.plan.stories))
    assert posted(w)[-1] == (w.ids["M"], comment)
    assert ("done: 1 of 2" in comment, "the board could not be planned" in comment) == (True, True)
    assert f"unlit resume {run_id(w)}" in comment
    assert (merged_into_the_integration(w), git(REPO, "branch", "--list", INTEGRATED_BRANCH).strip()) == ([], "")
    assert ("a3", "implement") not in phases(w)


def test_a_preparation_never_possible_ends_the_run_escalated_with_its_report(monkeypatch: pytest.MonkeyPatch):
    w = a_board(a_story("A", "a1", "a2"))
    joining_a3(w)
    after_the_swap(w, monkeypatch, partial(board_lock_refused, w))
    seconds: list[float] = []

    report = drive(w, of_m(w), integrations=never_integrated, replans=w.replans(lifting(seconds)))

    detail = f"BoardLockError: [Errno 21] Is a directory: '{board_lock()}'"
    assert (run_rows(w), seconds, len(notices(w, "board_change_refused"))) == (
        ["started", "escalated"], [60.0] * (BOARD_WAIT_POLLS - 1), 1,
    )
    assert (report["phase"], report["story"], report["detail"], report["completed"], "failed_phase" in report) == (
        "replan", None, detail, [w.ids["a1"]], False,
    )
    assert report["warnings"][-1] == refused(run_end_key(w, run_id(w)), w.ids["M"])


def test_a_pause_while_the_board_is_waited_for_ends_the_run_stopped():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)
    unchained_a3_while_a1_is_implemented(w)
    seconds: list[float] = []

    report = drive(
        w, of_m(w), steer.supervisors, integrations=never_integrated,
        replans=w.replans(lifting(seconds, {1: lambda: steer.stop.request("pause")})),
    )

    [parked] = report["stopped"]
    assert (run_rows(w), report["paused"], seconds, parked["subtask"]) == (
        ["started", "stopped"], True, [60.0], w.ids["a2"],
    )
    assert ({"phase", "escalated", "failed_phase"} & report.keys(), ("a3", "implement") in phases(w)) == (
        set(), False,
    )


def test_a_cancel_while_the_run_waits_on_a_card_another_run_holds_ends_it_canceled_with_its_report_and_comments():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)
    seconds: list[float] = []
    with contextlib.ExitStack() as stack:

        def join_a3_held_elsewhere() -> None:
            joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))
            stack.enter_context(w.app.ports.runs.records.hold(EARLIER_RUN, [f"card:{w.ids['a3']}"]))

        playing(w, calls={("a1", "implement"): join_a3_held_elsewhere})
        report = drive(
            w, of_m(w), steer.supervisors, integrations=never_integrated,
            replans=w.replans(lifting(seconds, {1: lambda: steer.stop.request("cancel")})),
        )

    [notice] = notices(w, "board_change_refused")
    [parked] = report["stopped"]
    canceled = compose_canceled(
        run_id=run_id(w), card_id=w.ids["a2"], before_phase=parked["before_phase"], branch=branch(w, "a2"),
        relaunch=f"unlit run --milestone {w.ids['M']} --branch-prefix {PREFIX} --base-branch main",
    ).body
    assert (run_rows(w), report["canceled"], seconds, parked["subtask"]) == (
        ["started", "canceled"], True, [60.0], w.ids["a2"],
    )
    assert (notice["text"].startswith("ClaimedError: "), "a3" in launched(w)) == (True, False)
    assert posted(w).count((w.ids["a2"], canceled)) == 1
    assert posted(w)[-1] == (w.ids["M"], ended(w, report, 2, tokens(w)[0]))


def test_an_escalation_in_a_card_in_hand_wins_over_a_replan(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    started, changed, settled = threading.Event(), threading.Event(), threading.Event()
    waits: list[bool] = []
    real = PlanWatchService.settle

    def settling(watch: PlanWatchService) -> None:
        real(watch)
        settled.set()

    def change_the_board() -> None:
        waits.append(started.wait(HANG_GUARD))
        joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))
        changed.set()

    monkeypatch.setattr(PlanWatchService, "settle", settling)
    playing(w, {"review": [BLOCKED, Passes()]}, calls={
        ("b1", "explore"): started.set,
        ("a1", "implement"): change_the_board,
        ("b1", "review"): lambda: waits.append(changed.wait(HANG_GUARD)),
        ("a1", "review"): lambda: waits.append(settled.wait(HANG_GUARD)),
    })

    answers: list[object] = []

    report = drive(w, of_m(w, max_concurrent=2), integrations=never_integrated, replans=Answered(w, answers))

    assert (waits, run_rows(w), report["escalated"]) == ([True, True, True], ["started", "escalated"], True)
    assert (answers, notices(w, "board_replan"), "a3" in launched(w)) == ([], [], False)


def test_a_cancel_asked_as_the_wait_gives_up_ends_the_run_canceled():
    w = a_board(a_story("A", "a1", "a2"))
    unchained_a3_while_a1_is_implemented(w)
    seconds: list[float] = []

    def cancel_through_the_store() -> None:
        w.app.ports.runs.records.request_control(run_id(w), "cancel", REPO)

    report = drive(
        w, of_m(w), integrations=never_integrated,
        replans=w.replans(lifting(seconds, {BOARD_WAIT_POLLS - 1: cancel_through_the_store})),
    )

    assert (run_rows(w), report["canceled"], seconds) == (
        ["started", "canceled"], True, [60.0] * (BOARD_WAIT_POLLS - 1),
    )
    assert ({"phase", "escalated"} & report.keys(), posted(w)[-1][0]) == (set(), w.ids["M"])


def stopped_while_waited_for(command: Command) -> tuple[Wired, dict[str, Any]]:
    """The board `A` (`a1`, then `a2`) whose `a3` joins unchained while `a1` is implemented, and the engine's arguments
    under which `command` is asked of the run's stop at the replan's first pause, with no integration ever built."""
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)
    unchained_a3_while_a1_is_implemented(w)
    lifts = {1: lambda: steer.stop.request(command)}
    return w, {
        "supervisors": steer.supervisors, "integrations": never_integrated, "replans": w.replans(lifting([], lifts)),
    }


def never_fixed() -> tuple[Wired, dict[str, Any]]:
    """The board `A` (`a1`, then `a2`) whose `a3` joins unchained while `a1` is implemented and is never chained, and
    the engine's arguments under which the replan waits until it gives up, with no integration ever built."""
    w = a_board(a_story("A", "a1", "a2"))
    unchained_a3_while_a1_is_implemented(w)
    return w, {"integrations": never_integrated, "replans": w.replans(lifting([]))}


def losing_the_last_open_card_of_b() -> tuple[Wired, dict[str, Any]]:
    """The board `A` (`a1`) and `B` (`b1` built and `done`, then `b2`) blocked by `A`, where `b2` is canceled while
    `a1` is implemented, and the engine's arguments of a run that plans again and ends `done`."""
    w = a_board(a_story("A", "a1"), a_story("B", "b1", "b2", blocked_by=["A"], done=["b1"]))
    finished(w, "b1")
    playing(w, calls={("a1", "implement"): lambda: marked(w, "b2", "canceled")})
    return w, {"replans": w.replans()}


@pytest.mark.parametrize("arrange, story, status, ended_as", [
    pytest.param(partial(stopped_while_waited_for, "pause"), "A", "stopped", "stopped", id="a_pause"),
    pytest.param(partial(stopped_while_waited_for, "cancel"), "A", "stopped", "canceled", id="a_cancel"),
    pytest.param(never_fixed, "A", "stopped", "escalated", id="a_refused_board"),
    pytest.param(losing_the_last_open_card_of_b, "A", "done", "done", id="a_done_run_through_a_replan"),
])
def test_no_story_is_left_started_in_a_run_that_ended(
    arrange: Callable[[], tuple[Wired, dict[str, Any]]], story: str, status: str, ended_as: str,
):
    w, engine = arrange()

    drive(w, of_m(w), **engine)

    rows = {
        row.card_id: row.status for row in stored(w).stories if row.card_id not in (INTEGRATE_STORY_ID, BASES_STORY_ID)
    }
    assert ([card for card, seen in rows.items() if seen == "started"], rows[w.ids[story]], run_rows(w)[-1]) == (
        [], status, ended_as,
    )


def test_a_resume_of_a_run_killed_after_a_storys_last_card_ends_with_that_story_done():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("b1", "implement"): raising(Killed())})
    with pytest.raises(Killed):
        drive(w, of_m(w))
    run = stored(w)
    [a_row] = [story for story in run.stories if story.card_id == w.ids["A"]]
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run.model_copy(update={"status": "escalated"}))
        records.record_story(a_row.model_copy(update={"status": "started"}))
        for row in a_row.subtasks:
            records.record_subtask(w.ids["A"], row.model_copy(update={"status": "done"}))
    playing(w)
    launches, seeded = len(phases(w)), len(written(w, "story_upsert"))

    drive(w, resumed(w), replans=w.replans())

    a_writes = [row["status"] for row in written(w, "story_upsert")[seeded:] if row["card_id"] == w.ids["A"]]
    [a_status] = [story.status for story in stored(w).stories if story.card_id == w.ids["A"]]
    relaunched = [title for title, _phase in phases(w)[launches:] if title == "a1"]
    assert (run_rows(w)[-1], a_status, a_writes, relaunched) == ("done", "done", ["done"], [])


def test_the_run_end_total_counts_a_story_that_was_canceled_after_its_cards_were_built():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("b1", "implement"): lambda: marked(w, "A", "canceled")})

    report = drive(w, of_m(w), replans=w.replans())

    assert (report["completed"], run_rows(w)[-1]) == ([w.ids["a1"], w.ids["b1"]], "done")
    assert posted(w)[-1] == (w.ids["M"], ended(w, report, total=2))


@pytest.mark.parametrize("replanned", [
    pytest.param(True, id="with_replans"), pytest.param(False, id="without_replans"),
])
def test_a_run_on_a_merged_base_whose_board_did_not_change_writes_no_new_row(replanned: bool):
    w = two_stories_and_their_dependent()
    titles = {card: title for title, card in w.ids.items()}

    drive(w, of_m(w), replans=w.replans() if replanned else None)

    rows = [(titles.get(row["card_id"], row["card_id"]), row["status"]) for row in written(w, "story_upsert")]
    bases = [story.status for story in stored(w).stories if story.card_id == BASES_STORY_ID]
    assert (rows, run_rows(w)[-1], bases) == ([
        ("A", "pending"), ("B", "pending"), ("C", "pending"), ("A", "started"), ("A", "done"), ("B", "started"),
        ("B", "done"), (BASES_STORY_ID, "started"), ("C", "started"), ("C", "done"), (INTEGRATE_STORY_ID, "started"),
        (INTEGRATE_STORY_ID, "done"),
    ], "done", ["started"])
