import contextlib
import json
import sqlite3
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import DATA, fresh_sandbox
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Answers, Play, ScriptedAgent
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    TASK_PHASES,
    CardSeed,
    Wired,
    added,
    deleted,
    git,
    marked,
    retitled,
    wired,
)
from tests.modules.runs.builders import a_story_run, a_subtask_run
from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.comments import compose_base_failed, compose_escalated
from unlit.modules.runs.application.logic.in_hand_comments import (
    compose_canceled_while_running,
    compose_edited_while_running,
    compose_story_canceled_while_running,
)
from unlit.modules.runs.application.logic.merged_base import resolver_card_id
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.domain.errors import (
    BaseFailed,
    BoardError,
    BoardLockError,
    RecordsRefusedError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.resume import CARD_WORKFLOW, RunCheckpoint
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

S, J, DONE_STORY, CLOSED_MERGED, OTHER_STORY = "S", "J", "D", "C", "K"
OTHERS_OUTCOME = LaneOutcome(kind="done", story=OTHER_STORY, level=0)
PLAN_CHECKPOINT = "checkpoint 9 of s1"
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
VERIFIED = ("true",)
BLOCKED = Answers({"unresolved_blockers": ["b1"]})
"""The review that leaves a blocker, so its subtask's walk escalates."""
BLOCKED_DETAIL = (
    "phase 'review' gate 'review_blockers_gate' failed: blocked=review, detail=review left 1 unresolved blocker(s): b1"
)
STARTED = [("s1", "started"), (S, "started")]
"""What the lane writes as it starts its first subtask."""
Call = Callable[[], object]
Arrange = Callable[[Wired], object]


class CallingAgent(ScriptedAgent):
    """A scripted agent that calls `calls[n]`, when there is one, before it plays the launch that `n` others precede;
    what the call raises ends that launch, which is then not in `launches`. The launch that `dying` others precede exits
    1 once played."""

    def __init__(
        self,
        plays: Mapping[str, Sequence[Play]] | None = None,
        calls: Mapping[int, Call] | None = None,
        dying: int | None = None,
    ) -> None:
        super().__init__(plays)
        self.calls = dict(calls or {})
        self.dying = dying

    def play(self, argv: list[str], cwd: Path, stdout_path: Path) -> Any:
        launch = len(self.launches)
        self.calls.get(launch, lambda: None)()
        played = super().play(argv, cwd, stdout_path)
        return replace(played, exit_code=1) if launch == self.dying else played


class CallingClock(FakeClock):
    """A clock at `NOW` that calls `call` whenever it is read."""

    def __init__(self, call: Call) -> None:
        super().__init__(NOW)
        self.call = call

    def now(self) -> datetime:
        self.call()
        return super().now()


@dataclass(frozen=True)
class HeldLane:
    """The lanes of the stories of one recorded run, not started. `token` is the run's lease."""

    w: Wired
    service: LaneService
    plan: SupervisorPlan
    digest: str
    run_id: str
    token: str

    def run(
        self, stop: StopSignal, finished: dict[str, LaneOutcome], story: str = S, watch: PlanWatchService | None = None,
    ) -> str:
        """Run the lane of the story titled `story`, handing it `watch`."""
        [planned] = [each for each in self.plan.stories if each.id == self.w.ids[story]]
        return self.service.run(
            planned, plan=self.plan, repo_dir=self.w.repository, commands=list(VERIFIED), allow_no_verification=False,
            task_digest=self.digest, stop=stop, finished=finished, watch=watch,
        )

    def written(self) -> list[tuple[str, str]]:
        """The title and the status of each story and subtask row the store took for this run after its plan, in the
        order of its events; a merged base's resolver is `base <story's title>`, its story `bases`."""
        with self.w.app.run_store.connect() as connection:
            rows = connection.execute(
                "SELECT payload FROM events WHERE run_id = ? AND kind IN ('story_upsert', 'subtask_upsert')"
                " ORDER BY seq", (self.run_id,),
            ).fetchall()
        titles = titled(self.w)
        payloads = [json.loads(row["payload"]) for row in rows]
        return [(titles[each["card_id"]], each["status"]) for each in payloads if each["status"] != "pending"]

    def stored(self) -> dict[str, str]:
        """The title of each story and of each subtask with its status as the store holds it now."""
        titles = titled(self.w)
        run = self.w.run(self.run_id)
        assert run is not None
        return {titles[row.card_id]: row.status for story in run.stories for row in (story, *story.subtasks)}

    def root(self, story: str) -> RootPlan:
        return self.plan.roots[self.w.ids[story]]

    def tip(self, story: str) -> str:
        return self.plan.tips[self.w.ids[story]]


def titled(w: Wired) -> dict[str, str]:
    """The title of each seeded card by its id; a merged base's resolver card is `base <story's title>`, and the story
    it is recorded under `bases`."""
    titles = {card: title for title, card in w.ids.items()}
    return {**titles, **{resolver_card_id(card): f"base {title}" for card, title in titles.items()}, "bases": "bases"}


def a_board() -> Wired:
    """The program at `NOW` with the story `S` of the milestone `M` on its board, its subtask `s2` blocked by `s1`."""
    return a_board_of(
        [CardSeed("M"), CardSeed(S, parent="M"), CardSeed("s1", parent=S), CardSeed("s2", parent=S, blocked_by=["s1"])],
    )


def a_merged_board() -> Wired:
    """The program at `NOW` with the milestone `M` on its board: `b` (subtask `b1`), done, and `a` (subtask `a1`),
    open; `J` (subtask `j1`) blocked by `b` then `a`; `C`, done, blocked by `b` then `a`, with no subtasks; `D` (subtask
    `d1`), done, blocked by `a`."""
    return a_board_of([
        CardSeed("M"),
        CardSeed("b", parent="M", status="done"), CardSeed("b1", parent="b", status="done"),
        CardSeed("a", parent="M"), CardSeed("a1", parent="a"),
        CardSeed(J, parent="M", blocked_by=["b", "a"]), CardSeed("j1", parent=J),
        CardSeed(CLOSED_MERGED, parent="M", blocked_by=["b", "a"], status="done"),
        CardSeed(DONE_STORY, parent="M", blocked_by=["a"], status="done"), CardSeed("d1", parent=DONE_STORY, status="done"),
    ])


def a_board_of(cards: Sequence[CardSeed]) -> Wired:
    w = wired(cards=cards, now=NOW, uuids=SPREAD_UUIDS)
    w.app.ports.runs.records.locate(w.repository)
    return w


def finished_blockers(lane: HeldLane, *, stories: Collection[str] = ("a", "b"), conflict: bool = False) -> None:
    """The branch each of `stories` ends on, cut from `main` with one commit of its own file, or, with `conflict`, of
    the one file they all write."""
    repository = lane.w.repository
    for story in stories:
        git(repository, "checkout", "-q", "-b", lane.tip(story), "main")
        (repository / ("shared.txt" if conflict else f"{story}.txt")).write_text(f"{story}\n", encoding="utf-8")
        git(repository, "add", "--all")
        git(repository, "commit", "-q", "-m", f"finish {story}")
    git(repository, "checkout", "-q", "main")


def playing(
    w: Wired,
    plays: Mapping[str, Sequence[Play]] | None = None,
    calls: Mapping[int, Call] | None = None,
    dying: int | None = None,
) -> CallingAgent:
    """The agent `w` launches from now on."""
    agent = CallingAgent(plays, calls, dying)
    w.fakes.launcher.agent = agent
    return agent


def launch_at(subtask: str, phase: str) -> int:
    """How many launches precede the first one of `phase` of `subtask` in a lane whose every launch passes."""
    return ("s1", "s2").index(subtask) * len(TASK_PHASES) + TASK_PHASES.index(phase)


@contextlib.contextmanager
def held_lane(w: Wired, clock: Clock | None = None, resume: str | None = None) -> Iterator[HeldLane]:
    """The lanes of a fresh run of `M`, or of the run `resume` resumed, as the engine builds them: the run is held and
    its plan recorded in the real store. Its comments are queued at the time of `clock`, the program's clock when none
    is given."""
    pre = w.milestone_preflights().preflight(
        w.ids["M"], root=w.repository, base_branch="main", branch_prefix="m7", max_concurrent=3, commands=VERIFIED,
        resume_run_id=resume,
    )
    ports = w.app.ports.runs
    with w.engine().recorded(pre) as held:
        poster = RunCommentService(
            CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock if clock is None else clock,
            pre.run_id, held.token,
        )
        plan = supervisor_plan(
            pre.plan.stories, pre.levels, held.rows, branch_prefix="m7", base_branch="main", checkpoints=held.checkpoints,
        )
        w.fakes.commands.directories.update(str(row.worktree_path) for row in subtasks_of(w, plan).values())
        w.fakes.commands.directories.update(
            str(worktree_for(w.repository, root.branch)) for root in plan.roots.values() if root.kind == "merged"
        )
        digest = ports.steps.workflow_digests(None, None)["task"]
        yield HeldLane(w, w.lanes(pre.run_record, poster), plan, digest, pre.run_id, held.token)


def subtasks_of(w: Wired, plan: SupervisorPlan) -> dict[str, SubtaskRun]:
    """The planned row of each pending subtask by its title."""
    titles = titled(w)
    return {titles[card]: row for _, rows in plan.rows.values() for card, row in rows.items()}


def launched(w: Wired, agent: ScriptedAgent) -> list[tuple[str, str]]:
    """The subtask's title and the phase of each launch `agent` played, in order."""
    titles = titled(w)
    return [(titles[launch.brief.parent.parent.name], launch.phase) for launch in agent.launches]


def phases(subtask: str, names: Sequence[str] = TASK_PHASES) -> list[tuple[str, str]]:
    return [(subtask, phase) for phase in names]


def walked(subtask: str, status: str) -> list[tuple[str, str]]:
    """What the store takes when the walk of `subtask` ends `status`: the walk's row, then the lane's."""
    return [(subtask, status), (subtask, status)]


def outcome(
    w: Wired, kind: str, subtask: str | None = None, completed: Sequence[str] = (), *, story: str = S,
    level: int | None = 0, **fields: object,
) -> LaneOutcome:
    """The outcome of `story`, the story and its subtasks given by title."""
    return LaneOutcome(
        kind=kind, story=w.ids[story], level=level, subtask=None if subtask is None else w.ids[subtask],
        completed=tuple(w.ids[title] for title in completed), **fields,
    )


def test_a_clean_lane_drives_each_subtask_in_order_and_answers_its_tip():
    w = a_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        tip = lane.run(stop, finished)

    rows = subtasks_of(w, lane.plan)
    assert tip == rows["s2"].branch
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "done"),
    ]
    assert launched(w, agent) == [*phases("s1"), *phases("s2")]
    assert [(argv, cwd) for argv, cwd, _ in w.fakes.commands.calls] == [
        (["true"], str(rows["s1"].worktree_path)), (["true"], str(rows["s2"].worktree_path)),
    ]
    assert git(w.repository, "merge-base", rows["s1"].branch, tip) == git(w.repository, "rev-parse", rows["s1"].branch)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME, w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}
    assert finished[OTHER_STORY] is OTHERS_OUTCOME
    assert (stop.triggered, stop.primary) == (False, None)


