import asyncio
import threading
from collections.abc import Awaitable, Callable, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import NOW, REPO, fresh_sandbox
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Answers, Passes
from tests.modules.runs.application.services.milestone_program import CallingAgent, joined, phases, playing, written
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    a_tip,
    added,
    endless,
    events,
    marked,
    moved,
    rechained,
    wired,
)
from tests.modules.runs.builders import a_board_prefix
from tests.modules.runs.graph_works import Killed
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.ports.milestone_statuses import MilestoneStatuses
from unlit.modules.runs.application.services.board_milestone_service import BoardMilestoneService
from unlit.modules.runs.application.services.board_run_service import (
    BLOCKER_POLL_SECONDS,
    UNREADABLE_POLLS,
    BoardRunService,
    Pause,
)
from unlit.modules.runs.application.services.live_board_service import LiveBoardService
from unlit.modules.runs.application.services.replan_service import BOARD_WAIT_POLLS
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import ClaimedError
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig
from unlit.modules.runs.domain.preflight import BoardPreflight

HANG_GUARD = 30.0
YIELDS = 100_000
"""How often a scripted pause yields to the event loop, at most, while it waits for another node to reach a read."""
PAST_STALE = 31.0
"""Seconds past which a lease that no longer heartbeats is no longer live in the store."""
OTHER_RUN = "20260930T075900Z-0000beef"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
SUITES = [(["uv", "run", "pytest", "-q"], a_result('{"findings": []}')), (["uv", "run", "pytest"], a_result())]
"""`CHECK`'s command printing a findings document with no finding, and `uv run pytest` passing."""
FAILING = [(["uv", "run", "pytest"], a_result(returncode=1))]
VERIFIED = ["uv run pytest"]
WORKTREES = REPO / ".claude/worktrees"
REVIEW_REFUSES_THE_SECOND = {"review": [Passes(), Answers({"ok": False})]}
"""The first subtask's review passes and every later review sends its work back."""


def a_milestone(n: int, blocked_by: Sequence[int] = (), status: str | None = None) -> list[CardSeed]:
    """`Milestone <n>`, blocked by `Milestone <each>` of `blocked_by`, with `Story <n>` and its one subtask, each set
    to `status` when one is given."""
    return [
        CardSeed(f"Milestone {n}", blocked_by=[f"Milestone {each}" for each in blocked_by], status=status),
        CardSeed(f"Story {n}", parent=f"Milestone {n}", status=status),
        CardSeed(f"Story {n} subtask 1", parent=f"Story {n}", status=status),
    ]


def worktrees(count: int) -> list[str]:
    """The worktrees of the subtask and the integration of each of the first `count` milestones `a_board` seeds, the
    `k`th milestone being `Milestone <k>` with the `k`th triple of `SPREAD_UUIDS` after the first, the board's own."""
    held = []
    for k in range(1, count + 1):
        milestone, subtask = 3 * k - 1, 3 * k + 1
        held += [
            str(WORKTREES / f"p{milestone:08x}/task-story-{k}-subtask-1-{subtask:08x}"),
            str(WORKTREES / f"p{milestone:08x}-integrate"),
        ]
    return held


def a_board(*milestones: tuple[int, tuple[int, ...]], done: Sequence[int] = (), **given: Any) -> Wired:
    """The program over `REPO` with `milestones` on its board, those of `done` with every card `done`, every card with
    its own short id, `SUITES` answering and the worktrees of `worktrees(3)` held; `REPO` is located."""
    seeds = [
        seed for n, blocked_by in milestones for seed in a_milestone(n, blocked_by, "done" if n in done else None)
    ]
    given = {"commands": SUITES, **given}
    w = wired(cards=seeds, uuids=SPREAD_UUIDS, directories=worktrees(3), initialized=True, **given)
    w.app.ports.runs.records.locate(REPO)
    return w


