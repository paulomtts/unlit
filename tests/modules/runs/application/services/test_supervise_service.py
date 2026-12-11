import asyncio
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import Context, copy_context
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import pytest

from tests.fakes.edges import REPO
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_graph_runner import FakeGraphRunner
from tests.fakes.fake_outbox_records import FakeOutboxRecords
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_subtask_driver import FakeSubtaskDriver, ScriptedDrive
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.fakes.scripted_agent import Answers, Play, ScriptedAgent
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, wired
from tests.modules.runs.builders import a_card_uuid, a_story_plan, a_subtask_plan
from tests.modules.runs.graph_works import Killed
from unlit.kernel.logic.short_id import short_id
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.steps import SubtaskDrive, TipMerge, WalkEnd
from unlit.modules.runs.domain.supervisor_plan import PlannedStory, SupervisorPlan

SUITE = ("uv run pytest",)
TASK_DIGEST = "task-digest-1"
BASE = "m7/base"
HANG_GUARD = 30.0
CLEAN = TipMerge(conflict=False, files=(), already_merged=False)
DONE = SubtaskDrive("done")
ESCALATED = SubtaskDrive("escalated", "review", "gave up")
A, B, C, D, E, F = (a_card_uuid(letter * 8) for letter in "abcdef")
J, N, Q, S = (a_card_uuid(digit * 8) for digit in "1234")
GHOST = a_card_uuid("99999999")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
RUN_ID = "20260930T080030Z-0000000a"
Gate = Callable[[StopSignal], SubtaskDrive]
Hold = Callable[[], None]
VERIFIED = ("true",)
BLOCKED: Mapping[str, Sequence[Play]] = {"review": [Answers({"unresolved_blockers": ["b1"]})]}
"""The plays of a subtask whose review leaves a blocker, so its walk escalates."""
BLOCKED_DETAIL = (
    "phase 'review' gate 'review_blockers_gate' failed: blocked=review, detail=review left 1 unresolved blocker(s): b1"
)


class CountingSlots(asyncio.Semaphore):
    def __init__(self, value: int) -> None:
        super().__init__(value)
        self.held = 0
        self.peak = 0
        self.acquired = 0
        self.waiting = 0
        self.someone_waits = threading.Event()

    async def acquire(self) -> Literal[True]:
        if self.locked():
            self.waiting += 1
            self.someone_waits.set()
            try:
                await super().acquire()
            finally:
                self.waiting -= 1
        else:
            await super().acquire()
        self.held += 1
        self.acquired += 1
        self.peak = max(self.peak, self.held)
        return True

    def release(self) -> None:
        self.held -= 1
        super().release()


class Parking:
    def __init__(self) -> None:
        self.paused = threading.Event()

    def pause(self) -> None:
        self.paused.set()


def setting(event: threading.Event, answer: SubtaskDrive = DONE) -> Gate:
    def gate(stop: StopSignal) -> SubtaskDrive:
        event.set()
        return answer

    return gate


def waiting(event: threading.Event, answer: SubtaskDrive = DONE) -> Gate:
    def gate(stop: StopSignal) -> SubtaskDrive:
        assert event.wait(HANG_GUARD)
        return answer

    return gate


def a_story(story_id: str, *subtasks: str, blockers: tuple[str, ...] = (), status: str = "todo") -> StoryPlan:
    subtask_status = "done" if status == "done" else "todo"
    return a_story_plan(story_id, list(blockers), status, [a_subtask_plan(each, subtask_status) for each in subtasks])


def tip_of(story: StoryPlan) -> str:
    return f"m7/{story.subtasks[-1].id}" if story.subtasks else f"m7/tip-{short_id(story.id)}"


def root_of(story: StoryPlan, tips: Mapping[str, str]) -> RootPlan:
    blockers = tuple(story.blocked_by)
    if not blockers:
        return RootPlan(kind="base", branch=BASE, blockers=())
    if len(blockers) == 1:
        return RootPlan(kind="tip", branch=tips[blockers[0]], blockers=blockers)
    return RootPlan(kind="merged", branch=f"m7/base-{short_id(story.id)}", blockers=blockers)


def planned_of(story: StoryPlan, level: int, root: RootPlan, tip: str) -> PlannedStory:
    bases: dict[str, str] = {}
    base = root.branch
    for subtask in story.subtasks:
        bases[subtask.id] = base
        base = f"m7/{subtask.id}"
    return PlannedStory(story=story, level=level, bases=bases, tip=tip)