def misreported(w: Wired, plan: SupervisorPlan, subtask: str, reported: str) -> str:
    """The warning of the review of `subtask` that answered the plan hash `reported`."""
    branch = subtasks_of(w, plan)[subtask].branch
    recorded = git(w.repository, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", branch).strip()
    return (
        f"phase 'review' gate 'plan_hash_gate_adapter' warned: review reported plan_hash {reported}, but docs_commit"
        f" recorded {recorded}; the recorded value is authoritative and the report is ignored (the plan file may have"
        " changed after its trailers were written)."
    )


def warned_lane(last_review: Mapping[str, object]) -> tuple[Wired, LaneOutcome, list[str]]:
    """The program and the outcome of a lane in a new sandbox whose `s1` review misreports its plan hash, whose first
    agent of `s2` dies once and whose `s2` review misreports its plan hash and answers `last_review`; and the three
    warnings of these, in order."""
    fresh_sandbox()
    w = a_board()
    reviews = [Answers({"plan_hash": "fffffff1"}), Answers({"plan_hash": "fffffff2", **last_review})]
    playing(w, {"review": reviews}, dying=launch_at("s2", "explore"))
    finished: dict[str, LaneOutcome] = {}
    with held_lane(w) as lane:
        try:
            lane.run(StopSignal(), finished)
        except LaneEscalated as escalated:
            finished[w.ids[S]] = escalated.outcome
    return w, finished[w.ids[S]], [
        misreported(w, lane.plan, "s1", "fffffff1"),
        "phase 'explore': attempt 1 ended harness_error (the harness exited 1); dispatching once more",
        misreported(w, lane.plan, "s2", "fffffff2"),
    ]


def test_the_warnings_of_every_drive_ride_on_the_outcome_in_order():
    w, done, warnings = warned_lane({})
    assert done == outcome(w, "done", completed=["s1", "s2"], warnings=tuple(warnings))

    w, escalated, until_the_blocker = warned_lane({"unresolved_blockers": ["b1"]})
    assert escalated == outcome(
        w, "escalated", "s2", completed=["s1"], failed_phase="review", detail=BLOCKED_DETAIL,
        warnings=tuple(until_the_blocker[:2]),
    )


def test_an_escalated_drive_escalates_at_its_phase_and_leaves_the_stop_alone():
    w = a_board()
    agent = playing(w, {"review": [BLOCKED]})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane, pytest.raises(LaneEscalated) as caught:
        lane.run(stop, finished)

    assert caught.value.outcome == outcome(w, "escalated", "s1", failed_phase="review", detail=BLOCKED_DETAIL)
    assert lane.written() == [*STARTED, *walked("s1", "escalated"), (S, "escalated")]
    assert lane.stored() == {S: "escalated", "s1": "escalated", "s2": "pending"}
    assert launched(w, agent) == phases("s1")
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_stopped_drive_parks_the_lane_without_triggering_the_stop():
    w = a_board()
    stop = StopSignal()
    agent = playing(w, calls={launch_at("s1", "review"): partial(stop.request, "pause")})
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane, pytest.raises(LaneStopped) as caught:
        lane.run(stop, finished)

    assert caught.value.outcome == outcome(w, "stopped", "s1", before_phase="verify")
    assert lane.written() == [*STARTED, *walked("s1", "stopped"), (S, "stopped")]
    assert lane.stored() == {S: "stopped", "s1": "stopped", "s2": "pending"}
    assert launched(w, agent) == phases("s1")
    assert (stop.requested, stop.primary) == ("pause", None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next():
    w = a_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w, clock=CallingClock(partial(stop.trigger, OTHER_STORY))) as lane, pytest.raises(LaneStopped) as caught:
        lane.run(stop, finished)

    assert caught.value.outcome == outcome(w, "stopped", "s2", completed=["s1"])
    assert caught.value.outcome.before_phase is None
    assert lane.written() == [*STARTED, *walked("s1", "done"), (S, "stopped")]
    assert lane.stored() == {S: "stopped", "s1": "done", "s2": "pending"}
    assert launched(w, agent) == phases("s1")
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def unlit(w: Wired, *args: str) -> None:
    """Run the command line of `w` in its repository, as a person does beside the run."""
    with contextlib.chdir(w.repository):
        result = CliRunner().invoke(w.app.cli, list(args), obj=w.app)
    assert result.exit_code == 0, result.output


def without_the_subtask(w: Wired) -> None:
    """The card `s1` deleted from the board."""
    unlit(w, "delete", w.ids["s1"])


def without_the_story(w: Wired) -> None:
    """The card `s1` moved out of its story, and the story deleted from the board."""
    unlit(w, "update", w.ids["s1"], "--parent", w.ids["M"])
    unlit(w, "delete", w.ids[S], "--cascade")


def without_checkpoints(w: Wired) -> None:
    """The store's checkpoints table replaced by one with none of its columns, which no read or write can use."""
    with w.app.run_store.connect() as connection:
        connection.execute("ALTER TABLE checkpoints RENAME TO lost_checkpoints")
        connection.execute("CREATE TABLE checkpoints (unusable TEXT)")
        connection.commit()


def losing_checkpoints_at(subtask: str) -> Arrange:
    """The store's checkpoints unusable once the first agent of `subtask` runs, so its walk cannot save its next turn."""
    return lambda w: playing(w, calls={launch_at(subtask, "explore"): partial(without_checkpoints, w)})


def test_a_lane_that_finds_the_stop_fired_drives_nothing():
    w = a_board()
    agent = playing(w)
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        without_the_subtask(w)
        with pytest.raises(LaneStopped) as caught:
            lane.run(stop, finished)

    assert caught.value.outcome == outcome(w, "stopped", "s1")
    assert lane.written() == [(S, "stopped")]
    assert launched(w, agent) == []
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


UNSAVED = "no such column: seq"
UNREAD = "lacks columns this unlit needs: checkpoints.agent"
NO_CARD = "no card, issue, or document with id"


def unrepaired(w: Wired, lane: HeldLane) -> tuple[str, ...]:
    """The warning of a repair that could not read the run of `lane` back, the store's checkpoints unusable."""
    with pytest.raises(RecordsRefusedError) as refused:
        w.run(lane.run_id)
    return (f"could not repair the marks of story {w.ids[S]}: RecordsRefusedError: {refused.value}",)


def s1_marked_started(w: Wired, lane: HeldLane) -> tuple[str, ...]:
    """The warning of the repair that wrote `in_progress` on `s1`, still `todo` on the board when it escalated."""
    return (f"re-applied the mark 'in_progress' on {w.ids['s1']}: the board said 'todo'",)


def nothing_repaired(w: Wired, lane: HeldLane) -> tuple[str, ...]:
    return ()


@pytest.mark.parametrize("arrange, error, message, before, subtask, completed, repaired", [
    pytest.param(losing_checkpoints_at("s1"), sqlite3.OperationalError, UNSAVED, STARTED, "s1", (), unrepaired,
                 id="the driver raises"),
    pytest.param(without_the_subtask, BoardError, f"{NO_CARD} {{s1}}", [], "s1", (), nothing_repaired,
                 id="the subtasks board read fails"),
    pytest.param(without_the_story, BoardError, f"{NO_CARD} {{S}}", [], "s1", (), s1_marked_started,
                 id="the storys board read fails"),
    pytest.param(without_checkpoints, RecordsRefusedError, UNREAD, STARTED, "s1", (), unrepaired,
                 id="the checkpoint read fails"),
    pytest.param(losing_checkpoints_at("s2"), sqlite3.OperationalError, UNSAVED,
                 [*STARTED, *walked("s1", "done"), ("s2", "started")], "s2", ("s1",), unrepaired,
                 id="the second subtasks driver raises"),
])
def test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message(
    arrange, error, message, before, subtask, completed, repaired,
):
    w = a_board()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        arrange(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, finished)

    cause = caught.value.__cause__
    assert type(cause) is error
    assert message.format_map(w.ids) in str(cause)
    assert caught.value.outcome == outcome(
        w, "escalated", subtask, completed, detail=f"{error.__name__}: {cause}", warnings=repaired(w, lane),
    )
    assert caught.value.outcome.failed_phase is None
    assert lane.written() == [*before, (subtask, "escalated"), (S, "escalated")]
    assert (stop.triggered, stop.primary) == (True, w.ids[S])
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def raising(error: BaseException) -> Call:
    def call() -> None:
        raise error

    return call


def test_a_keyboard_interrupt_from_the_driver_is_not_swallowed():
    interrupt = KeyboardInterrupt()
    w = a_board()
    playing(w, calls={launch_at("s1", "explore"): raising(interrupt)})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane, pytest.raises(KeyboardInterrupt) as caught:
        lane.run(stop, finished)

    assert caught.value is interrupt
    assert lane.written() == STARTED
    assert w.posts()["s1"] == []
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def killed_at(
    w: Wired, launch: int, story: str = S, *, before: Callable[[HeldLane], object] = lambda lane: None,
    calls: Mapping[int, Call] | None = None,
) -> str:
    """The id of a first run of `M` whose process died, a second ago, while the agent that `launch` others precede ran
    in the lane of `story`; `before` is called with the lanes first, and the agent makes `calls` on its way."""
    playing(w, calls={**(calls or {}), launch: raising(KeyboardInterrupt())})
    with held_lane(w) as lane:
        before(lane)
        with pytest.raises(KeyboardInterrupt):
            lane.run(StopSignal(), {}, story)
    w.fakes.clock.advance(1)
    return lane.run_id


def resumed_lines(body: str) -> list[str]:
    return [line for line in body.splitlines() if "resumed" in line]


AFRESH = ("explore", "implement", "review")
"""The agents of a walk from the first phase of a branch whose spec and plan are committed."""
NO_TURN = "reason = 'parked', agent = json_set(agent, '$.current_turn', NULL, '$.queue', json('[]'))"


@pytest.mark.parametrize("change, agents, resumed_at", [
    pytest.param(None, ("implement", "review"), "implement", id="a turn under the task digest"),
    pytest.param("UPDATE checkpoints SET digest = 'task-digest-0'", AFRESH, None, id="another digest"),
    pytest.param(f"UPDATE checkpoints SET {NO_TURN}", AFRESH, None, id="no turn left"),
    pytest.param("UPDATE checkpoints SET workflow = 'integrate'", AFRESH, None, id="only an integrate checkpoint"),
    pytest.param("DELETE FROM checkpoints", AFRESH, None, id="none"),
])
def test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh(change, agents, resumed_at):
    w = a_board()
    killed_at(w, launch_at("s1", "implement"))
    if change is not None:
        with w.app.run_store.connect() as connection:
            assert connection.execute(change).rowcount > 0
            connection.commit()
    agent = playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as held:
        lane = replace(held, plan=replace(held.plan, checkpoints={w.ids["s1"]: PLAN_CHECKPOINT}))
        tip = lane.run(StopSignal(), finished)

    [comment] = w.posts()["s1"]
    assert launched(w, agent) == [*phases("s1", agents), *phases("s2")]
    assert resumed_lines(comment) == ([] if resumed_at is None else [f"(resumed at {resumed_at})"])
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "done"),
    ]
    assert (tip, finished) == (
        subtasks_of(w, lane.plan)["s2"].branch, {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])},
    )