def run_board(w: Wired, service: BoardRunService | None = None, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {
        "root": REPO, "base_branch": "main", "branch_prefix_of": a_board_prefix, "commands": VERIFIED,
    }
    given.update(overrides)
    return (service or w.board_runs()).run(**given)


def preflight(w: Wired) -> BoardPreflight:
    return w.board_preflights().preflight(root=REPO, base_branch="main", branch_prefix_of=a_board_prefix)


def statuses(payload: dict[str, Any]) -> list[tuple[str, str]]:
    return [(entry["milestone_id"], entry["status"]) for entry in payload["milestones"]]


def milestone(w: Wired, n: int) -> str:
    return w.ids[f"Milestone {n}"]


def run_of(w: Wired, n: int) -> Run | None:
    """The run the store recorded for `Milestone <n>`, or `None`."""
    return w.run(mint_run_id(milestone(w, n), NOW))


def recorded(w: Wired) -> list[str]:
    """Each run the store holds an event of, in the order of their first events."""
    return list(dict.fromkeys(run_id for run_id, _kind in events(w)))


def recording(
    w: Wired,
    calls: dict[str, dict[str, Any]],
    log: list[tuple[str, str]] | None = None,
    statuses: MilestoneStatuses | None = None,
    pause: Pause | None = None,
    gate: Callable[[str], Awaitable[None]] | None = None,
    loop: Pause = endless,
) -> BoardRunService:
    """`w.board_runs(statuses, pause)` whose every milestone is run by the real milestone run, its keyword arguments
    noted first in `calls` under its id and `("run", id)` appended to `log`; with `gate`, the run then awaits
    `gate(id)` before it starts. Its live engine shares that milestone run and waits between picks with `loop`, which
    with `endless` wakes only when a run ends."""
    real = w.milestone_runs().run_async

    async def milestones(card_id: str, **given: Any) -> dict[str, Any]:
        calls[card_id] = given
        if log is not None:
            log.append(("run", card_id))
        if gate is not None:
            await gate(card_id)
        return await real(card_id, **given)

    shared = BoardMilestoneService(milestones, statuses or w.app.ports.runs.statuses, pause or endless)
    return BoardRunService(
        w.board_preflights(),
        shared,
        w.app.ports.runs.graph,
        pause or endless,
        LiveBoardService(w.board_preflights(), shared, w.app.ports.runs.board, loop),
    )


class Scripted:
    """A `MilestoneStatuses` answering `(card status, newest run status)` per milestone id from `answers` as it is at
    the call, `("todo", None)` for any other id; it notes each read in `log`; with `fails`, every read raises it."""

    def __init__(
        self,
        log: list[tuple[str, str]],
        answers: dict[str, tuple[str, str | None]],
        fails: Exception | None = None,
    ) -> None:
        self.log = log
        self.answers = answers
        self.fails = fails

    def card_status(self, milestone_id: str, root: Path) -> str:
        self.log.append(("card", milestone_id))
        if self.fails is not None:
            raise self.fails
        return self.answers.get(milestone_id, ("todo", None))[0]

    def latest_run_status(self, milestone_id: str, root: Path) -> str | None:
        self.log.append(("latest", milestone_id))
        if self.fails is not None:
            raise self.fails
        return self.answers.get(milestone_id, ("todo", None))[1]


def resumed_elsewhere(w: Wired) -> Scripted:
    """What a resume of `Milestone 1` in another process left: its integrate branch in `REPO`, and a reader that answers
    its card `done` and its newest run `done`, noting each read in its `log`."""
    a_tip(f"{a_prefix(milestone(w, 1))}-integrate")
    return Scripted([], {milestone(w, 1): ("done", "done")})


def misshapen_first(w: Wired) -> BoardPreflight:
    """The preflight of `w`'s board, after which `Story 1` gets a second subtask, so that `Milestone 1` raises a
    `CardShapeError` when it is run and escalates."""
    pre = preflight(w)
    added(w, [CardSeed("Story 1 subtask 2", parent="Story 1")])
    return pre


class Handed(ThreadPoolExecutor):
    """A worker pool that counts the calls handed to it."""

    def __init__(self) -> None:
        super().__init__()
        self.count = 0

    def submit(self, fn: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Future:
        self.count += 1
        return super().submit(fn, *args, **kwargs)


def test_a_board_with_nothing_open_is_ok_and_runs_nothing():
    w = a_board()

    payload = run_board(w)

    assert (payload, recorded(w), w.agent.launches) == (
        {"ok": True, "board": True, "levels": [], "milestones": [], "changes": []}, [], [],
    )


def test_an_empty_preflight_answers_inside_a_running_loop_without_starting_one():
    w = a_board()
    pre = preflight(w)

    async def inside() -> dict[str, Any]:
        return w.board_runs().engine(pre)

    assert asyncio.run(inside()) == {"ok": True, "board": True, "levels": [], "milestones": []}


def test_a_preflight_refusal_starts_no_milestone():
    w = a_board((1, ()), (2, ()))
    records = w.app.ports.runs.records
    with records.hold(OTHER_RUN, (card_claim(milestone(w, 2)),)) as token:
        records.hand_off(token)

    with pytest.raises(ClaimedError):
        run_board(w)

    assert (recorded(w), w.agent.launches) == ([OTHER_RUN], [])


def test_every_milestone_runs_on_one_shared_semaphore():
    w = a_board((1, ()), (2, ()))
    calls: dict[str, dict[str, Any]] = {}

    payload = run_board(w, recording(w, calls), max_concurrent=2)

    shared = [given["slots"] for given in calls.values()]
    after_run = shared[0].locked()

    async def acquired() -> list[bool]:
        held = []
        for _ in range(2):
            await shared[0].acquire()
            held.append(shared[0].locked())
        return held

    assert (statuses(payload), shared[0] is shared[1], after_run, asyncio.run(acquired())) == (
        [(milestone(w, 1), "done"), (milestone(w, 2), "done")], True, False, [False, True],
    )


def test_every_run_argument_reaches_each_milestone():
    w = a_board((1, ()), (2, (1,)))

    payload = run_board(
        w, max_concurrent=3, commands=VERIFIED, allow_no_verification=True, launcher="direct",
        isolation_warning="bwrap is old", harness_timeout=600.0, harness_timeouts={"review": 900.0},
        max_limit_wait_hours=6.0, checks=CHECK, task_edits=EDITS,
    )

    forwarded = {
        n: (
            run.base_branch, run.branch_prefix, run.config.verify, run.config.allow_no_verification, run.config.launcher,
            run.config.isolation_warning, run.config.max_concurrent_stories, run.config.harness_timeout,
            run.config.harness_timeouts, run.config.max_limit_wait_hours, run.config.check, run.config.task_edits,
        )
        for n in (1, 2) if (run := run_of(w, n)) is not None
    }
    common = (VERIFIED, True, "direct", "bwrap is old", 3, 600.0, {"review": 900.0}, 6.0, CHECK, EDITS)
    first, second = a_prefix(milestone(w, 1)), a_prefix(milestone(w, 2))
    assert (statuses(payload), forwarded) == (
        [(milestone(w, 1), "done"), (milestone(w, 2), "done")],
        {1: ("main", first, *common), 2: (f"{first}-integrate", second, *common)},
    )


def a_prefix(card_id: str) -> str:
    return f"p{card_id[:8]}"


def test_a_milestone_that_raises_is_escalated_and_blocks_only_its_dependents():
    w = a_board((1, ()), (2, ()), (3, (1,)))
    pre = preflight(w)
    added(w, [CardSeed("Story 1 subtask 2", parent="Story 1")])

    payload = w.board_runs().engine(pre, commands=VERIFIED)

    first, third = payload["milestones"][0], payload["milestones"][2]
    assert (payload["ok"], statuses(payload), sorted(first), first["error"].startswith("CardShapeError: "), third) == (
        False,
        [(milestone(w, 1), "escalated"), (milestone(w, 2), "done"), (milestone(w, 3), "blocked")],
        ["error", "milestone_id", "status"], True,
        {"milestone_id": milestone(w, 3), "status": "blocked", "blocked_by": [milestone(w, 1)]},
    )
    assert recorded(w) == [mint_run_id(milestone(w, 2), NOW)]


def test_a_milestone_that_does_not_finish_done_blocks_its_dependent():
    w = a_board((1, ()), (2, (1,)), commands=FAILING)

    payload = run_board(w)

    assert (payload["ok"], statuses(payload), payload["milestones"][0]["escalated"], payload["milestones"][1]) == (
        False, [(milestone(w, 1), "escalated"), (milestone(w, 2), "blocked")], True,
        {"milestone_id": milestone(w, 2), "status": "blocked", "blocked_by": [milestone(w, 1)]},
    )
    assert recorded(w) == [mint_run_id(milestone(w, 1), NOW)]


def a_two_blocker_preflight(w: Wired) -> BoardPreflight:
    nodes = {node.id: node for node in w.app.ports.runs.board.roots(repo_dir=REPO)}
    m1, m2, m3 = (nodes[milestone(w, n)] for n in (1, 2, 3))
    return BoardPreflight(
        root=REPO,
        base_branch="main",
        max_concurrent=1,
        levels=[[m1, m2], [m3]],
        milestones=[m1, m2, m3],
        prefixes={m.id: a_prefix(m.id) for m in (m1, m2, m3)},
        bases={m.id: "main" for m in (m1, m2, m3)},
        levels_payload=[{"level": 0, "milestones": [m1.id, m2.id]}, {"level": 1, "milestones": [m3.id]}],
    )


@pytest.mark.parametrize("plays, ran, third", [
    pytest.param({}, (1, 2, 3), "done", id="both-done"),
    pytest.param(REVIEW_REFUSES_THE_SECOND, (1, 2), "blocked", id="one-unclean"),
])
def test_a_two_blocker_milestone(plays, ran, third):
    w = a_board((1, ()), (2, ()), (3, (1, 2)), plays=plays)

    payload = w.board_runs().engine(a_two_blocker_preflight(w), commands=VERIFIED)

    expected = (
        {"milestone_id": milestone(w, 3), "status": "blocked", "blocked_by": [milestone(w, 2)]}
        if third == "blocked" else {"milestone_id": milestone(w, 3), "status": "done"}
    )
    entry = payload["milestones"][2]
    assert (recorded(w), {key: entry[key] for key in expected}, sorted(entry) == sorted(expected)) == (
        [mint_run_id(milestone(w, n), NOW) for n in ran], expected, third == "blocked",
    )


def test_an_already_done_blocker_is_satisfied():
    w = a_board((1, ()), (2, (1,)), done=(1,))

    payload = run_board(w)

    second = run_of(w, 2)
    assert (payload["ok"], statuses(payload), second is not None and second.base_branch) == (
        True, [(milestone(w, 2), "done")], "main",
    )


def test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run():
    w = a_board((1, ()), (2, (1,)), (3, ()))
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))

    payload = run_board(w)

    assert (payload["levels"], statuses(payload)) == (
        [{"level": 0, "milestones": [m1, m3]}, {"level": 1, "milestones": [m2]}],
        [(m1, "done"), (m3, "done"), (m2, "done")],
    )
    assert sorted(recorded(w)) == sorted(mint_run_id(each, NOW) for each in (m1, m2, m3))
    assert all(entry["run_id"] == mint_run_id(entry["milestone_id"], NOW) for entry in payload["milestones"])


