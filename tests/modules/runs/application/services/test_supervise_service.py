import asyncio
import threading
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_graph_runner import FakeGraphRunner
from tests.fakes.fake_outbox_records import FakeOutboxRecords
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_subtask_driver import FakeSubtaskDriver, ScriptedDrive
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.builders import a_card_uuid, a_story_plan, a_subtask_plan
from tests.modules.runs.graph_works import Killed
from unlit.kernel.logic.short_id import short_id
from unlit.kernel.stop import StopSignal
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

REPO = Path("/w/repo")
SUITE = ("uv run pytest",)
TASK_DIGEST = "task-digest-1"
BASE = "m7/base"
HANG_GUARD = 30.0
CLEAN = TipMerge(conflict=False, files=(), already_merged=False)
DONE = SubtaskDrive("done")
ESCALATED = SubtaskDrive("escalated", "review", "gave up")
A, B, C, D, E, F = (a_card_uuid(letter * 8) for letter in "abcdef")
J, N, Q, S, X = (a_card_uuid(digit * 8) for digit in "12345")
GHOST = a_card_uuid("99999999")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
RUN_ID = "20260930T080030Z-0000000a"
Gate = Callable[[StopSignal], SubtaskDrive]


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


class InFlight:
    def __init__(self, slots: CountingSlots | None = None) -> None:
        self.lock = threading.Lock()
        self.now = 0
        self.seen: list[tuple[int, int | None]] = []
        self.slots = slots

    def meeting(self, barrier: threading.Barrier) -> Gate:
        def gate(stop: StopSignal) -> SubtaskDrive:
            with self.lock:
                self.now += 1
                self.seen.append((self.now, None if self.slots is None else self.slots.held))
            try:
                barrier.wait(HANG_GUARD)
            finally:
                with self.lock:
                    self.now -= 1
            return DONE

        return gate


class Parking:
    def __init__(self) -> None:
        self.paused = threading.Event()

    def pause(self) -> None:
        self.paused.set()


def meeting(barrier: threading.Barrier) -> Gate:
    def gate(stop: StopSignal) -> SubtaskDrive:
        barrier.wait(HANG_GUARD)
        return DONE

    return gate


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


def test_every_ready_story_runs_at_once_and_each_keeps_its_subtask_order():
    plan = a_plan(a_story(A, "a1", "a2"), a_story(B, "b1"), a_story(C, "c1"))
    together = meeting(threading.Barrier(3))
    service, _, journal = a_service(plan, drives={"a1": together, "b1": together, "c1": together})
    stop = StopSignal()

    outcomes = asyncio.run(supervising(service, plan, stop, max_concurrent=3))

    assert outcomes == [done(A, 0, "a1", "a2"), done(B, 0, "b1"), done(C, 0, "c1")]
    assert driven(journal).index("a1") < driven(journal).index("a2")
    assert sorted(driven(journal)) == ["a1", "a2", "b1", "c1"]
    assert (stop.triggered, stop.primary) == (False, None)


def test_no_more_than_max_concurrent_lanes_run():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1"), a_story(C, "c1"), a_story(D, "d1"))
    flight = InFlight()
    pairs = flight.meeting(threading.Barrier(2))
    service, _, _ = a_service(plan, drives=dict.fromkeys(["a1", "b1", "c1", "d1"], pairs))

    outcomes = asyncio.run(supervising(service, plan, StopSignal(), max_concurrent=2))

    assert max(now for now, _ in flight.seen) == 2
    assert len(flight.seen) == 4
    assert outcomes == [done(A, 0, "a1"), done(B, 0, "b1"), done(C, 0, "c1"), done(D, 0, "d1")]


def test_two_calls_sharing_one_semaphore_never_exceed_it_combined():
    first = a_plan(a_story(A, "a1"), a_story(B, "b1"), a_story(C, "c1"))
    second = a_plan(a_story(D, "d1"), a_story(E, "e1"), a_story(F, "f1"))
    slots = CountingSlots(2)
    flight = InFlight(slots)
    pairs = flight.meeting(threading.Barrier(2))
    service, _, _ = a_service(first, second, drives=dict.fromkeys(["a1", "b1", "c1", "d1", "e1", "f1"], pairs))
    stops = (StopSignal(), StopSignal())

    async def both() -> list[list[LaneOutcome]]:
        return await asyncio.gather(
            supervising(service, first, stops[0], max_concurrent=3, slots=slots),
            supervising(service, second, stops[1], max_concurrent=3, slots=slots),
        )

    outcomes = asyncio.run(both())

    assert outcomes == [
        [done(A, 0, "a1"), done(B, 0, "b1"), done(C, 0, "c1")],
        [done(D, 0, "d1"), done(E, 0, "e1"), done(F, 0, "f1")],
    ]
    assert len(flight.seen) == 6
    assert all(now <= held <= 2 for now, held in flight.seen)
    assert (slots.peak, slots.acquired, slots.held) == (2, 6, 0)


def test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots():
    x_plan = a_plan(a_story(X, "x1"))
    y_plan = a_plan(a_story(A, "a1"), a_story(B, "b1"), a_story(C, "c1"))
    y_running = threading.Event()
    slots = CountingSlots(2)
    y_drive = setting(y_running)
    service, _, _ = a_service(
        x_plan, y_plan, drives={"x1": waiting(y_running, ESCALATED), "a1": y_drive, "b1": y_drive, "c1": y_drive},
    )
    x_stop, y_stop = StopSignal(), StopSignal()

    async def both() -> list[list[LaneOutcome]]:
        return await asyncio.gather(
            supervising(service, x_plan, x_stop, max_concurrent=3, slots=slots),
            supervising(service, y_plan, y_stop, max_concurrent=3, slots=slots),
        )

    x_outcomes, y_outcomes = asyncio.run(both())

    assert x_outcomes == [escalated(X, "x1")]
    assert y_outcomes == [done(A, 0, "a1"), done(B, 0, "b1"), done(C, 0, "c1")]
    assert (x_stop.primary, y_stop.triggered, y_stop.primary) == (X, False, None)
    assert (slots.peak, slots.held) == (2, 0)


def test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1", "b2"), a_story(C, "c1", blockers=(A,)))
    b_running = threading.Event()
    agent = Parking()

    def b1(stop: StopSignal) -> SubtaskDrive:
        stop.register(agent)
        b_running.set()
        assert agent.paused.wait(HANG_GUARD)
        return SubtaskDrive("stopped", before_phase="verify")

    service, _, journal = a_service(plan, drives={"a1": waiting(b_running, ESCALATED), "b1": b1})
    stop = StopSignal()

    outcomes = asyncio.run(supervising(service, plan, stop, max_concurrent=3))

    assert outcomes == [
        escalated(A, "a1"),
        LaneOutcome(kind="stopped", story=B, level=0, subtask="b1", before_phase="verify"),
        LaneOutcome(kind="pending", story=C, level=1),
    ]
    assert sorted(driven(journal)) == ["a1", "b1"]
    assert (stop.triggered, stop.primary) == (True, A)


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