def open_checkpoint(w: Wired, card: str, workflow: str = CARD_WORKFLOW) -> RunCheckpoint:
    """The newest checkpoint of the card `card` under `workflow`, which is open."""
    found = w.app.ports.runs.records.latest_open_checkpoint(card, workflow)
    assert found is not None
    return found


def with_the_checkpoints_of_s1(w: Wired) -> None:
    """Every checkpoint of `s1` copied to `s2`, so each has an open one."""
    with w.app.run_store.connect() as connection:
        for row in connection.execute("SELECT * FROM checkpoints WHERE card_id = ?", (w.ids["s1"],)).fetchall():
            copied = {**dict(row), "card_id": w.ids["s2"]}
            connection.execute(
                f"INSERT INTO checkpoints ({', '.join(copied)}) VALUES ({', '.join('?' for _ in copied)})",
                tuple(copied.values()),
            )
        connection.commit()


def test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one():
    w = a_board()
    plans: list[RunCheckpoint] = []
    first = killed_at(w, launch_at("s1", "implement"), calls={
        launch_at("s1", "plan"): lambda: plans.append(open_checkpoint(w, w.ids["s1"])),
    })
    with_the_checkpoints_of_s1(w)
    agent = playing(w)
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as held:
        lane = replace(held, plan=replace(held.plan, checkpoints={w.ids["s1"]: plans[0]}, resuming=True))
        tip = lane.run(stop, finished)

    posts = w.posts()
    assert launched(w, agent) == [*phases("s1", ("validate_plan", "implement", "review")), *phases("s2")]
    assert [resumed_lines(body) for title in ("s1", "s2") for body in posts[title]] == [["(resumed at plan)"], []]
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "done"),
    ]
    assert (tip, finished) == (
        lane.tip(S), {w.ids[S]: outcome(w, "done", completed=["s1", "s2"], warnings=(
            f"phase 'plan' was not dispatched again: attempt 1 of run {first} had already succeeded (result reused)",
        ))},
    )
    assert (stop.triggered, stop.primary) == (False, None)


@pytest.mark.parametrize("broken", [
    pytest.param(lambda plan, ids: plan.roots.pop(ids[J]), id="a story missing from the roots"),
    pytest.param(lambda plan, ids: plan.tips.pop(ids["a"]), id="a blocker missing from the tips"),
    pytest.param(lambda plan, ids: plan.rows.pop(ids[J]), id="a story missing from the rows"),
])
def test_a_plan_missing_the_storys_entry_raises_key_error_before_anything_is_written(broken):
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        before = git(w.repository, "for-each-ref")
        broken(lane.plan, w.ids)
        with pytest.raises(KeyError):
            lane.run(stop, finished, J)

    assert (lane.written(), launched(w, agent), git(w.repository, "for-each-ref")) == ([], [], before)
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("story", [
    pytest.param(DONE_STORY, id="a done story on a tip root"),
    pytest.param(CLOSED_MERGED, id="a closed subtask-less story on a merged root"),
])
def test_a_story_with_nothing_left_answers_its_tip_and_does_nothing(story):
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        before = git(w.repository, "for-each-ref")
        answer = lane.run(stop, finished, story)

    assert answer == lane.tip(story)
    assert (lane.written(), launched(w, agent), git(w.repository, "for-each-ref")) == ([], [], before)
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


OTHER_CHECKPOINT = RunCheckpoint(
    run_id="20260930T080029Z-00000001", card_id="base-K", seq=0, workflow="integrate", digest="0" * 64, reason="parked",
    agent={},
)
"""A checkpoint no walk can continue: handed on, it would fail the base."""


def worktree_of(lane: HeldLane, story: str) -> Path:
    """The worktree of the merged base of `story`."""
    return worktree_for(lane.w.repository, lane.root(story).branch)


def holds(w: Wired, branch: str, *tips: str) -> bool:
    """Whether `branch` holds every commit each of `tips` ends on."""
    held = git(w.repository, "rev-list", branch).split()
    return all(git(w.repository, "rev-parse", tip).strip() in held for tip in tips)


def suites(w: Wired) -> list[str]:
    """The folder of each run of the verify command, in order."""
    return [cwd for _, cwd, _ in w.fakes.commands.calls]


def branches(w: Wired) -> list[str]:
    return git(w.repository, "for-each-ref", "--format=%(refname:short)", "refs/heads").split()


JOINED = [("j1", "started"), (J, "started"), *walked("j1", "done"), (J, "done")]
"""What the lane of `J` writes after its base is built."""
RESOLVING = [("bases", "started"), ("base J", "started")]
"""What the lane of `J` writes as it hands its base to the resolver."""


@pytest.mark.parametrize("parked, checkpoints, agents, written", [
    pytest.param(False, {}, [], [], id="no resolver checkpoint"),
    pytest.param(True, {"base-K": OTHER_CHECKPOINT}, [("base J", "resolve")], [*RESOLVING, ("base J", "done")],
                 id="the storys resolver checkpoint"),
    pytest.param(False, {"base-K": OTHER_CHECKPOINT}, [], [], id="only another cards resolver checkpoint"),
])
def test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask(
    parked, checkpoints, agents, written,
):
    w = a_merged_board()
    if parked:
        killed_at(w, 0, J, before=partial(finished_blockers, conflict=True))
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as held:
        if parked:
            card = resolver_card_id(w.ids[J])
            checkpoints = {**checkpoints, card: open_checkpoint(w, card, "integrate")}
        else:
            finished_blockers(held)
        lane = replace(held, plan=replace(held.plan, checkpoints=checkpoints))
        tip = lane.run(stop, finished, J)

    base, worktree = lane.root(J).branch, str(worktree_of(lane, J))
    joined = subtasks_of(w, lane.plan)["j1"]
    assert launched(w, agent) == [*agents, *phases("j1")]
    assert lane.written() == [*written, *JOINED]
    assert suites(w)[-2:] == [worktree, str(joined.worktree_path)]
    assert git(w.repository, "log", "--first-parent", "--format=%s", "-2", base).splitlines() == [
        f"Merge branch '{lane.tip('a')}' into {base}", "finish b",
    ]
    assert holds(w, base, lane.tip("b"), lane.tip("a")) and holds(w, tip, base)
    assert tip == lane.tip(J) == joined.branch
    assert finished == {
        OTHER_STORY: OTHERS_OUTCOME,
        w.ids[J]: outcome(w, "done", completed=["j1"], story=J, level=1, base=lane.root(J)),
    }
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base():
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        with pytest.raises(LaneStopped) as caught:
            lane.run(stop, finished, J)

    assert caught.value.outcome == outcome(w, "stopped", "j1", story=J, level=1)
    assert caught.value.outcome.base is None
    assert lane.written() == [(J, "stopped")]
    assert (launched(w, agent), suites(w), worktree_of(lane, J).exists()) == ([], [], False)
    assert lane.root(J).branch not in branches(w)
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


RED = a_result("1 failed", 1)
RED_DETAIL = "verification failed: true — exit 1 — 1 failed"


def red_base(lane: HeldLane, story: str) -> str:
    """The detail of a merged base of `story` whose suite answered `RED`."""
    return f"the merged base {lane.root(story).branch} failed its verification in {worktree_of(lane, story)}: {RED_DETAIL}"


def missing_tip(lane: HeldLane) -> str:
    """The detail of a merged base of `J` whose blocker `a` has no branch."""
    return (
        f"cannot build the merged base {lane.root(J).branch}: blocker tip {lane.tip('a')} does not exist in"
        f" {lane.w.repository}"
    )