def rows_of(planned: PlannedStory) -> tuple[StoryRun, dict[str, SubtaskRun]]:
    story = planned.story
    subtasks = {
        subtask.id: SubtaskRun(
            card_id=subtask.id, branch=f"m7/{subtask.id}", base_branch=planned.bases[subtask.id], status="pending",
        )
        for subtask in story.subtasks
    }
    return StoryRun(card_id=story.id, title=story.title, level=planned.level, status="pending"), subtasks


def a_plan(*stories: StoryPlan) -> SupervisorPlan:
    tips = {story.id: tip_of(story) for story in stories}
    roots = {story.id: root_of(story, tips) for story in stories}
    depth: dict[str, int] = {}
    for story in stories:
        depth[story.id] = max((depth[blocker] + 1 for blocker in story.blocked_by), default=0)
    planned = [
        planned_of(story, depth[story.id], roots[story.id], tips[story.id])
        for story in stories
        if story.status != "done" and story.subtasks
    ]
    levels = tuple(
        tuple(each for each in planned if each.level == level) for level in sorted({each.level for each in planned})
    )
    rows = {each.story.id: rows_of(each) for each in planned}
    return SupervisorPlan(stories=tuple(stories), levels=levels, roots=roots, tips=tips, rows=rows)


def a_service(
    *plans: SupervisorPlan, drives: Mapping[str, ScriptedDrive] | None = None,
) -> tuple[SuperviseService, FakeGraphRunner, list[tuple]]:
    journal: list[tuple] = []
    records = FakeRunRecords(journal, caller_holds=True)
    board = FakeRunsBoard(journal=journal)
    tips: set[str] = set()
    for plan in plans:
        tips.update(plan.tips.values())
        for story in plan.stories:
            board.board.add_card(story.title, card_id=story.id)
            for subtask in story.subtasks:
                board.board.add_card(subtask.title, card_id=subtask.id, parent_id=story.id)
    steps = FakeWorkflowSteps(refs=dict.fromkeys(tips, True), merges=dict.fromkeys(tips, CLEAN), journal=journal)
    bases = BasesService(steps, FakeSubtaskWalker((), journal), records)
    driver = FakeSubtaskDriver(drives, journal)
    poster = RunCommentService(
        CommentOutboxService(FakeOutboxRecords(records=records), board, FakeClock(NOW)), FakeClock(NOW), RUN_ID, "lease-token",
    )
    lane = LaneService(
        records, board, bases, BaseOnlyLaneService(bases, records, poster), driver, StoryRecorderService, poster,
    )
    graph = FakeGraphRunner()
    return SuperviseService(graph, lane), graph, journal


def supervising(
    service: SuperviseService,
    plan: SupervisorPlan,
    stop: StopSignal,
    *,
    max_concurrent: int = 3,
    slots: asyncio.Semaphore | None = None,
):
    return service.supervise(
        plan, repo_dir=REPO, commands=SUITE, allow_no_verification=False, task_digest=TASK_DIGEST,
        max_concurrent=max_concurrent, stop=stop, slots=slots,
    )


def done(story_id: str, level: int, *completed: str, base: RootPlan | None = None) -> LaneOutcome:
    return LaneOutcome(kind="done", story=story_id, level=level, completed=completed, base=base)


def escalated(story_id: str, subtask: str, *, primary: bool = True) -> LaneOutcome:
    return LaneOutcome(
        kind="escalated", story=story_id, level=0, subtask=subtask, failed_phase="review", detail="gave up",
        primary=primary,
    )


def driven(journal: list[tuple]) -> list[str]:
    return [entry[1] for entry in journal if entry[0] == "drive"]


def steps_of(journal: list[tuple]) -> list[tuple[str, str]]:
    marks: list[tuple[str, str]] = []
    for entry in journal:
        if entry[0] == "drive":
            marks.append(("drive", entry[1]))
        elif entry[0] == "record_subtask" and entry[2].status == "done":
            marks.append(("done", entry[2].card_id))
        elif entry[0] == "ensure_worktree":
            marks.append(("base", entry[1]))
    return marks


def a_milestone(
    title: str, stories: Mapping[str, Sequence[str]], blocked_by: Mapping[str, Sequence[str]] | None = None,
) -> list[CardSeed]:
    """The seeds of the milestone `title`, its `stories` (each title with its subtasks' titles), a story blocked by the
    stories `blocked_by` names and each subtask by the one before it."""
    seeds = [CardSeed(title)]
    for name, subtasks in stories.items():
        seeds.append(CardSeed(name, parent=title, blocked_by=(blocked_by or {}).get(name, ())))
        seeds.extend(
            CardSeed(subtask, parent=name, blocked_by=subtasks[k - 1:k] if k else ())
            for k, subtask in enumerate(subtasks)
        )
    return seeds