def test_a_base_exception_from_one_milestone_ends_the_board_and_propagates():
    killed = Killed()
    w = a_board((1, ()), (2, ()), commands=[(["uv", "run", "pytest"], killed)])

    with pytest.raises(Killed) as caught:
        run_board(w)

    suites = [cwd for _argv, cwd, _env in w.fakes.commands.calls]
    assert (caught.value, [getattr(run_of(w, n), "status", None) for n in (1, 2)], suites) == (
        killed, ["started", "started"], worktrees(1)[:1],
    )


def test_engine_reads_nothing_from_the_board_again():
    w = a_board((1, ()), (2, (1,)))
    pre = preflight(w)
    later = added(w, a_milestone(3))["Milestone 3"]

    payload = w.board_runs().engine(pre, commands=VERIFIED)

    assert (payload["ok"], statuses(payload), w.run(mint_run_id(later, NOW))) == (
        True, [(milestone(w, 1), "done"), (milestone(w, 2), "done")], None,
    )


def test_engine_gives_the_payload_run_gives():
    through_run = run_board(a_board((1, ()), (2, (1,))))
    fresh_sandbox()
    second = a_board((1, ()), (2, (1,)))

    through_engine = second.board_runs().engine(
        preflight(second), branch_prefix_of=a_board_prefix, commands=VERIFIED,
    )

    assert (through_engine, through_engine["ok"]) == (through_run, True)


def test_a_board_run_without_a_limit_wait_hands_zero_to_each_milestone():
    w = a_board((1, ()), (2, (1,)))
    calls: dict[str, dict[str, Any]] = {}

    run_board(w, recording(w, calls))

    assert [given["max_limit_wait_hours"] for given in calls.values()] == [0.0, 0.0]


def test_a_board_run_without_harness_timeouts_hands_none_to_each_milestone():
    w = a_board((1, ()), (2, (1,)))
    calls: dict[str, dict[str, Any]] = {}

    run_board(w, recording(w, calls))

    assert [(given["harness_timeout"], given["harness_timeouts"]) for given in calls.values()] == [
        (None, None), (None, None),
    ]


def test_milestones_start_up_one_at_a_time_in_the_order_they_are_dispatched():
    w = a_board((1, ()), (2, ()))
    entered, go, lock = threading.Event(), threading.Event(), threading.Lock()
    gits: list[list[str]] = []
    git = w.fakes.git
    real = git.run

    def held(argv: Sequence[str], **given: Any) -> str:
        with lock:
            gits.append(list(argv))
            first = not entered.is_set()
            entered.set()
        if first:
            assert go.wait(HANG_GUARD)
        return real(argv, **given)

    git.run = held
    runs = w.milestone_runs()

    pool = Handed()

    async def both() -> tuple[list[list[str]], int]:
        asyncio.get_running_loop().set_default_executor(pool)
        started = [
            asyncio.create_task(runs.run_async(
                milestone(w, n), root=REPO, base_branch="main", branch_prefix=a_prefix(milestone(w, n)),
                commands=VERIFIED, slots=asyncio.Semaphore(1),
            ))
            for n in (1, 2)
        ]
        assert await asyncio.to_thread(entered.wait, HANG_GUARD)
        for _ in range(100):
            await asyncio.sleep(0)
        while_held = list(gits), pool.count
        go.set()
        await asyncio.gather(*started)
        return while_held

    gits_held, handed_held = asyncio.run(both())

    assert (len(gits_held), handed_held, recorded(w)) == (
        1, 2, [mint_run_id(milestone(w, n), NOW) for n in (1, 2)],
    )


def test_a_blocker_resumed_elsewhere_lets_its_dependent_run_once_after_the_re_read():
    w = a_board((1, ()), (2, (1,)))
    pre = misshapen_first(w)
    reader = resumed_elsewhere(w)
    log = reader.log
    calls: dict[str, dict[str, Any]] = {}

    payload = recording(w, calls, log, reader).engine(pre, commands=VERIFIED)

    m1, m2 = milestone(w, 1), milestone(w, 2)
    second = payload["milestones"][1]
    assert (statuses(payload), log, second["run_id"], calls[m2]["base_branch"]) == (
        [(m1, "escalated"), (m2, "done")],
        [("run", m1), ("card", m1), ("latest", m1), ("run", m2)],
        mint_run_id(m2, NOW), f"{a_prefix(m1)}-integrate",
    )


def test_an_unresumed_blocker_keeps_its_dependent_waiting_while_another_milestone_runs_then_blocks_it():
    w = a_board((1, ()), (2, ()), (3, (1,)))
    pre = misshapen_first(w)
    log: list[tuple[str, str]] = []
    pauses: list[float] = []
    go = asyncio.Event()

    async def gate(card_id: str) -> None:
        if card_id == milestone(w, 2):
            await go.wait()

    async def pause(seconds: float) -> None:
        pauses.append(seconds)
        log.append(("pause", ""))
        go.set()
        await endless(seconds)

    reader = Scripted(log, {milestone(w, 1): ("in_progress", "escalated")})
    payload = recording(w, {}, log, reader, pause, gate).engine(pre, commands=VERIFIED)

    m1, m2, m3 = milestone(w, 1), milestone(w, 2), milestone(w, 3)
    assert (statuses(payload), payload["milestones"][2], pauses, sorted(log[:2]), log[2:]) == (
        [(m1, "escalated"), (m2, "done"), (m3, "blocked")],
        {"milestone_id": m3, "status": "blocked", "blocked_by": [m1]},
        [BLOCKER_POLL_SECONDS], sorted([("run", m1), ("run", m2)]), [("card", m1), ("pause", ""), ("card", m1)],
    )
    assert recorded(w) == [mint_run_id(m2, NOW)]