def with_a_red_suite(w: Wired) -> None:
    w.fakes.commands.answers.append((["true"], RED))


@pytest.mark.parametrize("blockers, red, detail, cut", [
    pytest.param(("b",), False, missing_tip, False, id="a missing tip"),
    pytest.param(("a", "b"), True, partial(red_base, story=J), True, id="a red suite"),
])
def test_a_failed_base_escalates_the_story_at_base(blockers, red, detail, cut):
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane, stories=blockers)
        if red:
            with_a_red_suite(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, finished, J)

    assert caught.value.outcome == outcome(
        w, "escalated", story=J, level=1, failed_phase="base", detail=detail(lane),
    )
    assert (caught.value.outcome.subtask, caught.value.outcome.base) == (None, None)
    cause = caught.value.__cause__
    assert isinstance(cause, BaseFailed)
    assert (cause.detail, cause.stopped) == (detail(lane), False)
    assert (lane.written(), launched(w, agent)) == ([(J, "escalated")], [])
    assert (worktree_of(lane, J).exists(), suites(w)) == (cut, [str(worktree_of(lane, J))] if cut else [])
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def paused_at_the_resolver(w: Wired, stop: StopSignal, finished: dict[str, LaneOutcome]) -> tuple[HeldLane, LaneStopped]:
    """The lane of `J`, its blockers in conflict, with a pause of `stop` asked while its base's resolver ran; and what it
    raised."""
    playing(w, calls={0: partial(stop.request, "pause")})
    with held_lane(w) as lane:
        finished_blockers(lane, conflict=True)
        with pytest.raises(LaneStopped) as caught:
            lane.run(stop, finished, J)
    return lane, caught.value


def test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated():
    w = a_merged_board()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    lane, raised = paused_at_the_resolver(w, stop, finished)

    assert raised.outcome == outcome(w, "stopped", story=J, level=1)
    cause = raised.__cause__
    assert isinstance(cause, BaseFailed)
    assert cause.stopped is True
    assert lane.written() == [*RESOLVING, ("base J", "stopped"), (J, "stopped")]
    assert launched(w, w.fakes.launcher.agent) == [("base J", "resolve")]
    assert (stop.requested, stop.primary) == ("pause", None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask():
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        worktree_of(lane, J).parent.mkdir(parents=True, exist_ok=True)
        worktree_of(lane, J).write_text("not a worktree\n", encoding="utf-8")
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, finished, J)

    cause = caught.value.__cause__
    assert type(cause) is WorkflowStepError
    assert f"'{worktree_of(lane, J)}' already exists" in str(cause)
    assert caught.value.outcome == outcome(w, "escalated", story=J, level=1, detail=f"WorkflowStepError: {cause}")
    assert (caught.value.outcome.subtask, caught.value.outcome.failed_phase) == (None, None)
    assert (lane.written(), launched(w, agent)) == ([(J, "escalated")], [])
    assert (stop.triggered, stop.primary) == (True, w.ids[J])
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_an_escalation_after_the_base_keeps_the_base_on_its_outcome():
    w = a_merged_board()
    playing(w, {"review": [BLOCKED]})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, finished, J)

    assert caught.value.outcome == outcome(
        w, "escalated", "j1", story=J, level=1, failed_phase="review", detail=BLOCKED_DETAIL, base=lane.root(J),
    )
    assert lane.written() == [("j1", "started"), (J, "started"), *walked("j1", "escalated"), (J, "escalated")]
    assert holds(w, lane.root(J).branch, lane.tip("b"), lane.tip("a"))
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def reopened(lane: HeldLane, story: str) -> HeldLane:
    """`lane` with the closed story `story` of its plan open: one with no subtasks, which no preflight plans."""
    stories = tuple(
        replace(each, status="todo") if each.id == lane.w.ids[story] else each for each in lane.plan.stories
    )
    return replace(lane, plan=replace(lane.plan, stories=stories))