def a_board(*milestones: list[CardSeed]) -> Wired:
    """The program over `REPO` at `NOW` with `milestones` on its board, every card with its own short id; `REPO` is
    located."""
    w = wired(cards=[seed for seeds in milestones for seed in seeds], now=NOW, uuids=SPREAD_UUIDS)
    w.app.ports.runs.records.locate(REPO)
    return w


class LaneAgents(ScriptedAgent):
    """A scripted agent of its own for each subtask of `worktrees` (each worktree with its subtask's title), playing that
    subtask's `plays`.

    At a subtask's first launch its title is added to `driven`, then its hold of `holds`, when it has one, is called
    before the launch is played. `seen` has, for each first launch, how many subtasks were between their first launch and
    the end of their review, this one included, and how many slots `slots` had given out (`None` without `slots`). The
    launches are each subtask's agent's, in `agents`; `launches` stays empty."""

    def __init__(
        self,
        worktrees: Mapping[Path, str],
        holds: Mapping[str, Hold],
        plays: Mapping[str, Mapping[str, Sequence[Play]]],
        slots: CountingSlots | None,
    ) -> None:
        super().__init__()
        self.worktrees = worktrees
        self.holds = holds
        self.agents = {title: ScriptedAgent(plays.get(title)) for title in worktrees.values()}
        self.slots = slots
        self.lock = threading.Lock()
        self.flying: set[str] = set()
        self.driven: list[str] = []
        self.seen: list[tuple[int, int | None]] = []

    def play(self, argv: list[str], cwd: Path, stdout_path: Path) -> Any:
        title = self.worktrees[cwd]
        agent = self.agents[title]
        if not agent.launches:
            with self.lock:
                self.flying.add(title)
                self.driven.append(title)
                self.seen.append((len(self.flying), None if self.slots is None else self.slots.held))
            self.holds.get(title, lambda: None)()
        try:
            return agent.play(argv, cwd, stdout_path)
        finally:
            if agent.launches[-1].phase == "review":
                with self.lock:
                    self.flying.discard(title)


@dataclass(frozen=True)
class Lanes:
    """The lanes of one recorded milestone run, not started. `context` is the one its run is held in: what is written
    there is that run's."""

    service: SuperviseService
    plan: SupervisorPlan
    digest: str
    run_id: str
    context: Context

    async def supervise(
        self, stop: StopSignal, *, max_concurrent: int = 3, slots: asyncio.Semaphore | None = None,
    ) -> list[LaneOutcome]:
        supervising = self.service.supervise(
            self.plan, repo_dir=REPO, commands=VERIFIED, allow_no_verification=False, task_digest=self.digest,
            max_concurrent=max_concurrent, stop=stop, slots=slots,
        )
        return await asyncio.create_task(supervising, context=self.context)


@contextmanager
def recorded(w: Wired, milestone: str, prefix: str = "m7") -> Iterator[Lanes]:
    """The lanes of a fresh run of `milestone`, its branches under `prefix`, as the engine builds them: the run is held
    and its plan recorded in the real store, and its subtasks' worktrees are directories of the command runner."""
    pre = w.milestone_preflights().preflight(
        w.ids[milestone], root=REPO, base_branch="main", branch_prefix=prefix, max_concurrent=3, commands=VERIFIED,
    )
    ports = w.app.ports.runs
    with w.engine().recorded(pre) as held:
        poster = RunCommentService(
            CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock, pre.run_id, held.token,
        )
        plan = supervisor_plan(pre.plan.stories, pre.levels, held.rows, branch_prefix=prefix, base_branch="main")
        w.fakes.commands.directories.update(str(worktree) for worktree in worktrees(w, plan))
        digest = ports.steps.workflow_digests(None, None)["task"]
        yield Lanes(w.supervisors(pre.run_record, poster), plan, digest, pre.run_id, copy_context())


def worktrees(w: Wired, *plans: SupervisorPlan) -> dict[Path, str]:
    """The worktree of each subtask `plans` record, with the subtask's title."""
    titles = {card: title for title, card in w.ids.items()}
    return {
        worktree_for(REPO, row.branch): titles[card]
        for plan in plans for _story, subtasks in plan.rows.values() for card, row in subtasks.items()
    }


def agents(
    w: Wired,
    *lanes: Lanes,
    holds: Mapping[str, Hold] | None = None,
    plays: Mapping[str, Mapping[str, Sequence[Play]]] | None = None,
    slots: CountingSlots | None = None,
) -> LaneAgents:
    """The agents of every subtask of `lanes`, which `w` launches from now on."""
    playing = LaneAgents(worktrees(w, *(each.plan for each in lanes)), holds or {}, plays or {}, slots)
    w.fakes.launcher.agent = playing
    return playing