def test_a_blocker_that_ended_done_is_never_re_read():
    w = a_board((1, ()), (2, (1,)))
    log: list[tuple[str, str]] = []

    payload = recording(w, {}, log, Scripted(log, {})).run(
        root=REPO, base_branch="main", branch_prefix_of=a_board_prefix, commands=VERIFIED,
    )

    assert (statuses(payload), log) == (
        [(milestone(w, 1), "done"), (milestone(w, 2), "done")], [("run", milestone(w, 1)), ("run", milestone(w, 2))],
    )


def test_a_re_read_that_raises_counts_as_not_landed():
    w = a_board((1, ()), (2, (1,)))
    pre = misshapen_first(w)
    log: list[tuple[str, str]] = []

    payload = recording(w, {}, log, Scripted(log, {}, fails=RuntimeError("board gone"))).engine(pre, commands=VERIFIED)

    m1, m2 = milestone(w, 1), milestone(w, 2)
    assert (statuses(payload), payload["milestones"][1], log) == (
        [(m1, "escalated"), (m2, "blocked")],
        {"milestone_id": m2, "status": "blocked", "blocked_by": [m1]},
        [("run", m1), ("card", m1)],
    )


def test_a_chain_behind_a_blocker_resumed_elsewhere_runs_in_order():
    w = a_board((1, ()), (2, (1,)), (3, (2,)))
    pre = misshapen_first(w)
    reader = resumed_elsewhere(w)
    log = reader.log

    payload = recording(w, {}, log, reader).engine(pre, commands=VERIFIED)

    m1, m2, m3 = milestone(w, 1), milestone(w, 2), milestone(w, 3)
    assert (statuses(payload), log) == (
        [(m1, "escalated"), (m2, "done"), (m3, "done")],
        [("run", m1), ("card", m1), ("latest", m1), ("run", m2), ("run", m3)],
    )


def test_the_program_s_own_re_read_blocks_a_dependent_whose_blocker_card_is_open():
    w = a_board((1, ()), (2, (1,)))
    pre = misshapen_first(w)

    payload = w.board_runs().engine(pre, commands=VERIFIED)

    assert payload["milestones"][1] == {"milestone_id": milestone(w, 2), "status": "blocked", "blocked_by": [milestone(w, 1)]}


def a_run_row(w: Wired, n: int, status: str, hours: int, story: str | None = None) -> None:
    """Record in the real store a run of `Milestone <n>` as it reads `status`, started `hours` after `NOW`; with `story`
    it is a run of that story only."""
    at = NOW + timedelta(hours=hours)
    card = milestone(w, n)
    run = Run(
        id=mint_run_id(card, at), workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=a_prefix(card),
        status=status, started_at=at, milestone_id=card, config=RunConfig(story_id=story),
    )
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)


def after_a_resume_elsewhere(w: Wired, *rows: tuple[str, int, str | None]) -> BoardPreflight:
    """The preflight of `w`'s board with `Milestone 1` escalating when run, its card then `done` and its integrate
    branch left in `REPO`, and each of `rows` (a status, the hours after `NOW`, a story) recorded as a run of it."""
    pre = misshapen_first(w)
    marked(w, "Milestone 1", "done")
    a_tip(f"{a_prefix(milestone(w, 1))}-integrate")
    for status, hours, story in rows:
        a_run_row(w, 1, status, hours, story)
    return pre


def test_the_program_s_own_re_read_lets_a_dependent_run_when_the_blocker_was_resumed_elsewhere():
    w = a_board((1, ()), (2, (1,)))
    pre = after_a_resume_elsewhere(w, ("done", 1, None))

    payload = recording(w, {}).engine(pre, commands=VERIFIED)

    assert statuses(payload) == [(milestone(w, 1), "escalated"), (milestone(w, 2), "done")]


@pytest.mark.parametrize(
    "rows",
    [
        pytest.param((("done", 1, None), ("escalated", 2, None)), id="the-newest-milestone-run-decides"),
        pytest.param((("escalated", 1, None), ("done", 2, "story-id")), id="a-story-run-is-not-the-milestones-run"),
    ],
)
def test_the_program_s_own_re_read_keeps_a_dependent_blocked_by_the_blockers_real_runs(rows):
    w = a_board((1, ()), (2, (1,)))
    pre = after_a_resume_elsewhere(w, *rows)

    payload = recording(w, {}).engine(pre, commands=VERIFIED)

    assert statuses(payload)[1] == (milestone(w, 2), "blocked")


def test_the_program_s_own_re_read_lets_a_dependent_run_when_the_blocker_card_is_done_and_has_no_run():
    w = a_board((1, ()), (2, (1,)))
    pre = after_a_resume_elsewhere(w)

    payload = recording(w, {}).engine(pre, commands=VERIFIED)

    assert statuses(payload)[1] == (milestone(w, 2), "done")


def a_live_milestone_run(w: Wired, n: int) -> tuple[str, str]:
    """A run of `Milestone <n>` started an hour before `NOW`, recorded `started` in the real store and holding its
    milestone card under a live lease of this process, as its id and lease token."""
    card = milestone(w, n)
    at = NOW - timedelta(hours=1)
    run = Run(
        id=mint_run_id(card, at), workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=a_prefix(card),
        status="started", started_at=at, milestone_id=card,
    )
    records = w.app.ports.runs.records
    with records.hold(run.id, (card_claim(card),)) as token:
        records.record_run(run)
        records.hand_off(token)
    return run.id, token


def ended(w: Wired, n: int, run_id: str, token: str, status: str, card: str = "done") -> None:
    """The live run `run_id` of `Milestone <n>` ends as `status`: its lease `token` released, its row then recorded with
    that status and its card marked `card`, its story and subtask `done` when both are `done`."""
    records = w.app.ports.runs.records
    records.release_handed_off(run_id, token)
    run = w.run(run_id)
    assert run is not None
    with records.hold(run_id, ()):
        records.record_run(run.model_copy(update={"status": status}))
    marked(w, f"Milestone {n}", card)
    if (status, card) == ("done", "done"):
        for title in (f"Story {n} subtask 1", f"Story {n}"):
            marked(w, title, "done")