def test_an_open_subtask_less_merged_story_runs_the_base_only_lane():
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as held:
        lane = reopened(held, CLOSED_MERGED)
        finished_blockers(lane)
        tip = lane.run(stop, finished, CLOSED_MERGED)
        built = holds(w, lane.root(CLOSED_MERGED).branch, lane.tip("a"), lane.tip("b"))
        with_a_red_suite(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(StopSignal(), {}, CLOSED_MERGED)

    assert (tip, built) == (lane.tip(CLOSED_MERGED), True)
    assert (lane.written(), launched(w, agent)) == ([], [])
    assert suites(w) == [str(worktree_of(lane, CLOSED_MERGED))] * 2
    assert finished == {
        OTHER_STORY: OTHERS_OUTCOME,
        w.ids[CLOSED_MERGED]: outcome(w, "done", story=CLOSED_MERGED, level=None, base=lane.root(CLOSED_MERGED)),
    }
    assert caught.value.outcome == outcome(
        w, "escalated", story=CLOSED_MERGED, level=None, failed_phase="base", detail=red_base(lane, CLOSED_MERGED),
    )
    assert (stop.triggered, stop.primary) == (False, None)


def posted(w: Wired) -> dict[str, list[str]]:
    """The comments of each card that has one, by title."""
    return {title: bodies for title, bodies in w.posts().items() if bodies}


def done_comment(lane: HeldLane, subtask: str, resumed_at: str | None = None) -> str:
    """The done comment of a passing walk of `subtask`, read off its branch's real documents and commits."""
    branch = subtasks_of(lane.w, lane.plan)[subtask].branch
    slug = branch.removeprefix("m7/task-")
    plan_hash = git(lane.w.repository, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", branch).strip()
    return "\n".join([
        f"unlit · done · run {lane.run_id}",
        *([] if resumed_at is None else [f"(resumed at {resumed_at})"]),
        f"branch: {branch}",
        "commits: 2",
        f"Plan-Hash: {plan_hash}",
        f"spec: docs/superpowers/specs/{slug}.md",
        f"plan: docs/superpowers/plans/{slug}.md",
        "verified: `true`",
        "review findings fixed: 0",
        f"unlit-key: {lane.run_id}/{lane.w.ids[subtask]}/done",
    ])


def escalation_comment(lane: HeldLane, subtask: str, detail: str, reason: str) -> str:
    """The comment of `subtask` escalated at its review under the lease of `lane`."""
    return compose_escalated(
        run_id=lane.run_id, card_id=lane.w.ids[subtask], token=lane.token, failed_phase="review", detail=detail,
        reason=reason,
    ).body


def test_a_clean_lane_posts_one_done_comment_per_subtask_and_none_on_its_story():
    w = a_board()
    playing(w)

    with held_lane(w) as lane:
        lane.run(StopSignal(), {})

    assert posted(w) == {"s1": [done_comment(lane, "s1")], "s2": [done_comment(lane, "s2")]}


def test_an_escalated_drive_posts_one_escalation_comment_on_that_subtask_only():
    w = a_board()
    playing(w, {"review": [Answers({"unresolved_blockers": ["the suite is red", ""]})]})

    with held_lane(w) as lane, pytest.raises(LaneEscalated) as caught:
        lane.run(StopSignal(), {})

    detail = caught.value.outcome.detail
    assert posted(w) == {"s1": [escalation_comment(lane, "s1", detail, "the suite is red")]}
    body = posted(w)["s1"][0].splitlines()
    assert all(line in body for line in [
        "phase: review", f"detail: {detail}", 'reason: "the suite is red"', f"next: `unlit resume {lane.run_id}`",
    ])


def test_a_second_lease_escalating_at_the_same_phase_posts_a_second_comment():
    w = a_board()
    playing(w, {"review": [BLOCKED]})
    ends: list[dict[str, LaneOutcome]] = [{}, {}, {}]

    with held_lane(w) as first:
        for finished in ends[:2]:
            ended(first, finished)
    with held_lane(w, resume=first.run_id) as second:
        ended(second, ends[2])

    escalated = outcome(w, "escalated", "s1", failed_phase="review", detail=BLOCKED_DETAIL)
    assert [finished[w.ids[S]] for finished in ends] == [escalated] * 3
    assert (second.run_id, second.token == first.token) == (first.run_id, False)
    assert posted(w) == {"s1": [escalation_comment(lane, "s1", BLOCKED_DETAIL, "b1") for lane in (first, second)]}


def lost_its_branch(w: Wired, lane: HeldLane) -> None:
    """The worktree and the branch of `s1` removed, so a walk declines its checkpoint."""
    row = subtasks_of(w, lane.plan)["s1"]
    git(w.repository, "worktree", "remove", "--force", str(row.worktree_path))
    git(w.repository, "branch", "-D", row.branch)


@pytest.mark.parametrize("declined, resumed_at", [
    pytest.param(False, "review", id="resumed-at-review"),
    pytest.param(True, None, id="declined"),
])
def test_a_done_drive_resumed_at_a_phase_names_it_and_one_that_declined_its_checkpoint_does_not(declined, resumed_at):
    w = a_board()
    run_id = killed_at(w, launch_at("s1", "review"))
    agent = playing(w)

    with held_lane(w, resume=run_id) as lane:
        assert list(lane.plan.checkpoints) == [w.ids["s1"]]
        if declined:
            lost_its_branch(w, lane)
        lane.run(StopSignal(), {})

    assert launched(w, agent) == [*phases("s1", TASK_PHASES if declined else ("review",)), *phases("s2")]
    assert posted(w)["s1"] == [done_comment(lane, "s1", resumed_at)]


def test_a_failed_merged_base_posts_a_base_failed_comment_on_its_story():
    w = a_merged_board()

    with held_lane(w) as lane:
        finished_blockers(lane)
        with_a_red_suite(w)
        with pytest.raises(LaneEscalated):
            lane.run(StopSignal(), {}, J)

    comment = compose_base_failed(
        run_id=lane.run_id, story_id=w.ids[J], base_branch=lane.root(J).branch, detail=red_base(lane, J),
    )
    assert posted(w) == {J: [comment.body]}


def outbox(w: Wired) -> list[tuple[str, str]]:
    """The key and the state of each comment the store's outbox holds, in the order queued."""
    with w.app.run_store.connect() as connection:
        rows = connection.execute("SELECT key, state FROM board_comments ORDER BY rowid").fetchall()
    return [(row["key"], row["state"]) for row in rows]


def test_a_base_whose_resolver_a_stop_parked_posts_no_comment():
    w = a_merged_board()

    paused_at_the_resolver(w, StopSignal(), {})

    assert (posted(w), outbox(w)) == ({}, [])


def board_lock_refused(w: Wired) -> None:
    """The board's lock file replaced by a folder, so every take of the board's write lock is refused."""
    with contextlib.suppress(BoardLockError), w.app.ports.runs.board.write_lock(w.repository):
        pass
    [lock] = DATA.rglob("*.board.lock")
    if lock.is_file():
        lock.unlink()
        lock.mkdir()


def lock_refusal() -> str:
    [lock] = DATA.rglob("*.board.lock")
    return f"[Errno 21] Is a directory: '{lock}'"


def not_posted(lane: HeldLane, card: str, event: str) -> str:
    """The warning of the comment `event` the board's lock refused to the card titled `card`."""
    return (
        f"board comment {lane.run_id}/{lane.w.ids[card]}/{event} on card {lane.w.ids[card]} not posted (attempt 1 of 3),"
        f" will retry: {lock_refusal()}"
    )


def not_marked(phase: str) -> str:
    """The warning of a walk whose `phase` could not set its card's status."""
    return f"best-effort phase '{phase}' failed: BoardLockError: {lock_refusal()}"


DIED = "phase 'explore': attempt 1 ended harness_error (the harness exited 1); dispatching once more"


@pytest.mark.parametrize("review, story, warnings", [
    pytest.param([BLOCKED], S, lambda lane: (DIED, not_posted(lane, "s1", f"escalated:{lane.token}")), id="escalation"),
    pytest.param([], J, lambda lane: (not_posted(lane, J, "base-failed"),), id="base-failed"),
    pytest.param([], S, lambda lane: (
        DIED, not_posted(lane, "s1", "done"), not_marked("mark_in_progress"), not_marked("mark_done"),
        not_posted(lane, "s2", "done"), repair_refused(lane),
    ), id="done"),
])
def test_a_comment_the_board_refuses_is_a_warning_on_the_outcome(review, story, warnings):
    w = a_board() if story == S else a_merged_board()
    playing(w, {"review": review}, dying=0)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w, clock=CallingClock(partial(board_lock_refused, w))) as lane:
        if story == J:
            finished_blockers(lane)
            with_a_red_suite(w)
        ended(lane, finished, story)

    assert (finished[w.ids[story]].warnings, posted(w)) == (warnings(lane), {})
    assert {state for _, state in outbox(w)} == {"pending"}


def ended(lane: HeldLane, finished: dict[str, LaneOutcome], story: str = S) -> None:
    """Run the lane of `story` to its end, an escalation's outcome put in `finished` too."""
    try:
        lane.run(StopSignal(), finished, story)
    except LaneEscalated as escalated:
        finished[lane.w.ids[story]] = escalated.outcome


@pytest.mark.parametrize("review, recorded", [
    pytest.param([], [
        [*STARTED, *walked("s1", "done")],
        [*STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done")],
    ], id="done"),
    pytest.param([BLOCKED], [[*STARTED, *walked("s1", "escalated"), (S, "escalated")]], id="escalated"),
])
def test_the_outcome_is_recorded_before_its_comment_is_posted(review, recorded):
    w = a_board()
    playing(w, {"review": review})
    lanes: list[HeldLane] = []
    seen: list[tuple[list[tuple[str, str]], int]] = []

    def look() -> None:
        seen.append((lanes[0].written(), len(outbox(w))))

    with held_lane(w, clock=CallingClock(look)) as lane:
        lanes.append(lane)
        ended(lane, {})

    assert seen == [(written, queued) for queued, written in enumerate(recorded)]
    assert [state for _, state in outbox(w)] == ["posted"] * len(recorded)


def stored_by(statement: str, *values: object) -> Arrange:
    """`statement` run on the store with `values`, each read off the program first when it is callable."""
    def arrange(w: Wired) -> None:
        with w.app.run_store.connect() as connection:
            connection.execute(statement, tuple(value(w) if callable(value) else value for value in values))
            connection.commit()

    return arrange


def refusing(write: str) -> Arrange:
    """The store refusing every `write`, the event and the condition of a trigger."""
    return stored_by(f"CREATE TRIGGER refusal BEFORE {write} BEGIN SELECT RAISE(ABORT, 'the store is gone'); END")


UNREADABLE = stored_by(
    "INSERT INTO board_comments SELECT id, 'an earlier run', ?, 'old', CAST(x'ff' AS TEXT), 'pending', NULL, 0, '2026',"
    " NULL FROM projects",
    lambda w: w.ids["s1"],
)
"""A pending comment of `s1` from an earlier run whose text is not UTF-8, so no read of the pending ones succeeds."""


def test_a_comment_flush_failing_other_than_on_the_board_escalates_the_lane_with_no_phase():
    w = a_board()
    playing(w)

    with held_lane(w) as lane:
        UNREADABLE(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(StopSignal(), {})

    cause = caught.value.__cause__
    assert type(cause) is RecordsRefusedError
    assert "Could not decode to UTF-8 column 'body'" in str(cause)
    assert caught.value.outcome == outcome(w, "escalated", completed=["s1"], detail=f"RecordsRefusedError: {cause}")
    assert outbox(w) == [("old", "pending"), (f"{lane.run_id}/{w.ids['s1']}/done", "pending")]
    assert posted(w) == {}


@pytest.mark.parametrize("arrange, queued, on_the_board", [
    pytest.param(UNREADABLE, ["pending", "pending"], [], id="the done comment"),
    pytest.param(refusing("INSERT ON board_comments"), [], [], id="the done comment's queueing"),
    pytest.param(refusing("UPDATE ON board_comments"), ["pending"], ["s1"], id="the done comment's mark"),
])
def test_a_failure_after_a_subtask_is_recorded_done_leaves_it_done(arrange, queued, on_the_board):
    w = a_board()
    playing(w)

    with held_lane(w) as lane:
        arrange(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(StopSignal(), {})

    assert (caught.value.outcome.completed, caught.value.outcome.subtask) == ((w.ids["s1"],), None)
    assert lane.written() == [*STARTED, *walked("s1", "done"), (S, "escalated")]
    assert lane.stored() == {S: "escalated", "s1": "done", "s2": "pending"}
    assert ([state for _, state in outbox(w)], list(posted(w))) == (queued, on_the_board)


def test_a_story_row_failing_after_the_last_subtask_leaves_every_subtask_done():
    w = a_board()
    playing(w)

    with held_lane(w) as lane:
        refusing("UPDATE ON stories WHEN NEW.status = 'done'")(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(StopSignal(), {})

    assert caught.value.outcome == outcome(
        w, "escalated", completed=["s1", "s2"], detail="IntegrityError: the store is gone",
    )
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "escalated"),
    ]
    assert lane.stored() == {S: "escalated", "s1": "done", "s2": "done"}


def s1_moved_back(w: Wired) -> None:
    """The card `s1` moved back to `in_progress` on the board, as a person beside the run does."""
    unlit(w, "update", w.ids["s1"], "--status", "in_progress")


def s1_repaired(w: Wired) -> str:
    """The warning of the repair that wrote `done` again on `s1`, which the board said was `in_progress`."""
    return f"re-applied the mark 'done' on {w.ids['s1']}: the board said 'in_progress'"


def warning_events(lane: HeldLane) -> list[tuple[str, str | None, str | None]]:
    """The code, the story and the card of each `warning` event of the run of `lane`, in order."""
    with lane.w.app.run_store.connect() as connection:
        rows = connection.execute(
            "SELECT story_id, card_id, payload FROM events WHERE run_id = ? AND kind = 'warning' ORDER BY seq",
            (lane.run_id,),
        ).fetchall()
    return [(json.loads(row["payload"])["code"], row["story_id"], row["card_id"]) for row in rows]


def test_a_done_lane_re_applies_a_missed_done_mark_and_warns():
    w = a_board()
    playing(w, calls={launch_at("s2", "explore"): partial(s1_moved_back, w)})
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        tip = lane.run(stop, finished)

    assert tip == lane.tip(S)
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"], warnings=(s1_repaired(w),))}
    assert w.statuses()["s1"] == "done"
    assert warning_events(lane) == [("mark_repaired", w.ids[S], w.ids["s1"])]
    assert (stop.triggered, stop.primary) == (False, None)


def test_an_escalated_lane_re_applies_marks_and_its_outcome_carries_the_warnings():
    w = a_board()
    playing(w, {"review": [Answers({}), BLOCKED]}, calls={launch_at("s2", "explore"): partial(s1_moved_back, w)})
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane, pytest.raises(LaneEscalated) as caught:
        lane.run(stop, finished)

    assert caught.value.outcome == outcome(
        w, "escalated", "s2", completed=["s1"], failed_phase="review", detail=BLOCKED_DETAIL,
        warnings=(s1_repaired(w),),
    )
    assert str(caught.value) == f"story {w.ids[S]} escalated at {w.ids['s2']}: {BLOCKED_DETAIL}"
    assert w.statuses()["s1"] == "done"
    assert warning_events(lane) == [("mark_repaired", w.ids[S], w.ids["s1"])]
    assert (stop.triggered, stop.primary, finished) == (False, None, {})


def test_a_stopped_lane_re_applies_marks():
    w = a_board()
    agent = playing(w)
    stop = StopSignal()

    def between_the_subtasks() -> None:
        s1_moved_back(w)
        stop.trigger(OTHER_STORY)

    with held_lane(w, clock=CallingClock(between_the_subtasks)) as lane, pytest.raises(LaneStopped) as caught:
        lane.run(stop, {})

    assert caught.value.outcome == outcome(w, "stopped", "s2", completed=["s1"], warnings=(s1_repaired(w),))
    assert launched(w, agent) == phases("s1")
    assert w.statuses()["s1"] == "done"
    assert warning_events(lane) == [("mark_repaired", w.ids[S], w.ids["s1"])]
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)


def test_a_lane_with_nothing_missed_writes_nothing_and_warns_nothing():
    w = a_board()
    playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    assert finished[w.ids[S]].warnings == ()
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "done"),
    ]
    assert warning_events(lane) == []
    assert w.statuses() == {"M": "done", S: "done", "s1": "done", "s2": "done"}