def meets(barrier: threading.Barrier) -> Hold:
    def hold() -> None:
        barrier.wait(HANG_GUARD)

    return hold


def waits(event: threading.Event) -> Hold:
    def hold() -> None:
        assert event.wait(HANG_GUARD)

    return hold


def lane_done(w: Wired, story: str, *completed: str) -> LaneOutcome:
    """The outcome of the first-wave story `story` that finished its subtasks `completed`."""
    return done(w.ids[story], 0, *(w.ids[subtask] for subtask in completed))


def lane_blocked(w: Wired, story: str, subtask: str) -> LaneOutcome:
    """The outcome of the first-wave story `story` that led the escalation, at the review of its `subtask`."""
    return LaneOutcome(
        kind="escalated", story=w.ids[story], level=0, subtask=w.ids[subtask], failed_phase="review",
        detail=BLOCKED_DETAIL, primary=True,
    )


def stored(w: Wired, lanes: Lanes) -> dict[str, str]:
    """The title of each story and subtask of the run of `lanes` with its status as the store holds it now."""
    titles = {card: title for title, card in w.ids.items()}
    run = w.run(lanes.run_id)
    assert run is not None
    return {titles[row.card_id]: row.status for story in run.stories for row in (story, *story.subtasks)}


def test_every_ready_story_runs_at_once_and_each_keeps_its_subtask_order():
    w = a_board(a_milestone("M", {"A": ["a1", "a2"], "B": ["b1"], "C": ["c1"]}))
    together = meets(threading.Barrier(3))
    stop = StopSignal()
    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, holds={"a1": together, "b1": together, "c1": together})

        outcomes = asyncio.run(lanes.supervise(stop, max_concurrent=3))

    assert outcomes == [lane_done(w, "A", "a1", "a2"), lane_done(w, "B", "b1"), lane_done(w, "C", "c1")]
    assert playing.driven.index("a1") < playing.driven.index("a2")
    assert sorted(playing.driven) == ["a1", "a2", "b1", "c1"]
    assert stored(w, lanes) == dict.fromkeys(["A", "a1", "a2", "B", "b1", "C", "c1"], "done")
    assert (stop.triggered, stop.primary) == (False, None)


def test_no_more_than_max_concurrent_lanes_run():
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"], "C": ["c1"], "D": ["d1"]}))
    pairs = meets(threading.Barrier(2))
    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, holds=dict.fromkeys(["a1", "b1", "c1", "d1"], pairs))

        outcomes = asyncio.run(lanes.supervise(StopSignal(), max_concurrent=2))

    assert max(flying for flying, _ in playing.seen) == 2
    assert len(playing.seen) == 4
    assert outcomes == [
        lane_done(w, "A", "a1"), lane_done(w, "B", "b1"), lane_done(w, "C", "c1"), lane_done(w, "D", "d1"),
    ]


def test_two_calls_sharing_one_semaphore_never_exceed_it_combined():
    w = a_board(
        a_milestone("M", {"A": ["a1"], "B": ["b1"], "C": ["c1"]}),
        a_milestone("N", {"D": ["d1"], "E": ["e1"], "F": ["f1"]}),
    )
    slots = CountingSlots(2)
    pairs = meets(threading.Barrier(2))
    with recorded(w, "M") as first, recorded(w, "N", "m8") as second:
        playing = agents(
            w, first, second, holds=dict.fromkeys(["a1", "b1", "c1", "d1", "e1", "f1"], pairs), slots=slots,
        )

        async def both() -> list[list[LaneOutcome]]:
            return await asyncio.gather(
                first.supervise(StopSignal(), max_concurrent=3, slots=slots),
                second.supervise(StopSignal(), max_concurrent=3, slots=slots),
            )

        outcomes = asyncio.run(both())

    assert outcomes == [
        [lane_done(w, "A", "a1"), lane_done(w, "B", "b1"), lane_done(w, "C", "c1")],
        [lane_done(w, "D", "d1"), lane_done(w, "E", "e1"), lane_done(w, "F", "f1")],
    ]
    assert len(playing.seen) == 6
    assert all(flying <= held <= 2 for flying, held in playing.seen)
    assert (slots.peak, slots.acquired, slots.held) == (2, 6, 0)