def ending(
    w: Wired, n: int, run: tuple[str, str], status: str, after: int = 1, log: list[tuple[str, str]] | None = None,
    card: str = "done",
) -> Pause:
    """A pause that returns at once, noting `("pause", "")` in `log` when one is given, and that ends the live run `run`
    (its id and lease token) of `Milestone <n>` as `ended` does with `status` and `card` on its `after`th call."""
    calls: list[float] = []

    async def pause(seconds: float) -> None:
        calls.append(seconds)
        if log is not None:
            log.append(("pause", ""))
        if len(calls) == after:
            ended(w, n, *run, status, card)

    return pause


def test_an_adopted_milestone_is_never_run_and_an_independent_one_runs():
    w = a_board((1, ()), (2, ()))
    run = a_live_milestone_run(w, 1)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    log: list[tuple[str, str]] = []
    calls: dict[str, dict[str, Any]] = {}

    payload = run_board(w, recording(w, calls, log, pause=ending(w, 1, run, "done", log=log)))

    assert (payload["ok"], payload["milestones"][0], statuses(payload), list(calls), sorted(log)) == (
        True, {"milestone_id": m1, "status": "done", "adopted": True}, [(m1, "done"), (m2, "done")], [m2],
        sorted([("pause", ""), ("run", m2)]),
    )


def test_a_board_of_adopted_milestones_only_waits_for_them_and_reports():
    w = a_board((1, ()))
    run = a_live_milestone_run(w, 1)
    m1 = milestone(w, 1)
    log: list[tuple[str, str]] = []
    calls: dict[str, dict[str, Any]] = {}

    payload = run_board(w, recording(w, calls, pause=ending(w, 1, run, "stopped", 2, log, "in_progress")))

    assert (payload, calls, log) == (
        {
            "ok": False, "board": True, "levels": [{"level": 0, "milestones": [m1]}],
            "milestones": [{"milestone_id": m1, "status": "stopped", "adopted": True}], "changes": [],
        },
        {}, [("pause", "")] * 2,
    )


def test_a_dependent_of_an_adopted_milestone_waits_while_its_run_is_live_then_runs():
    w = a_board((1, ()), (2, (1,)))
    run = a_live_milestone_run(w, 1)
    a_tip(f"{a_prefix(milestone(w, 1))}-integrate")
    m1, m2 = milestone(w, 1), milestone(w, 2)
    log: list[tuple[str, str]] = []
    calls: dict[str, dict[str, Any]] = {}

    payload = run_board(w, recording(w, calls, log, pause=ending(w, 1, run, "done", 2, log)))

    assert (statuses(payload), log, list(calls), calls[m2]["base_branch"]) == (
        [(m1, "done"), (m2, "done")], [("pause", ""), ("pause", ""), ("run", m2)], [m2], f"{a_prefix(m1)}-integrate",
    )


@pytest.mark.parametrize("card", ["in_progress", "done"])
@pytest.mark.parametrize("engine", ["live", "static"])
def test_a_dependent_of_a_finished_milestone_with_its_own_live_run_waits_for_that_run_then_stacks_on_it(card, engine):
    w = a_board((1, ()), (2, (1,)), done=[1])
    marked(w, "Milestone 1", card)
    run = a_live_milestone_run(w, 1)
    a_tip(f"{a_prefix(milestone(w, 1))}-integrate")
    m1, m2 = milestone(w, 1), milestone(w, 2)
    log: list[tuple[str, str]] = []
    calls: dict[str, dict[str, Any]] = {}
    service = recording(w, calls, log, pause=ending(w, 1, run, "done", 2, log))

    payload = run_board(w, service) if engine == "live" else service.engine(preflight(w), commands=VERIFIED)

    assert (payload["levels"], payload["milestones"][0], statuses(payload), log, calls[m2]["base_branch"]) == (
        [{"level": 0, "milestones": [m1]}, {"level": 1, "milestones": [m2]}],
        {"milestone_id": m1, "status": "done", "adopted": True}, [(m1, "done"), (m2, "done")],
        [("pause", ""), ("pause", ""), ("run", m2)], f"{a_prefix(m1)}-integrate",
    )


def test_an_adopted_older_run_is_waited_for_while_a_newer_run_of_its_milestone_has_ended():
    w = a_board((1, ()), (2, (1,)))
    run = a_live_milestone_run(w, 1)
    a_run_row(w, 1, "escalated", 1)
    a_tip(f"{a_prefix(milestone(w, 1))}-integrate")
    m1, m2 = milestone(w, 1), milestone(w, 2)
    pre = preflight(w)
    log: list[tuple[str, str]] = []

    payload = recording(w, {}, log, pause=ending(w, 1, run, "done", 2, log)).engine(pre, commands=VERIFIED)

    assert (pre.adopted, statuses(payload), payload["milestones"][0], log) == (
        {m1: run[0]}, [(m1, "done"), (m2, "done")], {"milestone_id": m1, "status": "done", "adopted": True},
        [("pause", ""), ("pause", ""), ("run", m2)],
    )


def test_an_adopted_milestone_starts_waiting_before_its_open_blocker_is_run():
    w = a_board((1, ()), (2, (1,)))
    run = a_live_milestone_run(w, 2)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    log: list[tuple[str, str]] = []
    seen: list[bool] = []

    async def gate(card_id: str) -> None:
        for _ in range(YIELDS):
            if ("pause", "") in log:
                break
            await asyncio.sleep(0)
        seen.append(("pause", "") in log)

    payload = run_board(w, recording(w, {}, log, pause=ending(w, 2, run, "done", log=log), gate=gate))

    assert (seen, statuses(payload), payload["milestones"][1]) == (
        [True], [(m1, "done"), (m2, "done")], {"milestone_id": m2, "status": "done", "adopted": True},
    )


@pytest.mark.parametrize("card, status, entry", [
    pytest.param("in_progress", "escalated", "escalated", id="escalated"),
    pytest.param("in_progress", "stopped", "stopped", id="stopped"),
    pytest.param("canceled", "canceled", "canceled", id="canceled"),
    pytest.param("in_progress", "failed", "escalated", id="any-other-status-is-escalated"),
    pytest.param("done", "escalated", "escalated", id="a-done-card-with-an-unclean-run"),
    pytest.param("in_progress", "done", "escalated", id="a-done-run-with-an-open-card"),
])
def test_an_adopted_run_that_ends_unclean_blocks_its_dependent_when_nothing_else_runs(card, status, entry):
    w = a_board((1, ()), (2, (1,)))
    run = a_live_milestone_run(w, 1)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    calls: dict[str, dict[str, Any]] = {}

    payload = run_board(w, recording(w, calls, pause=ending(w, 1, run, status, card=card)))

    assert (payload["ok"], payload["milestones"], calls) == (
        False,
        [
            {"milestone_id": m1, "status": entry, "adopted": True},
            {"milestone_id": m2, "status": "blocked", "blocked_by": [m1]},
        ],
        {},
    )


