import asyncio
import json
import threading
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import Context, copy_context
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import pytest

from tests.fakes.edges import REPO
from tests.fakes.scripted_agent import Answers, Play, ScriptedAgent
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, added, git, marked, retitled, wired
from tests.modules.runs.builders import a_card_uuid
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

HANG_GUARD = 30.0
GHOST = a_card_uuid("99999999")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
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


def a_milestone(
    title: str,
    stories: Mapping[str, Sequence[str]],
    blocked_by: Mapping[str, Sequence[str]] | None = None,
    closed: Collection[str] = (),
) -> list[CardSeed]:
    """The seeds of the milestone `title`, its `stories` (each title with its subtasks' titles), a story blocked by the
    stories `blocked_by` names and each subtask by the one before it; a story of `closed` is `done`, its subtasks too."""
    seeds = [CardSeed(title)]
    for name, subtasks in stories.items():
        status = "done" if name in closed else None
        seeds.append(CardSeed(name, parent=title, blocked_by=(blocked_by or {}).get(name, ()), status=status))
        seeds.extend(
            CardSeed(subtask, parent=name, blocked_by=subtasks[k - 1:k] if k else (), status=status)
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
    subtask's `plays`; a merged base's resolver is the subtask titled `base <story's title>`.

    At a subtask's first launch its title is added to `driven`, then its hold of `holds`, when it has one, is called
    before the launch is played. `seen` has, for each first launch, how many subtasks were between their first launch and
    the end of their review (a resolver, of its `resolve`), this one included, and how many slots `slots` had given out
    (`None` without `slots`). The launches are each subtask's agent's, in `agents`; `launches` stays empty."""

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
            if agent.launches[-1].phase in ("review", "resolve"):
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
        self,
        stop: StopSignal,
        *,
        max_concurrent: int = 3,
        slots: asyncio.Semaphore | None = None,
        watch: PlanWatchService | None = None,
    ) -> list[LaneOutcome]:
        supervising = self.service.supervise(
            self.plan, repo_dir=REPO, commands=VERIFIED, allow_no_verification=False, task_digest=self.digest,
            max_concurrent=max_concurrent, stop=stop, slots=slots, watch=watch,
        )
        return await asyncio.create_task(supervising, context=self.context)


@contextmanager
def recorded(w: Wired, milestone: str, prefix: str = "m7") -> Iterator[Lanes]:
    """The lanes of a fresh run of `milestone`, its branches under `prefix`, as the engine builds them: the run is held
    and its plan recorded in the real store, and the worktrees of its subtasks and merged bases are directories of the
    command runner."""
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
    """The worktree of each subtask `plans` record, with the subtask's title, and of each merged base they root a story
    on, with `base <story's title>`."""
    titles = titled(w)
    found = {
        worktree_for(REPO, row.branch): titles[card]
        for plan in plans for _story, subtasks in plan.rows.values() for card, row in subtasks.items()
    }
    bases = {
        worktree_for(REPO, root.branch): f"base {titles[story]}"
        for plan in plans for story, root in plan.roots.items() if root.kind == "merged"
    }
    return {**found, **bases}


def titled(w: Wired) -> dict[str, str]:
    """The title of each seeded card by its id."""
    return {card: title for title, card in w.ids.items()}


def watching(w: Wired) -> PlanWatchService:
    """A watch over the real board of `w`, holding `M` as the board gives it now, as the plan of the run was made."""
    board = w.app.ports.runs.board
    return PlanWatchService(board, REPO, board.tree(w.ids["M"], repo_dir=REPO))


def signaling_settle(watch: PlanWatchService, monkeypatch: pytest.MonkeyPatch) -> threading.Event:
    """An event set right after `watch` settles, by the real `settle`."""
    settled = threading.Event()
    real = watch.settle

    def settle() -> None:
        real()
        settled.set()

    monkeypatch.setattr(watch, "settle", settle)
    return settled


def signaling_a_yield(watch: PlanWatchService, monkeypatch: pytest.MonkeyPatch) -> threading.Event:
    """An event set right after a pick of `watch`, the real `pick`, answers `False`."""
    yielded = threading.Event()
    real = watch.pick

    def pick(subtask_id: str | None) -> bool:
        answer = real(subtask_id)
        if not answer:
            yielded.set()
        return answer

    monkeypatch.setattr(watch, "pick", pick)
    return yielded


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


def lane_done(
    w: Wired, story: str, *completed: str, level: int | None = 0, base: RootPlan | None = None,
) -> LaneOutcome:
    """The outcome of the story `story` of the wave `level` that finished its subtasks `completed`, on the merged base
    `base` when it has one."""
    return LaneOutcome(
        kind="done", story=w.ids[story], level=level, completed=tuple(w.ids[subtask] for subtask in completed), base=base,
    )


def lane_blocked(w: Wired, story: str, subtask: str) -> LaneOutcome:
    """The outcome of the first-wave story `story` that led the escalation, at the review of its `subtask`."""
    return LaneOutcome(
        kind="escalated", story=w.ids[story], level=0, subtask=w.ids[subtask], failed_phase="review",
        detail=BLOCKED_DETAIL, primary=True,
    )


def stored(w: Wired, lanes: Lanes) -> dict[str, str]:
    """The title of each story and subtask of the run of `lanes` with its status as the store holds it now."""
    titles = titled(w)
    run = w.run(lanes.run_id)
    assert run is not None
    return {titles[row.card_id]: row.status for story in run.stories for row in (story, *story.subtasks)}


def marks(w: Wired, lanes: Lanes) -> list[tuple[str, str]]:
    """Each subtask of the run of `lanes` the store recorded `started` or `done`, with that status, once each, in the
    order of its events; a merged base's resolver is `base <story's title>`."""
    titles = titled(w)
    names = {**titles, **{f"base-{card}": f"base {title}" for card, title in titles.items()}}
    with w.app.run_store.connect() as connection:
        rows = connection.execute(
            "SELECT card_id, payload FROM events WHERE run_id = ? AND kind = 'subtask_upsert' ORDER BY seq",
            (lanes.run_id,),
        ).fetchall()
    seen = [(names[row["card_id"]], json.loads(row["payload"])["status"]) for row in rows]
    return [mark for mark in dict.fromkeys(seen) if mark[1] in ("started", "done")]


def a_finished_branch(w: Wired, lanes: Lanes, story: str) -> str:
    """The branch the closed story `story` ends on, made from `main` with one commit that adds `<story>.txt`."""
    branch = lanes.plan.tips[w.ids[story]]
    git(REPO, "checkout", "-q", "-b", branch, "main")
    (REPO / f"{story}.txt").write_text(f"{story}\n", encoding="utf-8")
    git(REPO, "add", "--all")
    git(REPO, "commit", "-q", "-m", f"finish {story}")
    git(REPO, "checkout", "-q", "main")
    return branch


def reopened(w: Wired, lanes: Lanes, story: str) -> Lanes:
    """`lanes` with the closed story `story` of its plan open: one with no subtasks, which no preflight plans."""
    stories = tuple(
        replace(each, status="todo") if each.id == w.ids[story] else each for each in lanes.plan.stories
    )
    return replace(lanes, plan=replace(lanes.plan, stories=stories))


def branch_exists(branch: str) -> bool:
    return bool(git(REPO, "branch", "--list", branch).strip())


def holds_work_of(branch: str, *tips: str) -> bool:
    """Whether `branch` holds every commit each of `tips` ends on."""
    held = git(REPO, "rev-list", branch).split()
    return all(git(REPO, "rev-parse", tip).strip() in held for tip in tips)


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
    assert (x_stop.triggered, x_stop.primary, y_stop.triggered, y_stop.primary) == (False, None, False, None)
    assert (slots.peak, slots.held) == (2, 0)


def signaling_a_comment_on(w: Wired, card: str, monkeypatch: pytest.MonkeyPatch) -> threading.Event:
    """An event set when the board of `w` is about to take its first comment on `card`, which a lane posts only after
    it recorded what the comment tells."""
    commented = threading.Event()
    board = w.app.ports.runs.board
    real = board.comment_add

    def comment_add(card_id: str, *args: Any, **kwargs: Any) -> Any:
        if card_id == card:
            commented.set()
        return real(card_id, *args, **kwargs)

    monkeypatch.setattr(board, "comment_add", comment_add)
    return commented


def test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending(monkeypatch):
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1", "b2"], "C": ["c1"]}, blocked_by={"C": ["A"]}))
    b_running = threading.Event()
    a_commented = signaling_a_comment_on(w, w.ids["a1"], monkeypatch)
    stop = StopSignal()

    with recorded(w, "M") as lanes:
        playing = agents(
            w, lanes, holds={"a1": waits(b_running), "b1": b_running.set, "b2": waits(a_commented)},
            plays={"a1": BLOCKED},
        )

        outcomes = asyncio.run(lanes.supervise(stop, max_concurrent=3))

    assert outcomes == [
        lane_blocked(w, "A", "a1"),
        lane_done(w, "B", "b1", "b2"),
        LaneOutcome(kind="pending", story=w.ids["C"], level=1),
    ]
    assert sorted(playing.driven) == ["a1", "b1", "b2"]
    assert stored(w, lanes) == {
        "A": "escalated", "a1": "escalated", "B": "done", "b1": "done", "b2": "done", "C": "pending", "c1": "pending",
    }
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_lane_waiting_for_a_slot_when_a_sibling_escalates_gets_the_slot_and_runs():
    w = a_board(a_milestone("M", {"F": ["f1"], "N": ["n1"]}))
    slots = CountingSlots(1)
    stop = StopSignal()

    def f1() -> None:
        assert slots.someone_waits.wait(HANG_GUARD)

    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, holds={"f1": f1}, plays={"f1": BLOCKED}, slots=slots)

        outcomes = asyncio.run(lanes.supervise(stop, max_concurrent=3, slots=slots))

    assert outcomes == [lane_blocked(w, "F", "f1"), lane_done(w, "N", "n1")]
    assert playing.driven == ["f1", "n1"]
    assert stored(w, lanes) == {"F": "escalated", "f1": "escalated", "N": "done", "n1": "done"}
    assert (stop.triggered, stop.primary) == (False, None)
    assert (slots.acquired, slots.held, slots.waiting) == (2, 0, 0)


@pytest.mark.parametrize("answer, primary, requested", [
    pytest.param(lambda stop: stop.trigger(GHOST), GHOST, None, id="a lane error"),
    pytest.param(lambda stop: stop.request("pause"), None, "pause", id="a pause"),
])
def test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped(answer, primary, requested):
    w = a_board(a_milestone("M", {"F": ["f1"], "N": ["n1"], "Q": ["q1"]}))
    slots = CountingSlots(2)
    second_running = threading.Event()
    agent = Parking()
    stop = StopSignal()

    def f1() -> None:
        assert slots.someone_waits.wait(HANG_GUARD)
        assert second_running.wait(HANG_GUARD)
        answer(stop)

    def n1() -> None:
        stop.register(agent)
        second_running.set()
        assert agent.paused.wait(HANG_GUARD)

    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, holds={"f1": f1, "n1": n1}, slots=slots)

        outcomes = asyncio.run(lanes.supervise(stop, max_concurrent=3, slots=slots))

    parked = [
        LaneOutcome(
            kind="stopped", story=w.ids[story], level=0, subtask=w.ids[subtask], before_phase="mark_in_progress",
            warnings=(f"re-applied the mark 'in_progress' on {w.ids[subtask]}: the board said 'todo'",),
        )
        for story, subtask in (("F", "f1"), ("N", "n1"))
    ]
    assert outcomes == [
        parked[0],
        parked[1],
        LaneOutcome(kind="stopped", story=w.ids["Q"], level=0, subtask=w.ids["q1"], before_phase=None),
    ]
    assert sorted(playing.driven) == ["f1", "n1"]
    assert (stored(w, lanes)["Q"], stored(w, lanes)["q1"]) == ("stopped", "pending")
    assert (stop.triggered, stop.primary, stop.requested) == (True, primary, requested)
    assert (slots.acquired, slots.held, slots.waiting) == (2, 0, 0)


@pytest.mark.parametrize("fire", [
    pytest.param(lambda stop: stop.request("pause"), id="a pause"),
    pytest.param(lambda stop: stop.request("cancel"), id="a cancel"),
    pytest.param(lambda stop: stop.trigger(GHOST), id="an escalation"),
])
@pytest.mark.parametrize("fired", [pytest.param("while it waits", id="queued"), pytest.param("before", id="already fired")])
def test_a_lane_queued_on_a_slot_another_run_holds_ends_stopped_without_it(fire, fired):
    w = a_board(a_milestone("M", {"Q": ["q1"]}))
    slots = CountingSlots(1)
    stop = StopSignal()

    async def beside_another_run(lanes: Lanes) -> tuple[bool, list[LaneOutcome]]:
        await slots.acquire()
        if fired == "before":
            fire(stop)
        task = asyncio.create_task(lanes.supervise(stop, slots=slots))
        if fired != "before":
            assert await asyncio.to_thread(slots.someone_waits.wait, HANG_GUARD)
            fire(stop)
        ended, _ = await asyncio.wait({task}, timeout=HANG_GUARD)
        ended_while_held = task in ended
        slots.release()
        return ended_while_held, await task

    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, slots=slots)

        ended_while_held, outcomes = asyncio.run(beside_another_run(lanes))

    assert ended_while_held is True
    assert outcomes == [LaneOutcome(kind="stopped", story=w.ids["Q"], level=0, subtask=w.ids["q1"])]
    assert stored(w, lanes) == {"Q": "stopped", "q1": "pending"}
    assert (playing.driven, slots.acquired, slots.held, slots.waiting) == ([], 1, 0, 0)


def holding_until_aborted(
    stop: StopSignal, running: threading.Event, aborted: threading.Event, release: threading.Event, seen: list[str],
) -> Hold:
    def hold() -> None:
        stop.on_abort(aborted.set)
        running.set()
        assert aborted.wait(HANG_GUARD)
        seen.append("aborted")
        assert release.wait(HANG_GUARD)
        seen.append("returned")

    return hold


async def turns(count: int = 100) -> None:
    for _ in range(count):
        await asyncio.sleep(0)


@pytest.mark.parametrize("raised", [
    pytest.param(KeyboardInterrupt(), id="a KeyboardInterrupt"),
    pytest.param(Killed(), id="a plain BaseException"),
])
def test_a_base_exception_in_one_lane_stops_the_others_agents_and_waits_for_its_thread(raised):
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"]}))
    b_running, aborted, release = threading.Event(), threading.Event(), threading.Event()
    seen: list[str] = []
    stop = StopSignal()

    def a1() -> None:
        assert b_running.wait(HANG_GUARD)
        raise raised

    def releasing() -> None:
        assert aborted.wait(HANG_GUARD)
        seen.append("releasing")
        release.set()

    helper = threading.Thread(target=releasing)

    async def supervised(lanes: Lanes) -> None:
        helper.start()
        try:
            await lanes.supervise(stop, max_concurrent=2)
        finally:
            seen.append("ended")

    with recorded(w, "M") as lanes:
        agents(w, lanes, holds={"a1": a1, "b1": holding_until_aborted(stop, b_running, aborted, release, seen)})

        try:
            with pytest.raises(type(raised)) as caught:
                asyncio.run(supervised(lanes))
        finally:
            release.set()
            helper.join(HANG_GUARD)

    assert caught.value is raised
    assert [mark for mark in seen if mark != "aborted"] == ["releasing", "returned", "ended"]
    assert stored(w, lanes) == dict.fromkeys(["A", "a1", "B", "b1"], "started")
    assert (stop.aborted, stop.primary) == (True, None)


def test_a_cancelled_supervise_stops_its_lanes_agents_and_ends_only_after_their_threads():
    w = a_board(a_milestone("M", {"A": ["a1"]}))
    running, aborted, release = threading.Event(), threading.Event(), threading.Event()
    seen: list[str] = []
    slots = CountingSlots(1)
    stop = StopSignal()

    async def cancelled(lanes: Lanes) -> tuple[bool, bool, int]:
        task = asyncio.create_task(lanes.supervise(stop, slots=slots))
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

    with recorded(w, "M") as lanes:
        agents(w, lanes, holds={"a1": holding_until_aborted(stop, running, aborted, release, seen)})

        try:
            answered = asyncio.run(cancelled(lanes))
        finally:
            release.set()

    assert seen == ["aborted", "returned", "ended"]
    assert (answered, slots.held, stop.aborted) == ((False, False, 1), 0, True)


def test_a_story_starts_when_its_blocker_finishes_not_after_its_wave():
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"], "C": ["c1"]}, blocked_by={"C": ["A"]}))
    c_started = threading.Event()
    with recorded(w, "M") as lanes:
        agents(w, lanes, holds={"b1": waits(c_started), "c1": c_started.set})

        outcomes = asyncio.run(lanes.supervise(StopSignal(), max_concurrent=3))

    assert outcomes == [lane_done(w, "A", "a1"), lane_done(w, "B", "b1"), lane_done(w, "C", "c1", level=1)]


def test_a_chain_finishes_with_one_slot():
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"], "C": ["c1"]}, blocked_by={"B": ["A"], "C": ["B"]}))
    with recorded(w, "M") as lanes:
        playing = agents(w, lanes)

        outcomes = asyncio.run(lanes.supervise(StopSignal(), max_concurrent=1))

    assert playing.driven == ["a1", "b1", "c1"]
    assert outcomes == [
        lane_done(w, "A", "a1"), lane_done(w, "B", "b1", level=1), lane_done(w, "C", "c1", level=2),
    ]


def test_a_story_behind_a_subtask_less_story_waits_for_the_blocker_beneath():
    w = a_board(
        a_milestone("M", {"A": ["a1"], "J": [], "C": ["c1"]}, blocked_by={"J": ["A"], "C": ["J"]}, closed=["J"]),
    )
    with recorded(w, "M") as lanes:
        agents(w, lanes)

        outcomes = asyncio.run(lanes.supervise(StopSignal(), max_concurrent=3))

    assert marks(w, lanes) == [("a1", "started"), ("a1", "done"), ("c1", "started"), ("c1", "done")]
    assert outcomes == [lane_done(w, "A", "a1"), lane_done(w, "C", "c1")]


def test_a_story_with_nothing_left_takes_no_slot():
    w = a_board(a_milestone(
        "M", {"A": ["a1"], "B": ["b1"], "J": [], "D": ["d1"], "S": ["s1"]}, blocked_by={"J": ["A", "B"], "D": ["A"]},
        closed=["A", "B", "J", "D"],
    ))
    slots = CountingSlots(1)
    with recorded(w, "M") as held:
        lanes = reopened(w, held, "J")
        tips = [a_finished_branch(w, lanes, story) for story in ("A", "B")]
        playing = agents(w, lanes, slots=slots)

        outcomes = asyncio.run(lanes.supervise(StopSignal(), max_concurrent=3, slots=slots))

    root = lanes.plan.roots[w.ids["J"]]
    assert slots.acquired == 2
    assert playing.driven == ["s1"]
    assert holds_work_of(root.branch, *tips)
    assert outcomes == [lane_done(w, "S", "s1"), lane_done(w, "J", level=None, base=root)]


def test_a_milestone_with_no_stories_has_nothing_to_run():
    w = a_board(a_milestone("M", {}))
    with recorded(w, "M") as lanes:
        outcomes = asyncio.run(lanes.supervise(StopSignal()))

    assert (outcomes, stored(w, lanes), w.fakes.launcher.calls, w.fakes.commands.calls) == ([], {}, [], [])


def test_each_story_is_a_node_forwarding_its_tip_to_its_dependents():
    w = a_board(a_milestone(
        "M", {"A": ["a1"], "B": ["b1"], "C": ["c1"]}, blocked_by={"B": ["A"], "C": ["A", "B"]}, closed=["A"],
    ))
    with recorded(w, "M") as lanes:
        a_finished_branch(w, lanes, "A")
        agents(w, lanes)

        outcomes = asyncio.run(lanes.supervise(StopSignal()))

    tips = {story: lanes.plan.tips[w.ids[story]] for story in ("A", "B", "C")}
    root = lanes.plan.roots[w.ids["C"]]
    assert holds_work_of(tips["B"], tips["A"])
    assert holds_work_of(root.branch, tips["A"], tips["B"])
    assert holds_work_of(tips["C"], root.branch)
    assert outcomes == [lane_done(w, "B", "b1"), lane_done(w, "C", "c1", level=1, base=root)]


@pytest.mark.parametrize("stories, blocked_by, closed, expected", [
    pytest.param(
        {"A": ["a1"], "B": ["b1"], "C": ["c1"], "E": ["e1"]}, {"C": ["A", "B"], "E": ["C"]}, ["B"],
        [("A", "escalated"), ("C", "pending"), ("E", "pending")], id="a merged story",
    ),
    pytest.param(
        {"A": ["a1"], "B": ["b1"], "J": [], "D": ["d1"]}, {"J": ["A", "B"], "D": ["J"]}, ["B", "J"],
        [("A", "escalated"), ("D", "pending")], id="a subtask-less merged story",
    ),
])
def test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base(stories, blocked_by, closed, expected):
    w = a_board(a_milestone("M", stories, blocked_by=blocked_by, closed=closed))
    stop = StopSignal()
    with recorded(w, "M") as held:
        lanes = reopened(w, held, "J") if "J" in stories else held
        a_finished_branch(w, lanes, "B")
        playing = agents(w, lanes, plays={"a1": BLOCKED})

        outcomes = asyncio.run(lanes.supervise(stop))

    [base] = [root.branch for root in lanes.plan.roots.values() if root.kind == "merged"]
    titles = titled(w)
    assert [(titles[outcome.story], outcome.kind) for outcome in outcomes] == expected
    assert outcomes[0] == lane_blocked(w, "A", "a1")
    assert playing.driven == ["a1"]
    assert (branch_exists(lanes.plan.tips[w.ids["A"]]), branch_exists(base)) == (True, False)
    assert not worktree_for(REPO, base).exists()
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_merged_story_runs_after_every_blocker_and_its_dependent_after_it():
    w = a_board(a_milestone(
        "M", {"A": ["a1"], "B": ["b1"], "D": ["d1"], "C": ["c1"]}, blocked_by={"D": ["A"], "C": ["B", "D"]},
    ))
    b_driving = threading.Event()
    with recorded(w, "M") as lanes:
        agents(w, lanes, holds={"b1": b_driving.set, "a1": waits(b_driving)})

        outcomes = asyncio.run(lanes.supervise(StopSignal()))

    order = marks(w, lanes)
    root = lanes.plan.roots[w.ids["C"]]
    base = order.index(("base C", "started"))
    assert order.index(("b1", "done")) < base
    assert order.index(("d1", "done")) < base < order.index(("c1", "started"))
    assert holds_work_of(root.branch, *(lanes.plan.tips[w.ids[story]] for story in ("B", "D")))
    assert outcomes == [
        lane_done(w, "A", "a1"), lane_done(w, "B", "b1"), lane_done(w, "D", "d1", level=1),
        lane_done(w, "C", "c1", level=2, base=root),
    ]


@pytest.mark.parametrize("closed, expected", [
    pytest.param(["A", "B"], {"git", "suite"}, id="clean merges"),
    pytest.param([], {"agent", "git", "suite"}, id="a conflict resolved by the integrate walk"),
])
def test_a_merged_bases_git_and_verify_calls_run_off_the_event_loop_thread(monkeypatch, closed, expected):
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"], "C": ["c1"]}, blocked_by={"C": ["A", "B"]}, closed=closed))
    calls: list[tuple[str, int, str]] = []

    def spied(edge: str, real: Callable[..., object]) -> Callable[..., object]:
        def call(*args: object, **kwargs: object) -> object:
            calls.append((edge, threading.get_ident(), str((args, kwargs))))
            return real(*args, **kwargs)

        return call

    with recorded(w, "M") as lanes:
        for story in closed:
            a_finished_branch(w, lanes, story)
        agents(w, lanes)
        monkeypatch.setattr(w.fakes.git, "run", spied("git", w.fakes.git.run))
        monkeypatch.setattr(w.fakes.commands, "run", spied("suite", w.fakes.commands.run))
        monkeypatch.setattr(w.fakes.launcher, "launch", spied("agent", w.fakes.launcher.launch))

        outcomes = asyncio.run(lanes.supervise(StopSignal()))

    root = lanes.plan.roots[w.ids["C"]]
    worktree = str(worktree_for(REPO, root.branch))
    assert outcomes[-1] == lane_done(w, "C", "c1", level=0 if closed else 1, base=root)
    assert {edge for edge, _, given in calls if worktree in given} == expected
    assert [given for _, thread, given in calls if thread == threading.get_ident()] == []


@pytest.mark.parametrize("plays, order, escalated", [
    pytest.param({}, [("b1", "started"), ("b1", "done"), ("e1", "started"), ("e1", "done")], False, id="B finishes"),
    pytest.param({"b1": BLOCKED}, [("b1", "started")], True, id="B escalates"),
])
def test_a_done_merged_storys_dependent_waits_for_its_blockers(plays, order, escalated):
    w = a_board(a_milestone(
        "M", {"A": ["a1"], "B": ["b1"], "C": ["c1"], "E": ["e1"]}, blocked_by={"C": ["A", "B"], "E": ["C"]},
        closed=["A", "C"],
    ))
    with recorded(w, "M") as lanes:
        a_finished_branch(w, lanes, "C")
        agents(w, lanes, plays=plays)

        outcomes = asyncio.run(lanes.supervise(StopSignal()))

    assert marks(w, lanes) == order
    assert outcomes == (
        [lane_blocked(w, "B", "b1"), LaneOutcome(kind="pending", story=w.ids["E"], level=0)] if escalated
        else [lane_done(w, "B", "b1"), lane_done(w, "E", "e1")]
    )


def test_a_story_missing_from_the_plans_roots_raises_before_any_lane():
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"]}, blocked_by={"B": ["A"]}))
    with recorded(w, "M") as lanes:
        playing = agents(w, lanes)
        lanes.plan.roots.pop(w.ids["B"])

        with pytest.raises(KeyError, match=w.ids["B"]):
            asyncio.run(lanes.supervise(StopSignal()))

    assert (playing.driven, set(stored(w, lanes).values())) == ([], {"pending"})


def test_a_blocker_that_is_no_story_raises_before_any_lane():
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"]}, blocked_by={"B": ["A"]}))
    with recorded(w, "M") as lanes:
        playing = agents(w, lanes)
        lanes.plan.roots[w.ids["B"]] = RootPlan(kind="tip", branch="m7/elsewhere", blockers=(GHOST,))

        with pytest.raises(KeyError, match=GHOST):
            asyncio.run(lanes.supervise(StopSignal()))

    assert (playing.driven, set(stored(w, lanes).values())) == ([], {"pending"})


def test_every_lane_gets_the_watch():
    w = a_board(a_milestone("M", {"A": ["a1", "a2"], "B": ["b1"], "C": ["c1"]}, blocked_by={"C": ["A"]}))
    stop = StopSignal()
    with recorded(w, "M") as lanes:
        watch = watching(w)
        agents(w, lanes)

        outcomes = asyncio.run(lanes.supervise(stop, watch=watch))

    assert outcomes == [lane_done(w, "A", "a1", "a2"), lane_done(w, "B", "b1"), lane_done(w, "C", "c1", level=1)]
    assert watch.taken == {w.ids[subtask] for subtask in ("a1", "a2", "b1", "c1")}
    assert watch.asked is False
    assert (stop.triggered, stop.primary) == (False, None)


def test_no_watch_is_as_before():
    w = a_board(a_milestone("M", {"A": ["a1", "a2"], "B": ["b1"]}))
    changed = threading.Event()
    stop = StopSignal()

    def a1() -> None:
        added(w, [CardSeed("a3", parent="A")])
        changed.set()

    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, holds={"a1": a1, "b1": waits(changed)}, plays={"b1": BLOCKED})

        outcomes = asyncio.run(lanes.supervise(stop))

    assert outcomes == [lane_done(w, "A", "a1", "a2"), lane_blocked(w, "B", "b1")]
    assert sorted(playing.driven) == ["a1", "a2", "b1"]
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_lane_that_yields_keeps_only_its_dependents_from_starting_and_the_stop_is_not_fired():
    w = a_board(a_milestone("M", {"A": ["a1", "a2"], "B": ["b1"], "C": ["c1"]}, blocked_by={"C": ["A"]}))
    b_in_hand, changed = threading.Event(), threading.Event()
    stop = StopSignal()

    def a1() -> None:
        assert b_in_hand.wait(HANG_GUARD)
        added(w, [CardSeed("a3", parent="A")])
        changed.set()

    def b1() -> None:
        b_in_hand.set()
        assert changed.wait(HANG_GUARD)

    with recorded(w, "M") as lanes:
        watch = watching(w)
        playing = agents(w, lanes, holds={"a1": a1, "b1": b1})

        outcomes = asyncio.run(lanes.supervise(stop, watch=watch))

    assert outcomes == [
        LaneOutcome(kind="stopped", story=w.ids["A"], level=0, subtask=w.ids["a2"], completed=(w.ids["a1"],)),
        lane_done(w, "B", "b1"),
        LaneOutcome(kind="pending", story=w.ids["C"], level=1),
    ]
    assert sorted(playing.driven) == ["a1", "b1"]
    assert (stop.triggered, stop.primary) == (False, None)
    assert watch.asked is True
    assert watch.taken == {w.ids["a1"], w.ids["b1"]}


def test_a_card_in_hand_in_another_lane_ends_before_supervise_returns(monkeypatch):
    w = a_board(a_milestone("M", {"A": ["a1", "a2"], "B": ["b1"]}))
    b_in_hand = threading.Event()
    stop = StopSignal()

    def a1() -> None:
        assert b_in_hand.wait(HANG_GUARD)
        retitled(w, "b1", "b1 renamed")
        added(w, [CardSeed("a3", parent="A")])

    with recorded(w, "M") as lanes:
        watch = watching(w)
        yielded = signaling_a_yield(watch, monkeypatch)

        def b1() -> None:
            b_in_hand.set()
            assert yielded.wait(HANG_GUARD)

        playing = agents(w, lanes, holds={"a1": a1, "b1": b1})

        outcomes = asyncio.run(lanes.supervise(stop, watch=watch))
        held = stored(w, lanes)

    assert outcomes == [
        LaneOutcome(kind="stopped", story=w.ids["A"], level=0, subtask=w.ids["a2"], completed=(w.ids["a1"],)),
        lane_done(w, "B", "b1"),
    ]
    assert (held["b1"], held["B"]) == ("done", "done")
    assert playing.agents["b1"].launches[-1].phase == "review"
    assert (stop.triggered, stop.primary) == (False, None)


def test_after_one_lane_escalated_the_others_finish_their_stories_though_the_board_changed(monkeypatch):
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1", "b2"]}))
    b_in_hand = threading.Event()
    stop = StopSignal()

    def a1() -> None:
        assert b_in_hand.wait(HANG_GUARD)
        added(w, [CardSeed("b3", parent="B")])
        retitled(w, "b2", "b2 renamed")

    with recorded(w, "M") as lanes:
        watch = watching(w)
        settled = signaling_settle(watch, monkeypatch)

        def b1() -> None:
            b_in_hand.set()
            assert settled.wait(HANG_GUARD)

        playing = agents(w, lanes, holds={"a1": a1, "b1": b1}, plays={"a1": BLOCKED})

        outcomes = asyncio.run(lanes.supervise(stop, watch=watch))

    assert outcomes == [lane_blocked(w, "A", "a1"), lane_done(w, "B", "b1", "b2")]
    assert sorted(playing.driven) == ["a1", "b1", "b2"]
    assert watch.asked is False
    assert w.ids["b2"] in watch.taken
    assert (stop.triggered, stop.primary) == (False, None)


def test_after_one_lane_escalated_a_lane_stops_before_a_card_canceled_since(monkeypatch):
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1", "b2"]}))
    stop = StopSignal()

    with recorded(w, "M") as lanes:
        watch = watching(w)
        settled = signaling_settle(watch, monkeypatch)

        def b1() -> None:
            assert settled.wait(HANG_GUARD)
            marked(w, "b2", "canceled")

        playing = agents(w, lanes, holds={"b1": b1}, plays={"a1": BLOCKED})

        outcomes = asyncio.run(lanes.supervise(stop, watch=watch))
        written = marks(w, lanes)

    assert outcomes == [
        lane_blocked(w, "A", "a1"),
        LaneOutcome(kind="stopped", story=w.ids["B"], level=0, subtask=w.ids["b2"], completed=(w.ids["b1"],)),
    ]
    assert "b2" not in playing.driven
    assert [card for card, _ in written if card == "b2"] == []
    assert w.ids["b2"] not in watch.taken
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_lane_waiting_for_a_slot_when_a_sibling_escalates_asks_the_settled_watch_and_runs(monkeypatch):
    w = a_board(a_milestone("M", {"F": ["f1"], "N": ["n1"]}))
    slots = CountingSlots(1)
    stop = StopSignal()

    def f1() -> None:
        assert slots.someone_waits.wait(HANG_GUARD)
        added(w, [CardSeed("n2", parent="N")])

    with recorded(w, "M") as lanes:
        watch = watching(w)
        settled = signaling_settle(watch, monkeypatch)
        playing = agents(w, lanes, holds={"f1": f1}, plays={"f1": BLOCKED}, slots=slots)

        outcomes = asyncio.run(lanes.supervise(stop, slots=slots, watch=watch))

    assert outcomes == [lane_blocked(w, "F", "f1"), lane_done(w, "N", "n1")]
    assert playing.driven == ["f1", "n1"]
    assert settled.is_set()
    assert watch.taken == {w.ids["f1"], w.ids["n1"]}
    assert (slots.acquired, slots.held, slots.waiting) == (2, 0, 0)


def test_a_base_exception_from_a_lane_leaves_the_watch_unsettled(monkeypatch):
    w = a_board(a_milestone("M", {"A": ["a1"]}))
    raised = Killed()
    stop = StopSignal()

    def a1() -> None:
        raise raised

    with recorded(w, "M") as lanes:
        watch = watching(w)
        settled = signaling_settle(watch, monkeypatch)
        agents(w, lanes, holds={"a1": a1})

        with pytest.raises(Killed) as caught:
            asyncio.run(lanes.supervise(stop, watch=watch))

    assert caught.value is raised
    assert not settled.is_set()
    assert stop.aborted is True