def test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots():
    w = a_board(a_milestone("M", {"X": ["x1"]}), a_milestone("N", {"A": ["a1"], "B": ["b1"], "C": ["c1"]}))
    y_running = threading.Event()
    slots = CountingSlots(2)
    x_stop, y_stop = StopSignal(), StopSignal()
    with recorded(w, "M") as x_lanes, recorded(w, "N", "m8") as y_lanes:
        agents(
            w, x_lanes, y_lanes, plays={"x1": BLOCKED}, slots=slots,
            holds={"x1": waits(y_running), "a1": y_running.set, "b1": y_running.set, "c1": y_running.set},
        )

        async def both() -> list[list[LaneOutcome]]:
            return await asyncio.gather(
                x_lanes.supervise(x_stop, max_concurrent=3, slots=slots),
                y_lanes.supervise(y_stop, max_concurrent=3, slots=slots),
            )

        x_outcomes, y_outcomes = asyncio.run(both())

    assert x_outcomes == [lane_blocked(w, "X", "x1")]
    assert y_outcomes == [lane_done(w, "A", "a1"), lane_done(w, "B", "b1"), lane_done(w, "C", "c1")]
    assert (stored(w, x_lanes)["X"], stored(w, y_lanes)["C"]) == ("escalated", "done")
    assert (x_stop.primary, y_stop.triggered, y_stop.primary) == (w.ids["X"], False, None)
    assert (slots.peak, slots.held) == (2, 0)


def test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending():
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1", "b2"], "C": ["c1"]}, blocked_by={"C": ["A"]}))
    b_running = threading.Event()
    agent = Parking()
    stop = StopSignal()

    def b1() -> None:
        stop.register(agent)
        b_running.set()
        assert agent.paused.wait(HANG_GUARD)

    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, holds={"a1": waits(b_running), "b1": b1}, plays={"a1": BLOCKED})

        outcomes = asyncio.run(lanes.supervise(stop, max_concurrent=3))

    assert outcomes == [
        lane_blocked(w, "A", "a1"),
        LaneOutcome(kind="stopped", story=w.ids["B"], level=0, subtask=w.ids["b1"], before_phase="mark_in_progress"),
        LaneOutcome(kind="pending", story=w.ids["C"], level=1),
    ]
    assert sorted(playing.driven) == ["a1", "b1"]
    assert stored(w, lanes) == {
        "A": "escalated", "a1": "escalated", "B": "stopped", "b1": "stopped", "b2": "pending", "C": "pending",
        "c1": "pending",
    }
    assert (stop.triggered, stop.primary) == (True, w.ids["A"])


def holding_until_stopped(event: threading.Event) -> Gate:
    def gate(stop: StopSignal) -> SubtaskDrive:
        agent = Parking()
        stop.register(agent)
        event.set()
        assert agent.paused.wait(HANG_GUARD)
        return DONE

    return gate


def first_escalates(stop: StopSignal) -> SubtaskDrive:
    return ESCALATED


def first_pauses(stop: StopSignal) -> SubtaskDrive:
    stop.request("pause")
    return SubtaskDrive("stopped", before_phase="verify")


@pytest.mark.parametrize("answer, first_outcome, primary, requested", [
    pytest.param(first_escalates, escalated(F, "f1"), F, None, id="an escalation"),
    pytest.param(
        first_pauses, LaneOutcome(kind="stopped", story=F, level=0, subtask="f1", before_phase="verify"), None, "pause",
        id="a pause",
    ),
])
def test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped(answer, first_outcome, primary, requested):
    plan = a_plan(a_story(F, "f1"), a_story(N, "n1"), a_story(Q, "q1"))
    slots = CountingSlots(2)
    second_running = threading.Event()

    def first(stop: StopSignal) -> SubtaskDrive:
        assert slots.someone_waits.wait(HANG_GUARD)
        assert second_running.wait(HANG_GUARD)
        return answer(stop)

    service, _, journal = a_service(plan, drives={"f1": first, "n1": holding_until_stopped(second_running)})
    stop = StopSignal()

    outcomes = asyncio.run(supervising(service, plan, stop, max_concurrent=3, slots=slots))

    assert outcomes == [first_outcome, done(N, 0, "n1"), LaneOutcome(kind="stopped", story=Q, level=0, subtask="q1")]
    assert outcomes[2].before_phase is None
    assert sorted(driven(journal)) == ["f1", "n1"]
    assert (stop.triggered, stop.primary, stop.requested) == (True, primary, requested)
    assert (slots.acquired, slots.held, slots.waiting) == (2, 0, 0)