def test_an_adopted_run_resumed_to_done_elsewhere_while_another_milestone_runs_lets_its_dependent_run():
    w = a_board((1, ()), (2, (1,)), (3, ()))
    run = a_live_milestone_run(w, 1)
    m1, m2, m3 = milestone(w, 1), milestone(w, 2), milestone(w, 3)
    pre = preflight(w)
    ended(w, 1, *run, "escalated", "in_progress")
    log: list[tuple[str, str]] = []
    go = asyncio.Event()

    async def gate(card_id: str) -> None:
        if card_id == m3:
            await go.wait()

    async def pause(seconds: float) -> None:
        log.append(("pause", ""))
        a_tip(f"{a_prefix(m1)}-integrate")
        marked(w, "Milestone 1", "done")
        a_run_row(w, 1, "done", 1)
        go.set()
        await endless(seconds)

    payload = recording(w, {}, log, pause=pause, gate=gate).engine(pre, commands=VERIFIED)

    assert (statuses(payload), payload["milestones"][0], log.index(("run", m2)) > log.index(("pause", ""))) == (
        [(m1, "escalated"), (m3, "done"), (m2, "done")], {"milestone_id": m1, "status": "escalated", "adopted": True},
        True,
    )


def away() -> None:
    """`REPO` is no folder until `back` is called."""
    REPO.rename(REPO.with_name("away"))


def back() -> None:
    REPO.with_name("away").rename(REPO)


def test_an_adopted_run_that_cannot_be_read_ends_the_wait_after_a_bounded_number_of_reads():
    w = a_board((1, ()), (2, (1,)))
    a_live_milestone_run(w, 1)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    pre = preflight(w)
    pauses: list[float] = []

    async def pause(seconds: float) -> None:
        pauses.append(seconds)

    away()
    payload = w.board_runs(pause=pause).engine(pre, commands=VERIFIED)

    back()
    first = payload["milestones"][0]
    assert (sorted(first), first["error"].startswith("RecordsRefusedError: "), payload["milestones"][1], pauses) == (
        ["adopted", "error", "milestone_id", "status"], True,
        {"milestone_id": m2, "status": "blocked", "blocked_by": [m1]},
        [BLOCKER_POLL_SECONDS] * (UNREADABLE_POLLS - 1),
    )
    assert (first["milestone_id"], first["status"], first["adopted"]) == (m1, "escalated", True)


def test_one_readable_read_restarts_the_count_of_unreadable_ones():
    w = a_board((1, ()))
    run = a_live_milestone_run(w, 1)
    m1 = milestone(w, 1)
    pre = preflight(w)
    pauses: list[float] = []
    after_each_pause = iter([away] * (UNREADABLE_POLLS - 2) + [back] + [away] * (UNREADABLE_POLLS - 1) + [back])
    gone = [True]

    async def pause(seconds: float) -> None:
        pauses.append(seconds)
        then = next(after_each_pause)
        if then is back and gone[0]:
            back()
        elif then is away and not gone[0]:
            away()
        gone[0] = then is away
        if len(pauses) == 2 * UNREADABLE_POLLS - 1:
            ended(w, 1, *run, "done")

    away()
    payload = w.board_runs(pause=pause).engine(pre, commands=VERIFIED)

    assert (payload["milestones"], len(pauses)) == (
        [{"milestone_id": m1, "status": "done", "adopted": True}], 2 * UNREADABLE_POLLS - 1,
    )


@pytest.mark.parametrize("given, live, status", [
    pytest.param("live", True, "started", id="a-live-run"),
    pytest.param("released", False, "started", id="a-run-whose-lease-is-gone"),
    pytest.param("stale", False, "started", id="a-lease-past-the-stale-limit"),
    pytest.param("newer", True, "started", id="a-newer-ended-run-of-its-milestone-does-not-decide"),
    pytest.param("unknown", False, None, id="no-such-run"),
])
def test_the_program_s_own_reader_judges_a_run_by_its_id(given, live, status):
    w = a_board((1, ()))
    run_id, token = a_live_milestone_run(w, 1)
    if given == "released":
        w.app.ports.runs.records.release_handed_off(run_id, token)
    if given == "stale":
        w.fakes.clock.advance(PAST_STALE)
    if given == "newer":
        a_run_row(w, 1, "escalated", 1)
    asked = OTHER_RUN if given == "unknown" else run_id
    reader = w.app.ports.runs.statuses

    assert (reader.run_is_live(asked, REPO), reader.run_status(asked, REPO)) == (live, status)


def test_the_program_s_own_reader_lets_a_dependent_run_once_the_adopted_run_ended_done():
    w = a_board((1, ()), (2, (1,)))
    run = a_live_milestone_run(w, 1)
    a_tip(f"{a_prefix(milestone(w, 1))}-integrate")
    pre = preflight(w)
    log: list[tuple[str, str]] = []

    payload = recording(w, {}, pause=ending(w, 1, run, "done", log=log)).engine(pre, commands=VERIFIED)

    assert (pre.adopted, statuses(payload), payload["milestones"][0], log) == (
        {milestone(w, 1): run[0]}, [(milestone(w, 1), "done"), (milestone(w, 2), "done")],
        {"milestone_id": milestone(w, 1), "status": "done", "adopted": True}, [("pause", "")],
    )


def test_a_live_adopted_run_counts_as_running_for_a_milestone_waiting_on_another_blocker():
    w = a_board((1, ()), (2, ()), (3, (2,)))
    run = a_live_milestone_run(w, 1)
    m1, m2, m3 = milestone(w, 1), milestone(w, 2), milestone(w, 3)
    pre = preflight(w)
    added(w, [CardSeed("Story 2 subtask 2", parent="Story 2")])
    pauses: list[float] = []

    async def pause(seconds: float) -> None:
        pauses.append(seconds)
        if len(pauses) > 1:
            return
        for _ in range(YIELDS):
            if len(pauses) > 1:
                break
            await asyncio.sleep(0)
        a_tip(f"{a_prefix(m2)}-integrate")
        marked(w, "Milestone 2", "done")
        a_run_row(w, 2, "done", 1)
        ended(w, 1, *run, "escalated", "in_progress")

    payload = w.board_runs(pause=pause).engine(pre, commands=VERIFIED)

    assert (pre.adopted, statuses(payload)) == ({m1: run[0]}, [(m1, "escalated"), (m2, "escalated"), (m3, "done")])


def test_the_live_payload_lists_the_changes_and_the_joined_milestone_last():
    w = a_board((1, ()), (2, ()))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    joined: dict[str, str] = {}

    async def gate(card_id: str) -> None:
        if card_id == m1 and not joined:
            joined.update(added(w, a_milestone(3)))

    payload = recording(w, {}, gate=gate).engine(preflight(w), branch_prefix_of=a_board_prefix, commands=VERIFIED)

    m3 = joined["Milestone 3"]
    assert (list(payload), payload["ok"], payload["levels"], statuses(payload), payload["changes"]) == (
        ["ok", "board", "levels", "milestones", "changes"], True,
        [{"level": 0, "milestones": [m1, m2]}, {"level": 1, "milestones": [m3]}],
        [(m1, "done"), (m2, "done"), (m3, "done")], [{"change": "joined", "milestone_id": m3, "detail": ""}],
    )