def test_a_story_with_nothing_left_runs_no_repair():
    w = a_merged_board()
    agent = playing(w)
    records = w.app.ports.runs.records

    with held_lane(w) as lane:
        unlit(w, "update", w.ids["d1"], "--status", "in_progress")
        records.record_story(a_story_run(w.ids[DONE_STORY], [a_subtask_run(w.ids["d1"], "done")]))
        records.record_subtask(w.ids[DONE_STORY], a_subtask_run(w.ids["d1"], "done"))
        answer = lane.run(StopSignal(), {}, DONE_STORY)

    assert (answer, launched(w, agent)) == (lane.tip(DONE_STORY), [])
    assert w.statuses()["d1"] == "in_progress"
    assert warning_events(lane) == []


def repair_refused(lane: HeldLane) -> str:
    """The warning of a repair of the story `S` whose write the board's refused lock stopped."""
    return f"could not repair the marks of story {lane.w.ids[S]}: BoardLockError: {lock_refusal()}"


def test_a_repair_the_board_refuses_keeps_the_lane_done_with_a_warning():
    w = a_board()
    playing(w)
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w, clock=CallingClock(partial(board_lock_refused, w))) as lane:
        tip = lane.run(stop, finished)

    assert tip == lane.tip(S)
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"], warnings=(
        not_posted(lane, "s1", "done"), not_marked("mark_in_progress"), not_marked("mark_done"),
        not_posted(lane, "s2", "done"), repair_refused(lane),
    ))}
    assert lane.stored() == {S: "done", "s1": "done", "s2": "done"}
    assert w.statuses()["s2"] == "todo"
    assert warning_events(lane) == []
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_resumed_lane_re_applies_the_mark_of_a_subtask_an_earlier_run_finished():
    w = a_board()
    run_id = killed_at(w, launch_at("s2", "explore"))
    agent = playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w, resume=run_id) as lane:
        s1_moved_back(w)
        lane.run(StopSignal(), finished)

    assert launched(w, agent) == phases("s2")
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s2"], warnings=(s1_repaired(w),))}
    assert w.statuses()["s1"] == "done"
    assert warning_events(lane) == [("mark_repaired", w.ids[S], w.ids["s1"])]


def test_a_story_row_failing_after_the_repair_runs_no_second_repair():
    w = a_board()
    playing(w)

    with held_lane(w, clock=CallingClock(partial(board_lock_refused, w))) as lane:
        refusing("UPDATE ON stories WHEN NEW.status = 'done'")(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(StopSignal(), {})

    assert caught.value.outcome.detail == "IntegrityError: the store is gone"
    assert caught.value.outcome.warnings == (
        not_posted(lane, "s1", "done"), not_marked("mark_in_progress"), not_marked("mark_done"),
        not_posted(lane, "s2", "done"), repair_refused(lane),
    )


REWORDED = "the card split off its second half"
"""A description `s1` is given after its first run saved checkpoints for the seeded text (no description)."""
NO_CARD = "UPDATE checkpoints SET agent = json_remove(agent, '$.context_pool.items[0].content.card_details')"
"""Every checkpoint's saved card removed from its `subtask` item, the first item of its pool."""


STALE = "stale_checkpoint_dropped"
EDITED = "card_edited_while_running"


def notices(lane: HeldLane, code: str) -> list[dict[str, Any]]:
    """The payload of each `warning` event of the run of `lane` whose code is `code`, in order."""
    with lane.w.app.run_store.connect() as connection:
        rows = connection.execute(
            "SELECT payload FROM events WHERE run_id = ? AND kind = 'warning' ORDER BY seq", (lane.run_id,),
        ).fetchall()
    payloads = [json.loads(row["payload"]) for row in rows]
    return [each for each in payloads if each["code"] == code]


def dropped(w: Wired, checkpoint: RunCheckpoint, *fields: str) -> dict[str, object]:
    """The payload of the notice that dropped `checkpoint` of `s1`, saved for another text of `fields`."""
    return {
        "code": "stale_checkpoint_dropped",
        "text": f"dropped checkpoint {checkpoint.seq} of card {w.ids['s1']}: it was saved for another"
                f" {' and '.join(fields)}; the walk starts afresh",
        "fields": list(fields),
    }


def branch_recreated(w: Wired) -> str:
    """The warning of the `docs_commit` that set aside the branch of `s1`, which held only the commits of the plan of
    the older text, under its one `refs/unlit/stale/` ref and cut it again from the base."""
    [preserved] = git(w.repository, "for-each-ref", "--format=%(refname)", "refs/unlit/stale").split()
    return (
        "phase 'docs_commit' gate 'stale_branch_gate' warned: branch held only commits of an older plan; preserved at"
        f" {preserved} and recreated from the base"
    )


def test_a_checkpoint_saved_for_another_description_is_not_continued():
    w = a_board()
    killed_at(w, launch_at("s1", "implement"))
    saved = open_checkpoint(w, w.ids["s1"])
    unlit(w, "update", w.ids["s1"], "--description", REWORDED)
    agent = playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    [comment] = w.posts()["s1"]
    assert launched(w, agent) == [*phases("s1"), *phases("s2")]
    assert resumed_lines(comment) == []
    assert warning_events(lane) == [("stale_checkpoint_dropped", w.ids[S], w.ids["s1"])]
    assert notices(lane, STALE) == [dropped(w, saved, "description")]
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"], warnings=(branch_recreated(w),))}


def test_a_resume_starts_a_reworded_card_afresh_and_records_why():
    w = a_board()
    plans: list[RunCheckpoint] = []
    killed_at(w, launch_at("s1", "implement"), calls={
        launch_at("s1", "plan"): lambda: plans.append(open_checkpoint(w, w.ids["s1"])),
    })
    unlit(w, "update", w.ids["s1"], "--title", "s1, its first half")
    agent = playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as held:
        lane = replace(held, plan=replace(held.plan, checkpoints={w.ids["s1"]: plans[0]}, resuming=True))
        lane.run(StopSignal(), finished)

    [comment] = w.posts()["s1"]
    assert launched(w, agent) == [*phases("s1"), *phases("s2")]
    assert resumed_lines(comment) == []
    assert notices(lane, STALE) == [dropped(w, plans[0], "title")]
    assert warning_events(lane) == [("stale_checkpoint_dropped", w.ids[S], w.ids["s1"])]
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}


@pytest.mark.parametrize("touch", [
    pytest.param(lambda w: unlit(w, "update", w.ids["s1"], "--title", "s1"), id="its own title written again"),
    pytest.param(lambda w: unlit(w, "update", w.ids[S], "--description", "the story grew"), id="its story reworded"),
])
def test_a_checkpoint_of_the_same_text_is_continued_as_before(touch):
    w = a_board()
    killed_at(w, launch_at("s1", "implement"))
    touch(w)
    agent = playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    [comment] = w.posts()["s1"]
    assert launched(w, agent) == [*phases("s1", ("implement", "review")), *phases("s2")]
    assert resumed_lines(comment) == ["(resumed at implement)"]
    assert notices(lane, STALE) == []
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}


def test_a_checkpoint_that_holds_no_card_is_continued_as_before():
    w = a_board()
    killed_at(w, launch_at("s1", "implement"))
    stored_by(NO_CARD)(w)
    unlit(w, "update", w.ids["s1"], "--description", REWORDED)
    agent = playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    [comment] = w.posts()["s1"]
    assert launched(w, agent) == [*phases("s1", ("implement", "review")), *phases("s2")]
    assert resumed_lines(comment) == ["(resumed at implement)"]
    assert notices(lane, STALE) == []
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}


def watching(lane: HeldLane) -> PlanWatchService:
    """A watch over the real board of `lane`, holding `M` as the board gives it now, as the plan of `lane` was made."""
    board = lane.w.app.ports.runs.board
    return PlanWatchService(board, lane.w.repository, board.tree(lane.w.ids["M"], repo_dir=lane.w.repository))


def with_s3(w: Wired) -> None:
    """A subtask `s3` added under `S`: pending work the plan does not hold."""
    added(w, [CardSeed("s3", parent=S)])


def without_s2(w: Wired) -> None:
    """The card `s2` deleted from the board."""
    deleted(w, "s2")


def renamed_s1_and_canceled_s2(w: Wired) -> None:
    """The card `s1` retitled and the card `s2` marked `canceled`."""
    retitled(w, "s1", "s1 renamed")
    marked(w, "s2", "canceled")


def test_a_lane_whose_board_changed_stops_before_its_next_card():
    w = a_board()
    agent = playing(w, calls={launch_at("s1", "implement"): partial(with_s3, w)})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        watch = watching(lane)
        with pytest.raises(LaneStopped) as caught:
            lane.run(stop, finished, watch=watch)

    assert caught.value.outcome == outcome(w, "stopped", "s2", completed=["s1"])
    assert caught.value.outcome.before_phase is None
    assert lane.written() == [*STARTED, *walked("s1", "done")]
    assert lane.stored() == {S: "started", "s1": "done", "s2": "pending"}
    assert launched(w, agent) == phases("s1")
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}
    assert posted(w) == {"s1": [done_comment(lane, "s1")]}
    assert (watch.asked, watch.taken) == (True, frozenset({w.ids["s1"]}))