@pytest.mark.parametrize("fire", [
    pytest.param(lambda stop: stop.request("pause"), id="a pause"),
    pytest.param(lambda stop: stop.request("cancel"), id="a cancel"),
    pytest.param(lambda stop: stop.trigger(F), id="an escalation"),
])
@pytest.mark.parametrize("fired", [pytest.param("while it waits", id="queued"), pytest.param("before", id="already fired")])
def test_a_lane_queued_on_a_slot_another_run_holds_ends_stopped_without_it(fire, fired):
    plan = a_plan(a_story(Q, "q1"))
    slots = CountingSlots(1)
    service, _, journal = a_service(plan)
    stop = StopSignal()

    async def beside_another_run() -> tuple[bool, list[LaneOutcome]]:
        await slots.acquire()
        if fired == "before":
            fire(stop)
        task = asyncio.create_task(supervising(service, plan, stop, slots=slots))
        if fired != "before":
            assert await asyncio.to_thread(slots.someone_waits.wait, HANG_GUARD)
            fire(stop)
        ended, _ = await asyncio.wait({task}, timeout=HANG_GUARD)
        ended_while_held = task in ended
        slots.release()
        return ended_while_held, await task

    ended_while_held, outcomes = asyncio.run(beside_another_run())

    assert ended_while_held is True
    assert outcomes == [LaneOutcome(kind="stopped", story=Q, level=0, subtask="q1")]
    assert (driven(journal), slots.acquired, slots.held, slots.waiting) == ([], 1, 0, 0)


def holding_until_aborted(
    running: threading.Event, aborted: threading.Event, release: threading.Event, seen: list[str],
) -> Gate:
    def gate(stop: StopSignal) -> SubtaskDrive:
        stop.on_abort(aborted.set)
        running.set()
        assert aborted.wait(HANG_GUARD)
        seen.append("aborted")
        assert release.wait(HANG_GUARD)
        seen.append("returned")
        return DONE

    return gate


async def turns(count: int = 100) -> None:
    for _ in range(count):
        await asyncio.sleep(0)


@pytest.mark.parametrize("raised", [
    pytest.param(KeyboardInterrupt(), id="a KeyboardInterrupt"),
    pytest.param(Killed(), id="a plain BaseException"),
])
def test_a_base_exception_in_one_lane_stops_the_others_agents_and_waits_for_its_thread(raised):
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1"))
    b_running, aborted, release = threading.Event(), threading.Event(), threading.Event()
    seen: list[str] = []

    def a1(stop: StopSignal) -> SubtaskDrive:
        assert b_running.wait(HANG_GUARD)
        raise raised

    def releasing() -> None:
        assert aborted.wait(HANG_GUARD)
        seen.append("releasing")
        release.set()

    held = holding_until_aborted(b_running, aborted, release, seen)
    service, _, journal = a_service(plan, drives={"a1": a1, "b1": held})
    stop = StopSignal()
    helper = threading.Thread(target=releasing)

    async def supervised() -> None:
        helper.start()
        try:
            await supervising(service, plan, stop, max_concurrent=2)
        finally:
            seen.append("ended")

    try:
        with pytest.raises(type(raised)) as caught:
            asyncio.run(supervised())
    finally:
        release.set()
        helper.join(HANG_GUARD)

    assert caught.value is raised
    assert [mark for mark in seen if mark != "aborted"] == ["releasing", "returned", "ended"]
    assert not any(entry[0] == "record_story" and entry[1].status == "escalated" for entry in journal)
    assert (stop.aborted, stop.primary) == (True, None)


def test_a_cancelled_supervise_stops_its_lanes_agents_and_ends_only_after_their_threads():
    plan = a_plan(a_story(A, "a1"))
    running, aborted, release = threading.Event(), threading.Event(), threading.Event()
    seen: list[str] = []
    slots = CountingSlots(1)
    service, _, _ = a_service(plan, drives={"a1": holding_until_aborted(running, aborted, release, seen)})
    stop = StopSignal()

    async def cancelled() -> tuple[bool, bool, int]:
        task = asyncio.create_task(supervising(service, plan, stop, slots=slots))
        assert await asyncio.to_thread(running.wait, HANG_GUARD)
        task.cancel()
        assert await asyncio.to_thread(aborted.wait, HANG_GUARD)
        await turns()
        ended_on_one, held = task.done(), slots.held
        task.cancel()
        await turns()
        ended_on_two = task.done()
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        seen.append("ended")
        return ended_on_one, ended_on_two, held

    try:
        answered = asyncio.run(cancelled())
    finally:
        release.set()

    assert seen == ["aborted", "returned", "ended"]
    assert (answered, slots.held, stop.aborted) == ((False, False, 1), 0, True)