def test_milestones_joined_one_after_another_each_get_a_level_after_the_launch_levels():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    joined: dict[str, str] = {}

    async def gate(card_id: str) -> None:
        if card_id == m1 and not joined:
            joined.update(added(w, a_milestone(3)))
        elif card_id == m2 and "Milestone 4" not in joined:
            joined.update(added(w, a_milestone(4)))

    payload = recording(w, {}, gate=gate).engine(preflight(w), branch_prefix_of=a_board_prefix, commands=VERIFIED)

    m3, m4 = joined["Milestone 3"], joined["Milestone 4"]
    assert (payload["levels"], [change["milestone_id"] for change in payload["changes"]]) == (
        [{"level": 0, "milestones": [m1]}, {"level": 1, "milestones": [m2]}, {"level": 2, "milestones": [m3]},
         {"level": 3, "milestones": [m4]}],
        [m3, m4],
    )


def test_a_milestone_that_joins_and_ends_blocked_keeps_its_level():
    w = a_board((1, ()), commands=FAILING)
    m1 = milestone(w, 1)
    joined: dict[str, str] = {}

    async def gate(card_id: str) -> None:
        if card_id == m1 and not joined:
            joined.update(added(w, a_milestone(2, (1,))))

    payload = recording(w, {}, gate=gate).engine(preflight(w), branch_prefix_of=a_board_prefix, commands=VERIFIED)

    m2 = joined["Milestone 2"]
    assert (payload["ok"], payload["levels"], statuses(payload)) == (
        False, [{"level": 0, "milestones": [m1]}, {"level": 1, "milestones": [m2]}],
        [(m1, "escalated"), (m2, "blocked")],
    )


@pytest.mark.parametrize("board, levels, ran, later", [
    pytest.param(((1, ()), (2, (1,))), [[1], [2]], [1, 2], 3, id="a_milestone_added_after_the_preflight"),
    pytest.param((), [], [], 1, id="an_empty_preflight"),
])
def test_engine_without_a_prefix_reader_is_the_fixed_engine(board, levels, ran, later):
    w = a_board(*board)
    pre = preflight(w)
    late = added(w, a_milestone(later))[f"Milestone {later}"]

    payload = w.board_runs().engine(pre, commands=VERIFIED)

    assert (
        list(payload), payload["ok"], payload["board"], payload["levels"], statuses(payload),
        w.run(mint_run_id(late, NOW)), recorded(w),
    ) == (
        ["ok", "board", "levels", "milestones"], True, True,
        [{"level": i, "milestones": [milestone(w, n) for n in level]} for i, level in enumerate(levels)],
        [(milestone(w, n), "done") for n in ran], None, [mint_run_id(milestone(w, n), NOW) for n in ran],
    )


def test_run_takes_a_milestone_added_while_the_board_runs():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    log: list[tuple[str, str]] = []
    joined: dict[str, str] = {}

    async def gate(card_id: str) -> None:
        if card_id == m1 and not joined:
            joined.update(added(w, a_milestone(2)))

    payload = run_board(w, recording(w, {}, log, gate=gate))

    m2 = joined["Milestone 2"]
    assert (log, statuses(payload), payload["ok"], sorted(recorded(w))) == (
        [("run", m1), ("run", m2)], [(m1, "done"), (m2, "done")], True,
        sorted(mint_run_id(each, NOW) for each in (m1, m2)),
    )


def adding_a_second_subtask(w: Wired) -> None:
    """While `Story 1 subtask 1` is implemented, `Story 1 subtask 2` joins `Story 1`, blocked by it, its worktrees held
    under `Milestone 1`'s prefix."""
    playing(w, calls={("Story 1 subtask 1", "implement"): lambda: joined(
        w, CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]),
        prefix=a_prefix(milestone(w, 1)),
    )})


def test_a_board_run_takes_a_card_added_inside_a_running_milestone():
    w = a_board((1, ()))
    adding_a_second_subtask(w)

    payload = run_board(w)

    assert (payload["ok"], statuses(payload), payload["changes"]) == (True, [(milestone(w, 1), "done")], [])
    assert (w.statuses()["Story 1 subtask 2"], phases(w).count(("Story 1 subtask 2", "implement"))) == ("done", 1)


def test_a_board_run_built_with_no_replans_leaves_a_card_added_inside_a_running_milestone():
    w = a_board((1, ()))
    adding_a_second_subtask(w)

    run_board(w, w.board_runs(replans=None))

    assert (w.statuses()["Story 1 subtask 2"], phases(w).count(("Story 1 subtask 2", "implement"))) == ("todo", 0)


def holder_of(w: Wired, key: str) -> str | None:
    """The run whose claim `key` the store of `w` holds now, or `None` when no run claims it; each call opens its own
    connection, so it may be called from a lane's thread and from the event loop."""
    with w.app.run_store.connect() as connection:
        row = connection.execute("SELECT run_id FROM run_claims WHERE key = ?", (key,)).fetchone()
    return None if row is None else row["run_id"]


def test_a_card_moved_from_one_running_milestone_to_the_other_is_built_once_by_the_receiver(monkeypatch):
    w = a_board((1, ()), (2, ()))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    sender, receiver = mint_run_id(m1, NOW), mint_run_id(m2, NOW)
    joined(w, CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]), prefix=a_prefix(m2))
    card = w.ids["Story 1 subtask 2"]
    key = card_claim(card)
    move_made, go, freed = threading.Event(), threading.Event(), threading.Event()
    came: dict[str, bool] = {}
    seen: dict[str, object] = {}
    pauses: list[float] = []

    def move() -> None:
        moved(w, "Story 1 subtask 2", "Story 2")
        rechained(w, "Story 1 subtask 2", "Story 2 subtask 1")
        move_made.set()
        came["go"] = go.wait(HANG_GUARD)

    def after_the_move() -> None:
        came["moved"] = move_made.wait(HANG_GUARD)

    def build() -> None:
        seen["building"] = holder_of(w, key)

    playing(w, calls={
        ("Story 1 subtask 1", "implement"): move,
        ("Story 2 subtask 1", "implement"): after_the_move,
        ("Story 1 subtask 2", "implement"): build,
    })
    records = w.app.ports.runs.records
    real = records.reclaim

    def reclaim(token: str, claims: Sequence[str]) -> None:
        real(token, claims)
        if holder_of(w, key) != sender:
            freed.set()

    monkeypatch.setattr(records, "reclaim", reclaim)

    async def pause(seconds: float) -> None:
        pauses.append(seconds)
        if len(pauses) > 1:
            return
        seen["refused"] = holder_of(w, key)
        seen["launched"] = [phase for title, phase in phases(w) if title == "Story 1 subtask 2"]
        go.set()
        came["freed"] = await asyncio.to_thread(freed.wait, HANG_GUARD)

    payload = run_board(w, w.board_runs(replans=w.replans(pause)), max_concurrent=2)

    refusals = [each["text"] for each in written(w, "warning") if each.get("code") == "board_change_refused"]
    assert (payload["ok"], statuses(payload)) == (True, [(m1, "done"), (m2, "done")])
    assert (came, pauses) == ({"moved": True, "go": True, "freed": True}, [BLOCKER_POLL_SECONDS])
    assert refusals == [
        f"ClaimedError: card {card} is being driven by run {sender}; wait for it, or `unlit pause {sender}`",
    ]
    assert seen == {"refused": sender, "launched": [], "building": receiver}
    assert (phases(w).count(("Story 1 subtask 2", "implement")), w.statuses()["Story 1 subtask 2"]) == (1, "done")