@pytest.mark.parametrize("change, stopping, tail, triggered, asked", [
    pytest.param(with_s3, True, [(S, "stopped")], (True, OTHER_STORY), False, id="after the stop"),
    pytest.param(without_s2, False, [], (False, None), True, id="before the card read"),
])
def test_the_watch_is_asked_after_the_stop_and_before_the_card_is_read(change, stopping, tail, triggered, asked):
    w = a_board()
    agent = playing(w, calls={launch_at("s1", "implement"): partial(change, w)})
    stop = StopSignal()
    clock = CallingClock(partial(stop.trigger, OTHER_STORY)) if stopping else None

    with held_lane(w, clock=clock) as lane:
        watch = watching(lane)
        with pytest.raises(LaneStopped) as caught:
            lane.run(stop, {}, watch=watch)

    ended = caught.value.outcome
    assert (ended.kind, ended.subtask, ended.before_phase, ended.completed) == (
        "stopped", w.ids["s2"], None, (w.ids["s1"],),
    )
    assert lane.written() == [*STARTED, *walked("s1", "done"), *tail]
    assert (stop.triggered, stop.primary) == triggered
    assert launched(w, agent) == phases("s1")
    assert (watch.asked, watch.taken) == (asked, frozenset({w.ids["s1"]}))


def test_a_card_in_hand_is_driven_to_its_end_whatever_the_board_says():
    w = a_board()
    agent = playing(w, calls={
        launch_at("s1", "implement"): partial(with_s3, w),
        launch_at("s1", "review"): partial(renamed_s1_and_canceled_s2, w),
    })

    with held_lane(w) as lane:
        watch = watching(lane)
        with pytest.raises(LaneStopped) as caught:
            lane.run(StopSignal(), {}, watch=watch)

    assert launched(w, agent) == phases("s1")
    assert lane.written() == [*STARTED, *walked("s1", "done")]
    assert lane.stored()["s1"] == "done"
    assert posted(w)["s1"] == [done_comment(lane, "s1"), review_comment(lane, ["title"], "s1 renamed", None)]
    assert (caught.value.outcome.kind, caught.value.outcome.subtask) == ("stopped", w.ids["s2"])


def reads_seen(w: Wired, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    """Each `roots`, `tree` and `show` the real board of `w` is asked from now on, in order, with the title of the card
    asked for (`""` for `roots`)."""
    board = w.app.ports.runs.board
    titles = titled(w)
    seen: list[tuple[str, str]] = []

    def seeing(name: str) -> Callable[..., Any]:
        real = getattr(board, name)

        def read(*args: Any, **given: Any) -> Any:
            seen.append((name, titles[args[0]] if args else ""))
            return real(*args, **given)

        return read

    for name in ("roots", "tree", "show"):
        monkeypatch.setattr(board, name, seeing(name))
    return seen


def test_a_lane_with_no_watch_reads_only_each_card_and_its_story_and_drives_the_plan_it_was_given(
    monkeypatch: pytest.MonkeyPatch,
):
    w = a_board()
    agent = playing(w, calls={launch_at("s1", "implement"): partial(with_s3, w)})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        seen = reads_seen(w, monkeypatch)
        tip = lane.run(stop, finished)

    assert seen == [
        ("show", "s1"), ("show", S), ("show", "s1"), ("show", S),
        ("show", "s2"), ("show", S), ("show", "s2"), ("show", S),
        ("show", "s1"), ("show", "s2"),
    ]
    assert tip == subtasks_of(w, lane.plan)["s2"].branch
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "done"),
    ]
    assert launched(w, agent) == [*phases("s1"), *phases("s2")]
    assert finished == {OTHER_STORY: OTHERS_OUTCOME, w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_board_error_of_the_pick_ends_the_lane_as_one_of_the_card_read():
    w = a_board()
    agent = playing(w, calls={launch_at("s1", "implement"): partial(deleted, w, "M")})
    stop = StopSignal()

    with held_lane(w) as lane:
        watch = watching(lane)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, {}, watch=watch)

    ended = caught.value.outcome
    written = lane.written()
    assert (ended.kind, ended.subtask, ended.failed_phase) == ("escalated", w.ids["s2"], None)
    assert str(ended.detail).startswith("BoardError: ")
    assert isinstance(caught.value.__cause__, BoardError)
    assert written[-2:] == [("s2", "escalated"), (S, "escalated")]
    assert ("s2", "started") not in written
    assert (stop.triggered, stop.primary) == (True, w.ids[S])
    assert launched(w, agent) == phases("s1")


def test_a_story_whose_first_card_is_finished_does_not_build_its_merged_base_again():
    w = a_board_of([
        CardSeed("M"),
        CardSeed("b", parent="M", status="done"), CardSeed("b1", parent="b", status="done"),
        CardSeed("a", parent="M"), CardSeed("a1", parent="a"),
        CardSeed(J, parent="M", blocked_by=["b", "a"]), CardSeed("j1", parent=J, status="done"),
        CardSeed("j2", parent=J, blocked_by=["j1"]),
        CardSeed(CLOSED_MERGED, parent="M", blocked_by=["b", "a"], status="done"),
        CardSeed(DONE_STORY, parent="M", blocked_by=["a"], status="done"), CardSeed("d1", parent=DONE_STORY, status="done"),
    ])
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        base = lane.root(J).branch
        joined = subtasks_of(w, lane.plan)["j2"]
        git(w.repository, "branch", base, lane.tip("b"))
        git(w.repository, "checkout", "-q", "-b", joined.base_branch, base)
        (w.repository / "j1.txt").write_text("j1\n", encoding="utf-8")
        git(w.repository, "add", "--all")
        git(w.repository, "commit", "-q", "-m", "finish j1")
        git(w.repository, "checkout", "-q", "main")
        built = git(w.repository, "rev-parse", base)
        tip = lane.run(stop, finished, J)

    assert git(w.repository, "rev-parse", base) == built
    assert not worktree_of(lane, J).exists()
    assert launched(w, agent) == phases("j2")
    assert suites(w) == [str(joined.worktree_path)]
    assert lane.written() == [("j2", "started"), (J, "started"), *walked("j2", "done"), (J, "done")]
    assert holds(w, tip, joined.base_branch) and tip == joined.branch
    assert finished == {OTHER_STORY: OTHERS_OUTCOME, w.ids[J]: outcome(w, "done", completed=["j2"], story=J, level=1)}
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_lane_stops_before_its_merged_base_when_the_board_changed():
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        watch = watching(lane)
        added(w, [CardSeed("j2", parent=J)])
        with pytest.raises(LaneStopped) as caught:
            lane.run(stop, finished, J, watch=watch)

    assert caught.value.outcome == outcome(w, "stopped", "j1", story=J, level=1)
    assert (caught.value.outcome.base, caught.value.outcome.before_phase) == (None, None)
    assert lane.written() == []
    assert (launched(w, agent), suites(w), worktree_of(lane, J).exists()) == ([], [], False)
    assert lane.root(J).branch not in branches(w)
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}
    assert (watch.asked, watch.taken) == (True, frozenset())


@pytest.mark.parametrize("stopping, written, triggered, taken", [
    pytest.param(False, JOINED, (False, None), ("j1",), id="an unchanged board builds the base"),
    pytest.param(True, [(J, "stopped")], (True, OTHER_STORY), (), id="a triggered stop wins over a changed board"),
])
def test_the_watch_is_asked_before_the_merged_base_after_the_stop(stopping, written, triggered, taken):
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    if stopping:
        stop.trigger(OTHER_STORY)

    with held_lane(w) as lane:
        finished_blockers(lane)
        watch = watching(lane)
        if stopping:
            added(w, [CardSeed("j2", parent=J)])
        with pytest.raises(LaneStopped) if stopping else contextlib.nullcontext():
            lane.run(stop, {}, J, watch=watch)

    assert lane.written() == written
    assert launched(w, agent) == ([] if stopping else phases("j1"))
    assert (lane.root(J).branch in branches(w)) is not stopping
    assert (stop.triggered, stop.primary) == triggered
    assert (watch.asked, watch.taken) == (False, frozenset(w.ids[each] for each in taken))


def test_a_board_error_of_the_pick_before_the_base_escalates_the_story_with_no_subtask():
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()

    with held_lane(w) as lane:
        finished_blockers(lane)
        watch = watching(lane)
        deleted(w, "M")
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, {}, J, watch=watch)

    ended = caught.value.outcome
    assert (ended.kind, ended.subtask, ended.failed_phase, ended.base) == ("escalated", None, None, None)
    assert str(ended.detail).startswith("BoardError: ")
    assert isinstance(caught.value.__cause__, BoardError)
    assert lane.written() == [(J, "escalated")]
    assert (launched(w, agent), suites(w), worktree_of(lane, J).exists()) == ([], [], False)
    assert lane.root(J).branch not in branches(w)
    assert (stop.triggered, stop.primary) == (True, w.ids[J])


def edited_notice(w: Wired, *fields: str) -> dict[str, object]:
    """The payload of the notice that flags `s1`, whose `fields` changed while it was built."""
    return {
        "code": EDITED,
        "text": (
            f"card {w.ids['s1']} was edited while it was built: its {' and '.join(fields)} changed; it needs review"
        ),
        "fields": list(fields),
    }


def review_comment(lane: HeldLane, fields: Sequence[str], title: str, description: str | None) -> str:
    """The review comment of `s1` under the run of `lane`, its `fields` changed and its text now `title` and
    `description`."""
    return compose_edited_while_running(
        run_id=lane.run_id, card_id=lane.w.ids["s1"], fields=fields, title=title, description=description,
    ).body


def reworded(w: Wired) -> None:
    """The description of `s1` set to `REWORDED`, as a person beside the run does."""
    unlit(w, "update", w.ids["s1"], "--description", REWORDED)


def renamed_and_reworded(w: Wired) -> None:
    """The title of `s1` set to `s1 renamed` and its description to `REWORDED` in one `update`."""
    unlit(w, "update", w.ids["s1"], "--title", "s1 renamed", "--description", REWORDED)