def test_a_story_starts_when_its_blocker_finishes_not_after_its_wave():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1"), a_story(C, "c1", blockers=(A,)))
    c_started = threading.Event()
    service, _, _ = a_service(plan, drives={"b1": waiting(c_started), "c1": setting(c_started)})

    outcomes = asyncio.run(supervising(service, plan, StopSignal(), max_concurrent=3))

    assert outcomes == [done(A, 0, "a1"), done(B, 0, "b1"), done(C, 1, "c1")]


def test_a_chain_finishes_with_one_slot():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1", blockers=(A,)), a_story(C, "c1", blockers=(B,)))
    service, _, journal = a_service(plan)

    outcomes = asyncio.run(supervising(service, plan, StopSignal(), max_concurrent=1))

    assert driven(journal) == ["a1", "b1", "c1"]
    assert outcomes == [done(A, 0, "a1"), done(B, 1, "b1"), done(C, 2, "c1")]


def test_a_story_behind_a_subtask_less_story_waits_for_the_blocker_beneath():
    plan = a_plan(a_story(A, "a1"), a_story(J, blockers=(A,)), a_story(C, "c1", blockers=(J,)))
    service, _, journal = a_service(plan)

    outcomes = asyncio.run(supervising(service, plan, StopSignal(), max_concurrent=1))

    assert steps_of(journal) == [("drive", "a1"), ("done", "a1"), ("drive", "c1"), ("done", "c1")]
    assert outcomes == [done(A, 0, "a1"), done(C, 2, "c1")]


def test_a_story_with_nothing_left_takes_no_slot():
    plan = a_plan(
        a_story(A, "a1", status="done"),
        a_story(B, "b1", status="done"),
        a_story(J, blockers=(A, B)),
        a_story(D, "d1", blockers=(A,), status="done"),
        a_story(S, "s1"),
    )
    slots = CountingSlots(1)
    service, _, journal = a_service(plan)

    outcomes = asyncio.run(supervising(service, plan, StopSignal(), max_concurrent=3, slots=slots))

    assert slots.acquired == 2
    assert [mark for mark in steps_of(journal) if mark[0] == "base"] == [("base", plan.roots[J].branch)]
    assert outcomes == [done(S, 0, "s1"), LaneOutcome(kind="done", story=J, level=None, base=plan.roots[J])]


def test_a_milestone_with_no_stories_has_nothing_to_run():
    plan = a_plan()
    service, graph, journal = a_service(plan)

    outcomes = asyncio.run(supervising(service, plan, StopSignal()))

    assert (outcomes, graph.graphs, journal) == ([], [()], [])


def test_each_story_is_a_node_forwarding_its_tip_to_its_dependents():
    plan = a_plan(a_story(A, "a1", status="done"), a_story(B, "b1", blockers=(A,)), a_story(C, "c1", blockers=(A, B)))
    service, graph, _ = a_service(plan)

    outcomes = asyncio.run(supervising(service, plan, StopSignal()))

    assert [(node.id, node.blockers, node.forward_as) for node in graph.graphs[0]] == [
        (A, (), "tip_aaaaaaaa"), (B, (A,), "tip_bbbbbbbb"), (C, (A, B), "tip_cccccccc"),
    ]
    assert graph.calls[C] == {"tip_aaaaaaaa": plan.tips[A], "tip_bbbbbbbb": plan.planned[B].tip}
    assert outcomes == [done(B, 1, "b1"), done(C, 2, "c1", base=plan.roots[C])]


MERGED_BEHIND_A = (
    a_story(A, "a1"), a_story(B, "b1", status="done"), a_story(C, "c1", blockers=(A, B)), a_story(E, "e1", blockers=(C,)),
)
ALONE_BEHIND_A = (
    a_story(A, "a1"), a_story(B, "b1", status="done"), a_story(J, blockers=(A, B)), a_story(D, "d1", blockers=(J,)),
)


@pytest.mark.parametrize("stories, expected", [
    pytest.param(MERGED_BEHIND_A, [(A, "escalated"), (C, "pending"), (E, "pending")], id="a merged story"),
    pytest.param(ALONE_BEHIND_A, [(A, "escalated"), (D, "pending")], id="a subtask-less merged story"),
])
def test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base(stories, expected):
    plan = a_plan(*stories)
    service, _, journal = a_service(plan, drives={"a1": ESCALATED})
    stop = StopSignal()

    outcomes = asyncio.run(supervising(service, plan, stop))

    assert [(outcome.story, outcome.kind) for outcome in outcomes] == expected
    assert outcomes[0] == escalated(A, "a1")
    assert driven(journal) == ["a1"]
    assert [entry for entry in journal if entry[0] in ("ref_exists", "ensure_worktree", "merge_tip", "verify_suite")] == []
    assert stop.primary == A