def test_a_card_run_on_a_card_a_milestone_took_in_a_replan_is_refused():
    w = a_board((1, ()), (2, ()))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    answers: list[Exception | None] = []

    def card_run() -> None:
        try:
            w.card_runs().run(
                w.ids["Story 1 subtask 3"], root=REPO, branch_prefix="pcard", base_branch="main", commands=VERIFIED,
            )
        except Exception as error:
            answers.append(error)
        else:
            answers.append(None)

    def join() -> None:
        joined(
            w,
            CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]),
            CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=["Story 1 subtask 2"]),
            prefix=a_prefix(m1),
        )
        agent.calls[(w.ids["Story 1 subtask 2"], "implement")] = card_run

    playing(w, calls={("Story 1 subtask 1", "implement"): join})
    agent = w.fakes.launcher.agent
    assert isinstance(agent, CallingAgent)

    payload = run_board(w)

    [answer] = answers
    assert isinstance(answer, ClaimedError)
    assert (answer.key, answer.run_id) == (card_claim(w.ids["Story 1 subtask 3"]), mint_run_id(m1, NOW))
    assert sorted(recorded(w)) == sorted(mint_run_id(each, NOW) for each in (m1, m2))
    assert (
        statuses(payload), phases(w).count(("Story 1 subtask 3", "implement")), w.statuses()["Story 1 subtask 3"],
    ) == ([(m1, "done"), (m2, "done")], 1, "done")


def counting(pauses: list[float]) -> Pause:
    """A replan pause that appends the seconds it is given to `pauses` and returns after one turn of the event loop."""

    async def pause(seconds: float) -> None:
        pauses.append(seconds)
        await asyncio.sleep(0)

    return pause


def test_two_milestones_that_swap_a_card_both_end_escalated_and_build_neither_twice(monkeypatch):
    w = a_board((1, ()), (2, ()))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    r1, r2 = mint_run_id(m1, NOW), mint_run_id(m2, NOW)
    joined(w, CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]), prefix=a_prefix(m1))
    joined(w, CardSeed("Story 2 subtask 2", parent="Story 2", blocked_by=["Story 2 subtask 1"]), prefix=a_prefix(m2))
    first, second = threading.Event(), threading.Event()
    gave_up = {r1: threading.Event(), r2: threading.Event()}
    other = {r1: r2, r2: r1}
    refused = {r1: 0, r2: 0}
    came: dict[str, bool] = {}
    pauses: list[float] = []

    def send_first() -> None:
        moved(w, "Story 1 subtask 2", "Story 2")
        rechained(w, "Story 1 subtask 2", "Story 2 subtask 1")
        first.set()
        came["second"] = second.wait(HANG_GUARD)

    def send_second() -> None:
        came["first"] = first.wait(HANG_GUARD)
        moved(w, "Story 2 subtask 2", "Story 1")
        rechained(w, "Story 2 subtask 2", "Story 1 subtask 1")
        second.set()

    playing(w, calls={
        ("Story 1 subtask 1", "implement"): send_first,
        ("Story 2 subtask 1", "implement"): send_second,
    })
    records = w.app.ports.runs.records
    real = records.live_claim

    def live_claim(keys: Sequence[str], *, excluding: str | None) -> ClaimHolder | None:
        holder = real(keys, excluding=excluding)
        if holder is not None and excluding in refused:
            refused[excluding] += 1
            if refused[excluding] == BOARD_WAIT_POLLS:
                gave_up[excluding].set()
                came[excluding] = gave_up[other[excluding]].wait(HANG_GUARD)
        return holder

    monkeypatch.setattr(records, "live_claim", live_claim)

    payload = run_board(w, w.board_runs(replans=w.replans(counting(pauses))), max_concurrent=2)

    one, two = w.ids["Story 1 subtask 2"], w.ids["Story 2 subtask 2"]
    texts = [
        f"ClaimedError: card {two} is being driven by run {r2}; wait for it, or `unlit pause {r2}`",
        f"ClaimedError: card {one} is being driven by run {r1}; wait for it, or `unlit pause {r1}`",
    ]
    refusals = [each["text"] for each in written(w, "warning") if each.get("code") == "board_change_refused"]
    implemented = [title for title, phase in phases(w) if phase == "implement"]
    assert (payload["ok"], statuses(payload)) == (False, [(m1, "escalated"), (m2, "escalated")])
    assert [entry["detail"] for entry in payload["milestones"]] == texts
    assert came == {"first": True, "second": True, r1: True, r2: True}
    assert pauses == [BLOCKER_POLL_SECONDS] * 2 * (BOARD_WAIT_POLLS - 1)
    assert sorted(refusals) == sorted(texts)
    assert (implemented.count("Story 1 subtask 2"), implemented.count("Story 2 subtask 2")) == (0, 0)
    assert len(implemented) == len(set(implemented))


def test_two_milestones_that_wait_on_each_other_both_end_and_the_board_run_returns():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    pauses: list[float] = []
    joined(w, CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]), prefix=a_prefix(m1))
    playing(w, calls={("Story 1 subtask 1", "implement"): lambda: rechained(w, "Story 1", "Story 2")})

    payload = run_board(w, w.board_runs(replans=w.replans(counting(pauses))))

    first, second = payload["milestones"]
    assert (payload["ok"], statuses(payload)) == (False, [(m1, "escalated"), (m2, "blocked")])
    assert pauses == [BLOCKER_POLL_SECONDS] * (BOARD_WAIT_POLLS - 1)
    assert first["detail"].startswith("StoryBlockedError: ")
    assert second == {"milestone_id": m2, "status": "blocked", "blocked_by": [m1]}
    assert recorded(w) == [mint_run_id(m1, NOW)]