def emptied(w: Wired) -> None:
    """The description of `s1`, which it had none of, set to the empty text."""
    unlit(w, "update", w.ids["s1"], "--description", "")


def untouched(w: Wired) -> None:
    """Nothing changed on the board."""


@pytest.mark.parametrize("change, fields, title", [
    pytest.param(reworded, ("description",), "s1", id="description"),
    pytest.param(renamed_and_reworded, ("title", "description"), "s1 renamed", id="title and description"),
])
def test_a_card_edited_while_it_runs_ends_done_and_is_flagged_for_review(change, fields, title):
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(change, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    assert lane.stored()["s1"] == "done"
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}
    assert posted(w)["s1"] == [done_comment(lane, "s1"), review_comment(lane, fields, title, REWORDED)]
    assert notices(lane, EDITED) == [edited_notice(w, *fields)]
    assert warning_events(lane) == [(EDITED, w.ids[S], w.ids["s1"])]
    assert posted(w)["s2"] == [done_comment(lane, "s2")]


@pytest.mark.parametrize("change", [
    pytest.param(untouched, id="untouched"),
    pytest.param(emptied, id="no description to an empty one"),
])
def test_an_untouched_card_gets_no_flag_and_no_notice(change):
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(change, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    assert posted(w) == {"s1": [done_comment(lane, "s1")], "s2": [done_comment(lane, "s2")]}
    assert notices(lane, EDITED) == []
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}
    assert not any(each.startswith("could not read") for each in finished[w.ids[S]].warnings)


def test_an_escalated_card_is_not_read_again():
    w = a_board()
    playing(w, {"review": [BLOCKED]}, calls={launch_at("s1", "implement"): partial(reworded, w)})

    with held_lane(w) as lane, pytest.raises(LaneEscalated) as caught:
        lane.run(StopSignal(), {})

    escalated = caught.value.outcome
    assert (escalated.kind, escalated.subtask, escalated.failed_phase, escalated.detail) == (
        "escalated", w.ids["s1"], "review", BLOCKED_DETAIL,
    )
    assert posted(w) == {"s1": [escalation_comment(lane, "s1", BLOCKED_DETAIL, "b1")]}
    assert notices(lane, EDITED) == []


def test_a_review_comment_the_board_refuses_is_queued_after_the_done_comment():
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(reworded, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w, clock=CallingClock(partial(board_lock_refused, w))) as lane:
        ended(lane, finished)

    review = compose_edited_while_running(
        run_id=lane.run_id, card_id=w.ids["s1"], fields=["description"], title="s1", description=REWORDED,
    )
    assert outbox(w)[:2] == [(f"{lane.run_id}/{w.ids['s1']}/done", "pending"), (review.key, "pending")]
    event = review.key.removeprefix(f"{lane.run_id}/{w.ids['s1']}/")
    assert not_posted(lane, "s1", event) in finished[w.ids[S]].warnings
    assert notices(lane, EDITED) == [edited_notice(w, "description")]


@pytest.mark.parametrize("change, unread", [
    pytest.param(without_the_subtask, "s1", id="the card"),
    pytest.param(without_the_story, S, id="the story"),
])
def test_a_board_that_cannot_be_read_after_the_walk_is_a_warning_and_the_card_stays_done(change, unread):
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(change, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        ended(lane, finished)

    with pytest.raises(BoardError) as gone:
        w.app.ports.runs.board.show(w.ids[unread], repo_dir=w.repository)
    end = finished[w.ids[S]]
    assert [each for each in end.warnings if each.startswith("could not read")] == [
        f"could not read {w.ids['s1']} again after its walk: {gone.value}",
    ]
    assert lane.stored()["s1"] == "done"
    assert w.ids["s1"] in end.completed
    assert end.subtask != w.ids["s1"]
    keys = [key for key, _ in outbox(w)]
    assert f"{lane.run_id}/{w.ids['s1']}/done" in keys
    assert not any("/edited:" in key for key in keys)
    assert notices(lane, EDITED) == []


def test_a_card_deleted_before_its_escalation_is_not_read_again():
    w = a_board()
    playing(w, {"review": [BLOCKED]}, calls={launch_at("s1", "implement"): partial(without_the_subtask, w)})

    with held_lane(w) as lane, pytest.raises(LaneEscalated) as caught:
        lane.run(StopSignal(), {})

    escalated = caught.value.outcome
    assert (escalated.kind, escalated.subtask, escalated.failed_phase, escalated.detail) == (
        "escalated", w.ids["s1"], "review", BLOCKED_DETAIL,
    )
    assert not any(each.startswith("could not read") for each in escalated.warnings)
    assert [key for key, _ in outbox(w)] == [f"{lane.run_id}/{w.ids['s1']}/escalated:{lane.token}"]
    assert notices(lane, EDITED) == []


CANCELED = "card_canceled_while_running"


def s1_branch(lane: HeldLane) -> str:
    """The branch the run of `lane` builds `s1` on, as its plan stores it."""
    return subtasks_of(lane.w, lane.plan)["s1"].branch


def canceled_notice(lane: HeldLane, status: str) -> dict[str, object]:
    """The payload of the notice that says `s1` went `status` while it was built."""
    branch = s1_branch(lane)
    return {
        "code": CANCELED,
        "text": (
            f"card {lane.w.ids['s1']} went {status} while it was built: it was finished and its work is kept on branch"
            f" {branch}"
        ),
        "status": status,
        "branch": branch,
    }


def canceled_comment(lane: HeldLane, status: str) -> str:
    """The comment of `s1`, gone `status` while the run of `lane` built it."""
    return compose_canceled_while_running(
        run_id=lane.run_id, card_id=lane.w.ids["s1"], status=status, branch=s1_branch(lane),
    ).body


def s1_canceled(w: Wired) -> None:
    """The card `s1` marked `canceled`, as a person beside the run does."""
    marked(w, "s1", "canceled")


def s1_archived(w: Wired) -> None:
    """The card `s1` marked `archived`, as a person beside the run does."""
    marked(w, "s1", "archived")


def reworded_then_canceled(w: Wired) -> None:
    """The description of `s1` set to `REWORDED`, then `s1` marked `canceled`."""
    reworded(w)
    marked(w, "s1", "canceled")


@pytest.mark.parametrize("change, status, reviewed", [
    pytest.param(s1_canceled, "canceled", False, id="canceled"),
    pytest.param(s1_archived, "archived", False, id="archived"),
    pytest.param(reworded_then_canceled, "canceled", True, id="reworded then canceled"),
])
def test_a_card_canceled_while_it_runs_stays_canceled_and_its_comment_names_the_branch(change, status, reviewed):
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(change, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    review = [review_comment(lane, ["description"], "s1", REWORDED)] if reviewed else []
    assert w.app.ports.runs.board.show(w.ids["s1"], repo_dir=w.repository).status == status
    assert lane.stored()["s1"] == "done"
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}
    assert notices(lane, CANCELED) == [canceled_notice(lane, status)]
    assert warning_events(lane).count((CANCELED, w.ids[S], w.ids["s1"])) == 1
    assert posted(w)["s1"] == [done_comment(lane, "s1"), *review, canceled_comment(lane, status)]
    assert posted(w)["s2"] == [done_comment(lane, "s2")]


def test_the_card_after_a_canceled_one_is_still_stacked_on_it():
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(s1_canceled, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        tip = lane.run(StopSignal(), finished)

    rows = subtasks_of(w, lane.plan)
    assert lane.stored()["s2"] == "done"
    assert tip == rows["s2"].branch
    assert holds(w, rows["s2"].branch, rows["s1"].branch)
    assert w.app.ports.runs.board.show(w.ids["s1"], repo_dir=w.repository).status == "canceled"


def test_a_canceled_comment_the_board_refuses_is_queued_after_the_done_comment():
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(s1_canceled, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w, clock=CallingClock(partial(board_lock_refused, w))) as lane:
        ended(lane, finished)

    canceled = compose_canceled_while_running(
        run_id=lane.run_id, card_id=w.ids["s1"], status="canceled", branch=s1_branch(lane),
    )
    assert outbox(w)[:2] == [(f"{lane.run_id}/{w.ids['s1']}/done", "pending"), (canceled.key, "pending")]
    assert not_posted(lane, "s1", "canceled-while-running") in finished[w.ids[S]].warnings
    assert notices(lane, CANCELED) == [canceled_notice(lane, "canceled")]


def story_comment(lane: HeldLane, subtask: str) -> str:
    """The comment of `subtask`, finished under the run of `lane` while its story `S` was out of play."""
    return compose_story_canceled_while_running(
        run_id=lane.run_id, card_id=lane.w.ids[subtask], story_id=lane.w.ids[S],
        branch=subtasks_of(lane.w, lane.plan)[subtask].branch,
    ).body


def story_canceled(w: Wired) -> None:
    """The story `S` marked `canceled`, as a person beside the run does."""
    marked(w, S, "canceled")


def story_and_s1_canceled(w: Wired) -> None:
    """The story `S`, then its card `s1`, marked `canceled`."""
    marked(w, S, "canceled")
    marked(w, "s1", "canceled")


@pytest.mark.parametrize("change, card_canceled", [
    pytest.param(story_canceled, False, id="the story"),
    pytest.param(story_and_s1_canceled, True, id="the story and the card"),
])
def test_a_story_canceled_while_its_card_runs_is_said_on_the_card(change, card_canceled):
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(change, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    canceled = [canceled_comment(lane, "canceled")] if card_canceled else []
    assert posted(w)["s1"] == [done_comment(lane, "s1"), *canceled, story_comment(lane, "s1")]
    assert notices(lane, CANCELED) == ([canceled_notice(lane, "canceled")] if card_canceled else [])
    assert notices(lane, EDITED) == []
    assert lane.stored()["s1"] == "done"
    assert lane.stored()["s2"] == "done"
    assert posted(w)["s2"] == [done_comment(lane, "s2"), story_comment(lane, "s2")]
    assert w.app.ports.runs.board.show(w.ids[S], repo_dir=w.repository).status == "canceled"