def test_a_merged_story_runs_after_every_blocker_and_its_dependent_after_it():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1"), a_story(D, "d1", blockers=(A,)), a_story(C, "c1", blockers=(B, D)))
    b_driving = threading.Event()
    service, _, journal = a_service(plan, drives={"b1": setting(b_driving), "a1": waiting(b_driving)})

    outcomes = asyncio.run(supervising(service, plan, StopSignal()))

    marks = steps_of(journal)
    base = marks.index(("base", plan.roots[C].branch))
    assert marks.index(("done", "b1")) < base
    assert marks.index(("done", "d1")) < base < marks.index(("drive", "c1"))
    assert outcomes == [done(A, 0, "a1"), done(B, 0, "b1"), done(D, 1, "d1"), done(C, 2, "c1", base=plan.roots[C])]


@pytest.mark.parametrize("merge, expected", [
    pytest.param(CLEAN, ["ensure_worktree", "merge_tip", "ref_exists", "verify_suite"], id="clean merges"),
    pytest.param(
        TipMerge(conflict=True, files=("shared.txt",), already_merged=False),
        ["ensure_worktree", "merge_tip", "ref_exists", "verify_suite", "walk_integrate"],
        id="a conflict resolved by the integrate walk",
    ),
])
def test_a_merged_bases_git_and_verify_calls_run_off_the_event_loop_thread(monkeypatch, merge, expected):
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1"), a_story(C, "c1", blockers=(A, B)))
    threads: dict[str, set[int]] = {}

    def spied(name: str, real: Callable) -> Callable:
        def call(*args: object, **kwargs: object) -> object:
            threads.setdefault(name, set()).add(threading.get_ident())
            return real(*args, **kwargs)

        return call

    def merged(*args: object) -> TipMerge:
        return merge

    def resolved(*args: object, **kwargs: object) -> WalkEnd:
        return WalkEnd("done")

    monkeypatch.setattr(FakeWorkflowSteps, "ref_exists", spied("ref_exists", FakeWorkflowSteps.ref_exists))
    monkeypatch.setattr(FakeWorkflowSteps, "ensure_worktree", spied("ensure_worktree", FakeWorkflowSteps.ensure_worktree))
    monkeypatch.setattr(FakeWorkflowSteps, "merge_tip", spied("merge_tip", merged))
    monkeypatch.setattr(FakeWorkflowSteps, "verify_suite", spied("verify_suite", FakeWorkflowSteps.verify_suite))
    monkeypatch.setattr(FakeSubtaskWalker, "walk_integrate", spied("walk_integrate", resolved))
    service, _, _ = a_service(plan)

    asyncio.run(supervising(service, plan, StopSignal()))

    on_the_loop = {name for name, seen in threads.items() if threading.get_ident() in seen}
    assert (sorted(threads), on_the_loop) == (expected, set())


@pytest.mark.parametrize("b1, marks, outcomes", [
    pytest.param(
        DONE, [("drive", "b1"), ("done", "b1"), ("drive", "e1"), ("done", "e1")],
        [done(B, 0, "b1"), done(E, 2, "e1")], id="B finishes",
    ),
    pytest.param(
        ESCALATED, [("drive", "b1")], [escalated(B, "b1"), LaneOutcome(kind="pending", story=E, level=2)],
        id="B escalates",
    ),
])
def test_a_done_merged_storys_dependent_waits_for_its_blockers(b1, marks, outcomes):
    plan = a_plan(
        a_story(A, "a1", status="done"),
        a_story(B, "b1"),
        a_story(C, "c1", blockers=(A, B), status="done"),
        a_story(E, "e1", blockers=(C,)),
    )
    service, _, journal = a_service(plan, drives={"b1": b1})

    answered = asyncio.run(supervising(service, plan, StopSignal()))

    assert steps_of(journal) == marks
    assert answered == outcomes


def test_a_story_missing_from_the_plans_roots_raises_before_any_lane():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1", blockers=(A,)))
    plan.roots.pop(B)
    service, graph, journal = a_service(plan)

    with pytest.raises(KeyError):
        asyncio.run(supervising(service, plan, StopSignal()))

    assert (graph.graphs, journal) == ([], [])


def test_a_blocker_that_is_no_story_raises_before_any_lane():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1", blockers=(A,)))
    plan.roots[B] = RootPlan(kind="tip", branch="m7/elsewhere", blockers=(GHOST,))
    service, graph, journal = a_service(plan)

    with pytest.raises(KeyError):
        asyncio.run(supervising(service, plan, StopSignal()))

    assert (len(graph.graphs), graph.calls, journal) == (1, {}, [])
