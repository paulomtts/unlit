import asyncio
import contextlib
import dataclasses
import os
import re
import subprocess
import threading
from collections.abc import Callable, Collection, Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import HERE, NOW, REPO
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Acts, Garbles, Passes, Play
from tests.modules.runs.application.services.milestone_program import CallingAgent
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    a_lease_row,
    a_tip,
    added,
    blocked_into_a_cycle,
    deleted,
    endless,
    events,
    git,
    marked,
    moved,
    retitled,
    wired,
)
from tests.modules.runs.builders import a_board_prefix, a_milestone_run
from tests.modules.runs.graph_works import Killed
from unlit.modules.runs.application.logic.board_change_comment import board_change_comment
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.ports.milestone_statuses import MilestoneStatuses
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.board_milestone_service import BoardMilestoneService, MilestoneRun, Pause
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.live_board_service import LiveBoardService
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import BoardError, ClaimedError, MilestoneBlockersError
from unlit.modules.runs.domain.models import Run, RunConfig
from unlit.modules.runs.domain.own_runs import OwnRuns
from unlit.modules.runs.domain.preflight import BoardPreflight, BoardReread
from unlit.modules.runs.domain.published import CardNode

HANG_GUARD = 30.0
"""Seconds after which a test that hangs fails; a guard only, never asserted on."""

YIELDS = 100_000
"""How often a scripted pause yields to the event loop, at most, while it waits for a milestone run to start."""

GIVEN: dict[str, Any] = {"commands": ["true"]}
"""The run keyword arguments every test hands to `run`."""

LOCKED = "board locked"
"""The message of a `BoardError` a test's board raises."""

WORKTREES = REPO / ".claude/worktrees"
"""The folder a milestone run makes its worktrees in."""

OTHER_RUN = "20260101T000000Z-0000beef"
"""A run with no row in the store, holding a claim no milestone of the board owns."""

Log = list[tuple[str, str]]


def a_milestone(n: int, blocked_by: Sequence[int] = (), status: str | None = None) -> list[CardSeed]:
    """`Milestone <n>`, blocked by `Milestone <each>` of `blocked_by`, with `Story <n>` and its one subtask, every card
    with `status` when one is given."""
    return [
        CardSeed(f"Milestone {n}", blocked_by=[f"Milestone {each}" for each in blocked_by], status=status),
        CardSeed(f"Story {n}", parent=f"Milestone {n}", status=status),
        CardSeed(f"Story {n} subtask 1", parent=f"Story {n}", status=status),
    ]


def a_board(*milestones: tuple[int, tuple[int, ...]]) -> Wired:
    """The program over `REPO` with `milestones` on its board, every card with its own short id; `REPO` is located."""
    w = wired(cards=[seed for n, blocked_by in milestones for seed in a_milestone(n, blocked_by)], uuids=SPREAD_UUIDS, initialized=True)
    w.app.ports.runs.records.locate(REPO)
    return w


def milestone(w: Wired, n: int) -> str:
    return w.ids[f"Milestone {n}"]


def preflight(w: Wired, max_concurrent: int = 1) -> BoardPreflight:
    """The real launch plan of `w`'s board, with `max_concurrent` slots."""
    return w.board_preflights().preflight(
        root=REPO, base_branch="main", branch_prefix_of=a_board_prefix, max_concurrent=max_concurrent,
    )


def integrate(w: Wired, n: int) -> str:
    """The integrate branch of `Milestone <n>` under `a_board_prefix`."""
    return f"p{milestone(w, n)[:8]}-integrate"


def edged(w: Wired, verb: str, title: str, blocker: str) -> None:
    """Add (`verb` `"block"`) or remove (`"unblock"`) the edge from the card `title` to the card `blocker` of `w`'s
    board through the program's own command; a non-zero exit fails the test with the command's output."""
    with contextlib.chdir(w.repository):
        result = CliRunner().invoke(w.app.cli, [verb, w.ids[title], "--by", w.ids[blocker]], obj=w.app)
    assert result.exit_code == 0, result.output


def set_status(w: Wired, card_id: str, status: str) -> None:
    """Set the status of the card `card_id` of `w`'s board through the program's own `update`; a non-zero exit fails
    the test with the command's output."""
    with contextlib.chdir(w.repository):
        result = CliRunner().invoke(w.app.cli, ["update", card_id, "--status", status], obj=w.app)
    assert result.exit_code == 0, result.output


def a_misshapen_milestone(n: int) -> list[CardSeed]:
    """`a_milestone(n)` with `Story <n> deep card` under its one subtask, a shape a re-read sets aside."""
    return [*a_milestone(n), CardSeed(f"Story {n} deep card", parent=f"Story {n} subtask 1")]


def shape_refused(ids: Mapping[str, str], n: int) -> str:
    """The `set_aside` text of `Milestone <n>` of `a_misshapen_milestone(n)`, each card's id read from `ids`."""
    return (
        f'CardShapeError: card shape: milestone "Milestone {n}" ({ids[f"Milestone {n}"]}) has 1 problem(s) — '
        f'card "Story {n} deep card" ({ids[f"Story {n} deep card"]}) sits under subtask "Story {n} subtask 1" '
        f'({ids[f"Story {n} subtask 1"]}) — a run drives the subtasks of a story, in the one order their blocked_by '
        "edges give; fix the board and run again"
    )


def held(w: Wired, run_id: str, *claims: str) -> None:
    """`run_id`, with no run row, holds `claims` under a live lease of this process, handed off."""
    records = w.app.ports.runs.records
    with records.hold(run_id, claims) as token:
        records.hand_off(token)


def comments(w: Wired, card_id: str) -> list[tuple[str, str]]:
    """Each comment on the card `card_id` of `w`'s board as `(body, author)`, oldest first."""
    board = w.app.ports.runs.board
    return [(comment.body, comment.author) for comment in board.comment_list(card_id, repo_dir=w.repository)]


def blocked_for(card_id: str, reason: str) -> dict[str, Any]:
    """The entry of a milestone not started when the loop ended, for `reason`."""
    return {"milestone_id": card_id, "status": "blocked", "reason": reason}


class Refused:
    """A board whose `comment_add` notes the card id in `asked` and raises `BoardError(LOCKED)`."""

    def __init__(self) -> None:
        self.asked: list[str] = []

    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        self.asked.append(card_id)
        raise BoardError(LOCKED)


def recorded(w: Wired, n: int, status: str) -> None:
    """Record in `w`'s store one run of `Milestone <n>` itself, started at `NOW`, as it reads `status`."""
    card = milestone(w, n)
    run = a_milestone_run(mint_run_id(card, NOW), card, status).model_copy(update={"repo_dir": REPO})
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)


def a_run(run_id: str, card_id: str, status: str, story: str | None = None) -> Run:
    """The run `run_id` of the milestone `card_id` in `REPO`, of its story `story` when one is given, as it reads
    `status`."""
    return a_milestone_run(run_id, card_id, status).model_copy(update={"repo_dir": REPO, "config": RunConfig(story_id=story)})


def written(w: Wired, run: Run) -> None:
    """`run` recorded in `w`'s store under a lease of its own, taken for the write and released after it."""
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)


def adopted_done(card_id: str) -> dict[str, Any]:
    """The entry of a milestone whose adopted run ended `done` with its card `done`."""
    return {"milestone_id": card_id, "status": "done", "adopted": True}


class OwnRun:
    """The own milestone run of the card `title` of `w`'s board, live in another process.

    `went_live` adds `seeds` to the board, noting each title's id in `ids`, and has that run hold `card:<its id>` under
    a live lease of this process, handed off, its row recorded `started`. `ended` notes `log` as it is in `seen`, sets
    the card's status to `card` when one is given, and its story and subtask to `done` when `status` and `card` are,
    records the run as `status` under that very lease and releases it,
    then ends every `waits` pause."""

    def __init__(
        self, w: Wired, title: str, seeds: Sequence[CardSeed] = (), status: str = "done", card: str | None = "done",
        log: Log | None = None,
    ) -> None:
        self._w, self._title, self._seeds, self._status, self._card = w, title, seeds, status, card
        self._log = log if log is not None else []
        self._token = ""
        self._over = asyncio.Event()
        self.ids: dict[str, str] = dict(w.ids)
        self.seen: Log = []

    @property
    def card_id(self) -> str:
        return self.ids[self._title]

    @property
    def run_id(self) -> str:
        return mint_run_id(self.card_id, NOW)

    def went_live(self) -> None:
        self.ids.update(added(self._w, self._seeds))
        records = self._w.app.ports.runs.records
        with records.hold(self.run_id, [card_claim(self.card_id)]) as token:
            records.record_run(a_run(self.run_id, self.card_id, "started"))
            records.hand_off(token)
        self._token = token

    def ended(self) -> None:
        self.seen = list(self._log)
        if self._card is not None:
            set_status(self._w, self.card_id, self._card)
        if (self._status, self._card) == ("done", "done"):
            n = self._title.removeprefix("Milestone ")
            for title in (f"Story {n} subtask 1", f"Story {n}"):
                set_status(self._w, self.ids[title], "done")
        records = self._w.app.ports.runs.records
        with records.adopt(self.run_id, self._token):
            records.record_run(a_run(self.run_id, self.card_id, self._status))
        self._over.set()

    async def waits(self, _seconds: float) -> None:
        await self._over.wait()


class Reads:
    """`w`'s real `MilestoneStatuses`, noting in `asked` each milestone id whose card status is read; with `failing`,
    every `latest_run_status` and every `runs_milestone` raises `OSError` instead of reading."""

    def __init__(self, w: Wired, failing: bool = False) -> None:
        self._real = w.app.ports.runs.statuses
        self._failing = failing
        self.asked: list[str] = []

    def card_status(self, milestone_id: str, root: Path) -> str:
        self.asked.append(milestone_id)
        return self._real.card_status(milestone_id, root)

    def latest_run_status(self, milestone_id: str, root: Path) -> str | None:
        if self._failing:
            raise OSError("records unreadable")
        return self._real.latest_run_status(milestone_id, root)

    def run_is_live(self, run_id: str, root: Path) -> bool:
        return self._real.run_is_live(run_id, root)

    def run_status(self, run_id: str, root: Path) -> str | None:
        return self._real.run_status(run_id, root)

    def runs_milestone(self, run_id: str, milestone_id: str, root: Path) -> bool:
        if self._failing:
            raise OSError("records unreadable")
        return self._real.runs_milestone(run_id, milestone_id, root)


class Runs:
    """The milestone-run edge. Each call notes `("run", id)` in `log` and its keyword arguments in `calls[id]`, awaits
    the id's gate when the id is one of `gated`, then raises the id's exception of `raises`, or notes `("end", id)` and
    answers the id's report of `reports` (`{"done": True}` by default). A call cancelled at its gate notes
    `("cancelled", id)` and re-raises."""

    def __init__(
        self,
        gated: Sequence[str] = (),
        reports: Mapping[str, dict[str, Any]] | None = None,
        raises: Mapping[str, BaseException] | None = None,
    ) -> None:
        self.log: Log = []
        self.calls: dict[str, dict[str, Any]] = {}
        self.gates = {card_id: asyncio.Event() for card_id in gated}
        self.reports = dict(reports or {})
        self.raises = dict(raises or {})

    async def __call__(self, card_id: str, **given: Any) -> dict[str, Any]:
        self.log.append(("run", card_id))
        self.calls[card_id] = given
        if card_id in self.gates:
            try:
                await self.gates[card_id].wait()
            except asyncio.CancelledError:
                self.log.append(("cancelled", card_id))
                raise
        if card_id in self.raises:
            raise self.raises[card_id]
        self.log.append(("end", card_id))
        return self.reports.get(card_id, {"done": True})


def acting(runs: "Runs | Real", *actions: Callable[[], object]) -> Pause:
    """A pause whose `n`th call, for each of `actions`, yields to the loop until every gated id of `runs` has started
    (at most `YIELDS` times), runs `actions[n]` and returns; every later call opens every gate of `runs` and never ends
    on its own."""
    calls: list[float] = []

    async def pause(seconds: float) -> None:
        calls.append(seconds)
        n = len(calls) - 1
        if n >= len(actions):
            for gate in runs.gates.values():
                gate.set()
            await endless(seconds)
            return
        for _ in range(YIELDS):
            if all(("run", card_id) in runs.log for card_id in runs.gates):
                break
            await asyncio.sleep(0)
        actions[n]()

    return pause


def live(
    w: Wired, runs: MilestoneRun, pause: Pause, preflights: BoardPreflightService | None = None,
    statuses: MilestoneStatuses | None = None, board: RunsBoard | None = None, waits: Pause | None = None,
) -> LiveBoardService:
    """A `LiveBoardService` over `preflights` (`w.board_preflights()` when `None`), commenting through `board` (`w`'s
    real board when `None`) and pausing with `pause`, and a `BoardMilestoneService` running each milestone through
    `runs`, reading through `statuses` (`w`'s real ones when `None`) and pausing with `waits` (`pause` when `None`)."""
    reads = preflights if preflights is not None else w.board_preflights()
    milestones = BoardMilestoneService(
        runs, statuses if statuses is not None else w.app.ports.runs.statuses, waits if waits is not None else pause,
    )
    return LiveBoardService(reads, milestones, board if board is not None else w.app.ports.runs.board, pause)


def ran(service: LiveBoardService, pre: BoardPreflight) -> dict[str, Any]:
    """The answer of `service.run(pre, GIVEN, branch_prefix_of=a_board_prefix)` on a new event loop."""

    async def guarded() -> dict[str, Any]:
        return await asyncio.wait_for(service.run(pre, GIVEN, branch_prefix_of=a_board_prefix), HANG_GUARD)

    return asyncio.run(guarded())


def done(card_id: str) -> dict[str, Any]:
    """The entry `dispatch` gives a milestone whose run answered `{"done": True}`."""
    return {"milestone_id": card_id, "status": "done", "done": True}


class Noting(BoardPreflightService):
    """The real `BoardPreflightService` of `w`, whose `reread` notes its thread in `threads` and `("reread", "")` in
    `log`, then answers what the real `reread` answers."""

    def __init__(self, w: Wired, log: Log) -> None:
        ports = w.app.ports.runs
        super().__init__(ports.records, ports.board, ports.steps, w.fakes.clock, ports.statuses, w.blocker_bases())
        self.log = log
        self.threads: list[int] = []

    def reread(
        self, pre: BoardPreflight, *, branch_prefix_of: Callable[[CardNode], str], started: Collection[str],
    ) -> BoardReread:
        self.threads.append(threading.get_ident())
        self.log.append(("reread", ""))
        return super().reread(pre, branch_prefix_of=branch_prefix_of, started=started)


def nothing() -> None:
    """A pause action that changes nothing."""


@pytest.mark.parametrize("blocked_by, expected_log", [
    pytest.param((), lambda m1, m2: [("run", m1), ("run", m2), ("end", m2), ("end", m1)], id="independent"),
    pytest.param(
        (1,), lambda m1, m2: [("run", m1), ("end", m1), ("run", m2), ("end", m2)], id="blocked_by_the_running_one",
    ),
])
def test_a_milestone_added_while_another_runs_joins_and_runs(blocked_by, expected_log):
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(real, lambda: joined.update(added(w, a_milestone(2, blocked_by))))

    answer = ran(live(w, real, pause), preflight(w))

    m2 = joined["Milestone 2"]
    assert (answer["order"], statuses_of(answer), answer["changes"], real.log, recorded_runs(w)) == (
        [m1, m2], {m1: "done", m2: "done"}, [{"change": "joined", "milestone_id": m2, "detail": ""}],
        expected_log(m1, m2), sorted(mint_run_id(each, NOW) for each in (m1, m2)),
    )


def test_a_milestone_added_while_another_holds_its_claims_runs_at_the_next_periodic_pick():
    hold = Hold()
    w = a_held_board(hold, (1, ()))
    m1 = milestone(w, 1)
    real = Real(w)
    joined: dict[str, str] = {}

    pause = holding(hold, lambda: joined.update(added(w, a_milestone(2))), None)

    answer = ran(live(w, real, pause), preflight(w, max_concurrent=2))

    m2 = joined["Milestone 2"]
    assert (real.log, statuses_of(answer)) == (
        [("run", m1), ("run", m2), ("end", m2), ("end", m1)], {m1: "done", m2: "done"},
    )


def test_a_not_started_milestone_canceled_meanwhile_is_never_run():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = Real(w, gated=[m1])

    answer = ran(live(w, real, acting(real, lambda: marked(w, "Milestone 2", "canceled"))), preflight(w))

    assert (real.log, statuses_of(answer), answer["order"], answer["changes"], recorded_runs(w)) == (
        [("run", m1), ("end", m1)], {m1: "done"}, [m1], [{"change": "dropped", "milestone_id": m2, "detail": ""}],
        [mint_run_id(m1, NOW)],
    )


def test_a_started_milestone_canceled_on_the_board_keeps_its_entry():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])

    answer = ran(live(w, real, acting(real, lambda: marked(w, "Milestone 1", "canceled"))), preflight(w))

    assert (real.log, answer["order"], shown(answer), answer["changes"], answer["plan"].milestones) == (
        [("run", m1), ("end", m1)], [m1], {m1: done(m1)}, [], [],
    )


def test_a_blocker_set_aside_by_the_reread_holds_its_dependent():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    joined: dict[str, str] = {}
    seeds = [*a_milestone(2), CardSeed("Story 2 deep card", parent="Story 2 subtask 1"), *a_milestone(3, (2,))]

    answer = ran(live(w, real, acting(real, lambda: joined.update(added(w, seeds)))), preflight(w))

    m2, m3 = joined["Milestone 2"], joined["Milestone 3"]
    assert (real.log, answer["order"], shown(answer)) == (
        [("run", m1), ("end", m1)], [m1, m3, m2],
        {
            m1: done(m1), m3: {"milestone_id": m3, "status": "blocked", "blocked_by": [m2]},
            m2: blocked_for(m2, shape_refused(joined, 2)),
        },
    )


def test_a_running_blocker_closed_on_the_board_holds_its_dependent_until_its_run_ends_done():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = Real(w, gated=[m1])

    answer = ran(live(w, real, acting(real, lambda: marked(w, "Milestone 1", "done"))), preflight(w))

    assert (real.log, answer["order"], shown(answer)) == (
        [("run", m1), ("end", m1), ("run", m2), ("end", m2)], [m1, m2], {m1: done(m1), m2: done(m2)},
    )


@pytest.mark.parametrize("milestones, reports, expected", [
    pytest.param(
        ((1, ()), (2, (1,))), {1: {"escalated": True}},
        lambda m: (
            {
                m(1): {"milestone_id": m(1), "status": "escalated", "escalated": True},
                m(2): {"milestone_id": m(2), "status": "blocked", "blocked_by": [m(1)]},
            },
            [m(1), m(2)],
        ),
        id="blocker_not_done",
    ),
    pytest.param((), {}, lambda m: ({}, []), id="empty_board"),
])
def test_with_nothing_running_and_nothing_to_start_the_loop_ends_blocked(milestones, reports, expected):
    w = a_board(*milestones)
    runs = Runs(reports={milestone(w, n): report for n, report in reports.items()})

    answer = ran(live(w, runs, endless), preflight(w))

    assert (answer["entries"], answer["order"], answer["changes"]) == (
        *expected(lambda n: milestone(w, n)), [],
    )


def test_the_reread_runs_off_the_loop_while_a_milestone_runs():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    noting = Noting(w, real.log)

    ran(live(w, real, acting(real, nothing), noting), preflight(w))

    loop = threading.get_ident()
    during = real.log[real.log.index(("run", m1)):real.log.index(("end", m1))]
    assert (loop in noting.threads, len(noting.threads), ("reread", "") in during) == (False, 3, True)


def test_a_started_milestone_is_dispatched_once():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    noting = Noting(w, real.log)

    answer = ran(live(w, real, acting(real, nothing, nothing, nothing), noting), preflight(w))

    assert (real.log.count(("run", m1)), len(noting.threads), answer["order"], shown(answer)) == (
        1, 3 + 1 + 1, [m1], {m1: done(m1)},
    )


def test_two_runs_ending_in_one_wake_are_both_recorded_before_the_next_pick():
    w = a_board((1, ()), (2, ()), (3, (2,)))
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    runs = Runs(gated=[m1, m2])
    noting = Noting(w, runs.log)

    answer = ran(live(w, runs, acting(runs), noting), preflight(w))

    assert (runs.log, answer["order"], answer["entries"]) == (
        [
            ("reread", ""), ("run", m1), ("run", m2), ("end", m1), ("end", m2),
            ("reread", ""), ("run", m3), ("end", m3), ("reread", ""),
        ],
        [m1, m2, m3], {m1: done(m1), m2: done(m2), m3: done(m3)},
    )


def test_a_pause_left_pending_when_a_run_ends_is_cancelled_before_the_next_pick():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs()
    noting = Noting(w, runs.log)

    async def pause(seconds: float) -> None:
        runs.log.append(("pause", "start"))
        try:
            await endless(seconds)
        except asyncio.CancelledError:
            runs.log.append(("pause", "cancelled"))
            raise

    answer = ran(live(w, runs, pause, noting), preflight(w))

    assert (runs.log, answer["order"]) == (
        [("reread", ""), ("run", m1), ("end", m1), ("pause", "start"), ("pause", "cancelled"), ("reread", "")], [m1],
    )


def test_a_base_exception_ends_the_loop_and_propagates():
    w = a_board((1, ()), (2, ()))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    killed = Killed()
    runs = Runs(gated=[m2], raises={m1: killed})
    service, pre = live(w, runs, endless), preflight(w)

    async def guarded() -> tuple[BaseException, Log]:
        with pytest.raises(Killed) as caught:
            await asyncio.wait_for(service.run(pre, GIVEN, branch_prefix_of=a_board_prefix), HANG_GUARD)
        return caught.value, list(runs.log)

    raised, log = asyncio.run(guarded())

    assert (raised is killed, log) == (True, [("run", m1), ("run", m2), ("cancelled", m2)])


def blocked(card_id: str, *blockers: str) -> dict[str, Any]:
    """The entry of a milestone not started when the loop ended, waiting on `blockers`."""
    return {"milestone_id": card_id, "status": "blocked", "blocked_by": list(blockers)}


def test_a_new_milestone_blocked_by_a_running_one_starts_after_it():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(real, lambda: joined.update(added(w, a_milestone(2, (1,)))))

    answer = ran(live(w, real, pause), preflight(w))

    m2 = joined["Milestone 2"]
    given = real.calls[m2]
    assert (real.log, shown(answer), answer["changes"], given["base_branch"], given["branch_prefix"]) == (
        [("run", m1), ("end", m1), ("run", m2), ("end", m2)], {m1: done(m1), m2: done(m2)},
        [{"change": "joined", "milestone_id": m2, "detail": ""}], integrate(w, 1), f"p{m2[:8]}",
    )


def test_an_edge_removed_meanwhile_lets_the_milestone_start():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = Real(w, gated=[m1])

    answer = ran(live(w, real, acting(real, lambda: edged(w, "unblock", "Milestone 2", "Milestone 1"))), preflight(w))

    assert (real.log, real.calls[m2]["base_branch"], answer["changes"]) == (
        [("run", m1), ("run", m2), ("end", m2), ("end", m1)], "main",
        [
            {"change": "edges", "milestone_id": m2, "detail": ""},
            {"change": "base", "milestone_id": m2, "detail": f"{integrate(w, 1)} -> main"},
        ],
    )


@pytest.mark.parametrize("branched, expected_base", [
    pytest.param(True, lambda w: integrate(w, 1), id="integrate_branch_exists"),
    pytest.param(False, lambda w: "main", id="no_integrate_branch"),
])
def test_a_dependent_of_a_done_blocker_not_merged_stacks_on_its_integrate_branch(branched, expected_base):
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    runs = Runs(gated=[m1])

    def closed() -> None:
        marked(w, "Milestone 1", "done")
        if branched:
            git(REPO, "branch", integrate(w, 1), "main")

    answer = ran(live(w, runs, acting(runs, closed)), preflight(w))

    assert (runs.log, answer["entries"], runs.calls[m2]["base_branch"]) == (
        [("run", m1), ("end", m1), ("run", m2), ("end", m2)], {m1: done(m1), m2: done(m2)}, expected_base(w),
    )


def test_every_milestone_shares_one_semaphore():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(real, lambda: joined.update(added(w, a_milestone(2))))

    ran(live(w, real, pause), preflight(w, max_concurrent=2))

    slots = real.calls[m1]["slots"]
    after_run = slots.locked()

    async def acquired() -> list[bool]:
        held = []
        for _ in range(2):
            await slots.acquire()
            held.append(slots.locked())
        return held

    assert (slots is real.calls[joined["Milestone 2"]]["slots"], after_run, asyncio.run(acquired())) == (
        True, False, [False, True],
    )


@pytest.mark.parametrize("escalates, ended", [
    pytest.param(False, lambda log, m1, m2: log.index(("end", m1)) < log.index(("run", m2)), id="ended_done"),
    pytest.param(True, lambda log, m1, m2: ("end", m1) not in log, id="ended_escalated_then_landed_by_another_run"),
])
def test_a_dependent_of_a_blocker_marked_merged_meanwhile_is_cut_from_the_base_branch(escalates, ended):
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = Real(w, gated=[m1])

    def merged() -> None:
        if escalates:
            second_subtask(w, 1)
            recorded(w, 1, "done")
        marked(w, "Milestone 1", "merged")

    answer = ran(live(w, real, acting(real, merged)), preflight(w))

    m2_base = {"change": "base", "milestone_id": m2, "detail": f"{integrate(w, 1)} -> main"}
    assert (real.log[:2], ended(real.log, m1, m2), statuses_of(answer)[m2], real.calls[m2]["base_branch"]) == (
        [("run", m1), ("end", m1)] if not escalates else [("run", m1), ("run", m2)], True, "done", "main",
    )
    assert (m2_base in answer["changes"], comments(w, m2)[:1]) == (True, [(board_change_comment(m2_base), "unlit")])


def test_a_dependent_whose_blocker_did_not_end_done_is_blocked_when_nothing_runs():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = Real(w, gated=[m1])

    def merged() -> None:
        second_subtask(w, 1)
        marked(w, "Milestone 1", "merged")
        recorded(w, 1, "escalated")

    answer = ran(live(w, real, acting(real, merged)), preflight(w))

    assert (("run", m2) in real.log, answer["order"], answer["entries"][m2]) == (False, [m1, m2], blocked(m2, m1))


def test_an_edge_added_meanwhile_holds_the_dependent_back():
    w = a_board((1, ()), (2, ()), (3, (1,)))
    m2, m3 = milestone(w, 2), milestone(w, 3)
    real = Real(w, gated=[milestone(w, 1), m2])

    def edges() -> None:
        second_subtask(w, 2)
        edged(w, "block", "Milestone 3", "Milestone 2")
        edged(w, "unblock", "Milestone 3", "Milestone 1")

    answer = ran(live(w, real, acting(real, edges)), preflight(w))

    assert (("run", m3) in real.log, statuses_of(answer)[m2], answer["entries"][m3]) == (False, "escalated", blocked(m3, m2))
    assert {"change": "edges", "milestone_id": m3, "detail": m2} in answer["changes"]


def test_two_dependents_of_one_escalated_blocker_out_of_the_plan_ask_its_landing_once():
    w = a_board((1, ()), (2, (1,)), (3, (1,)))
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    real = Real(w, gated=[m1])
    reads = Reads(w)

    def merged() -> None:
        second_subtask(w, 1)
        marked(w, "Milestone 1", "merged")
        recorded(w, 1, "escalated")

    answer = ran(live(w, real, acting(real, merged), statuses=reads), preflight(w))

    assert (reads.asked, answer["order"], answer["entries"][m2], answer["entries"][m3]) == (
        [m1], [m1, m2, m3], blocked(m2, m1), blocked(m3, m1),
    )


@pytest.mark.parametrize("closing, failing, expected_asked", [
    pytest.param(("merged", "todo"), False, lambda m1: [], id="blocker_set_back_open_is_not_asked"),
    pytest.param(("merged",), True, lambda m1: [m1], id="landing_read_raises"),
])
def test_a_blocker_that_did_not_end_done_keeps_its_dependent_blocked(closing, failing, expected_asked):
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = Real(w, gated=[m1])
    reads = Reads(w, failing=failing)

    def closed() -> None:
        second_subtask(w, 1)
        recorded(w, 1, "done")
        for status in closing:
            marked(w, "Milestone 1", status)

    answer = ran(live(w, real, acting(real, closed), statuses=reads), preflight(w))

    assert (reads.asked, ("run", m2) in real.log, answer["entries"][m2]) == (
        expected_asked(m1), False, blocked(m2, m1),
    )


@pytest.mark.parametrize("holder_of, story, failing, adopted", [
    pytest.param(1, None, False, True, id="own_milestone_run"),
    pytest.param(1, "Story 1", False, False, id="a_story_run_of_the_milestone"),
    pytest.param(2, None, False, False, id="another_milestones_run"),
    pytest.param(1, None, True, False, id="ownership_read_raises"),
])
def test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption(holder_of, story, failing, adopted):
    w = a_board((1, ()), (2, ()))
    m1, holder = milestone(w, 1), milestone(w, holder_of)
    run_id = mint_run_id(holder, NOW)
    claimed = ClaimedError(ClaimHolder(key=card_claim(m1), run_id=run_id, pid=os.getpid(), host=HERE, heartbeat_at=NOW), NOW)
    runs = Runs(gated=[m1], raises={m1: claimed})

    def ended() -> None:
        marked(w, "Milestone 1", "done")
        written(w, a_run(run_id, holder, "done", story and w.ids[story]))

    answer = ran(live(w, runs, acting(runs, ended), statuses=Reads(w, failing=failing)), preflight(w))

    expected = adopted_done(m1) if adopted else {"milestone_id": m1, "status": "escalated", "error": f"ClaimedError: {claimed}"}
    assert (runs.log.count(("run", m1)), answer["entries"][m1]) == (1, expected)


def test_a_misshapen_new_milestone_is_set_aside_and_the_rest_runs():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(real, lambda: joined.update(added(w, [*a_misshapen_milestone(2), *a_milestone(3)])))

    answer = ran(live(w, real, pause), preflight(w))

    m2, m3 = joined["Milestone 2"], joined["Milestone 3"]
    change = {"change": "set_aside", "milestone_id": m2, "detail": shape_refused(joined, 2)}
    assert (real.log, answer["order"], answer["entries"][m2], statuses_of(answer)[m3]) == (
        [("run", m1), ("run", m3), ("end", m3), ("end", m1)], [m1, m3, m2], blocked_for(m2, shape_refused(joined, 2)),
        "done",
    )
    assert (comments(w, m2), recorded_runs(w)) == (
        [(board_change_comment(change), "unlit")], sorted(mint_run_id(each, NOW) for each in (m1, m3)),
    )


def test_a_set_aside_is_recorded_once_and_commented_on_its_card():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(real, lambda: joined.update(added(w, a_misshapen_milestone(2))), nothing, nothing)

    answer = ran(live(w, real, pause), preflight(w))

    m2 = joined["Milestone 2"]
    change = {"change": "set_aside", "milestone_id": m2, "detail": shape_refused(joined, 2)}
    assert (answer["changes"], comments(w, m2)) == ([change], [(board_change_comment(change), "unlit")])


def test_a_milestone_repaired_meanwhile_joins_at_the_next_pick():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(
        real, lambda: joined.update(added(w, a_misshapen_milestone(2))),
        lambda: set_status(w, joined["Story 2 deep card"], "canceled"),
    )

    answer = ran(live(w, real, pause), preflight(w))

    m2 = joined["Milestone 2"]
    changes = [
        {"change": "set_aside", "milestone_id": m2, "detail": shape_refused(joined, 2)},
        {"change": "joined", "milestone_id": m2, "detail": ""},
    ]
    assert (answer["changes"], comments(w, m2)[:2], shown(answer)[m2]) == (
        changes, [(board_change_comment(change), "unlit") for change in changes], done(m2),
    )


def test_a_foreign_claim_at_a_reread_sets_one_milestone_aside():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    joined: dict[str, str] = {}

    def claimed() -> None:
        joined.update(added(w, [*a_milestone(2), *a_milestone(3)]))
        held(w, OTHER_RUN, card_claim(joined["Story 2"]))

    answer = ran(live(w, real, acting(real, claimed, nothing)), preflight(w))

    m2, m3 = joined["Milestone 2"], joined["Milestone 3"]
    holder = ClaimHolder(key=card_claim(joined["Story 2"]), run_id=OTHER_RUN, pid=os.getpid(), host=HERE, heartbeat_at=NOW)
    reason = f"ClaimedError: {ClaimedError(holder, NOW)}"
    assert (real.log, answer["order"], shown(answer)[m2], answer["changes"]) == (
        [("run", m1), ("run", m3), ("end", m3), ("end", m1)], [m1, m3, m2], blocked_for(m2, reason),
        [{"change": "joined", "milestone_id": m3, "detail": ""}, {"change": "set_aside", "milestone_id": m2, "detail": reason}],
    )


def test_a_comment_the_board_refuses_is_dropped_and_the_change_kept():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    joined: dict[str, str] = {}
    refused = Refused()
    pause = acting(runs, lambda: joined.update(added(w, [*a_misshapen_milestone(2), *a_milestone(3)])))

    answer = ran(live(w, runs, pause, board=refused), preflight(w))

    m2, m3 = joined["Milestone 2"], joined["Milestone 3"]
    assert (refused.asked, [change["change"] for change in answer["changes"]], answer["entries"][m3]) == (
        [m3, m2], ["joined", "set_aside"], done(m3),
    )


def test_a_pick_writes_its_comments_before_it_starts_a_milestone():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(real, lambda: joined.update(added(w, a_milestone(2))))

    ran(live(w, real, pause), preflight(w))

    m2 = joined["Milestone 2"]
    assert real.posted[m2] == [(board_change_comment({"change": "joined", "detail": ""}), "unlit")]


def test_a_set_aside_milestone_canceled_meanwhile_gets_no_entry():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(
        real, lambda: joined.update(added(w, a_misshapen_milestone(2))),
        lambda: set_status(w, joined["Milestone 2"], "canceled"),
    )

    answer = ran(live(w, real, pause), preflight(w))

    assert (answer["order"], shown(answer), [change["change"] for change in answer["changes"]]) == (
        [m1], {m1: done(m1)}, ["set_aside"],
    )


def test_an_unreadable_board_keeps_the_last_good_plan_and_is_recorded_once():
    w = a_board((1, ()), (2, ()), (3, (1,)))
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    real = Real(w, gated=[m1, m2])
    joined: dict[str, str] = {}

    def unreadable() -> None:
        joined.update(added(w, a_milestone(4)))
        away()

    def cyclic() -> None:
        back()
        blocked_into_a_cycle(w, "Milestone 1", "Milestone 3")

    def thawed() -> None:
        edged(w, "unblock", "Milestone 1", "Milestone 3")
        real.log.append(("thawed", ""))

    answer = ran(live(w, real, acting(real, unreadable, nothing, cyclic, thawed)), preflight(w))

    m4 = joined["Milestone 4"]
    details = [change["detail"].split(":")[0] for change in answer["changes"] if change["change"] == "frozen"]
    assert (details, statuses_of(answer), real.log.index(("thawed", "")) < real.log.index(("run", m4))) == (
        ["RecordsRefusedError", "DependencyCycleError"], {m1: "done", m2: "done", m3: "done", m4: "done"}, True,
    )


def test_a_frozen_board_with_nothing_running_ends_blocked_with_the_reason():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = Real(w)
    pre = preflight(w)

    away()
    try:
        answer = ran(live(w, real, endless), pre)
    finally:
        back()

    reason = answer["changes"][0]["detail"]
    assert (real.log, answer["entries"], answer["order"], answer["changes"], reason.startswith("RecordsRefusedError: ")) == (
        [], {m1: blocked_for(m1, reason), m2: blocked_for(m2, reason)}, [m1, m2],
        [{"change": "frozen", "milestone_id": "", "detail": reason}], True,
    )


def test_a_milestone_whose_own_run_went_live_meanwhile_is_adopted_not_started():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    own = OwnRun(w, "Milestone 2", a_milestone(2), log=real.log)

    answer = ran(live(w, real, acting(real, own.went_live, own.ended), waits=own.waits), preflight(w))

    m2 = own.card_id
    assert (("run", m2) in real.log, answer["order"], shown(answer)) == (
        False, [m1, m2], {m1: done(m1), m2: adopted_done(m2)},
    )


@pytest.mark.parametrize("status, card, expected", [
    pytest.param("done", "done", lambda m2, m3: done(m3), id="adopted_run_ends_done"),
    pytest.param("escalated", None, lambda m2, m3: blocked(m3, m2), id="adopted_run_ends_escalated"),
])
def test_a_dependent_of_an_adopted_milestone_still_waits_for_its_run(status, card, expected):
    w = a_board((1, ()))
    real = Real(w, gated=[milestone(w, 1)])
    own = OwnRun(w, "Milestone 2", [*a_milestone(2), *a_milestone(3, (2,))], status=status, card=card, log=real.log)

    answer = ran(live(w, real, acting(real, own.went_live, own.ended), waits=own.waits), preflight(w))

    m2, m3 = own.card_id, own.ids["Milestone 3"]
    assert (("run", m3) in own.seen, ("run", m2) in real.log, shown(answer)[m3]) == (False, False, expected(m2, m3))


def test_a_milestone_adopted_at_launch_is_waited_for_not_started():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = Real(w)
    own = OwnRun(w, "Milestone 1")
    own.went_live()
    pre = preflight(w)

    answer = ran(live(w, real, acting(real, own.ended), waits=own.waits), pre)

    assert (pre.adopted, real.log, shown(answer)) == (
        {m1: own.run_id}, [("run", m2), ("end", m2)], {m1: adopted_done(m1), m2: done(m2)},
    )


@pytest.mark.parametrize("card", ["in_progress", "done"])
def test_a_finished_milestone_with_its_own_live_run_is_adopted_at_launch_and_its_dependent_waits_for_it(card):
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    for title in ("Story 1 subtask 1", "Story 1"):
        set_status(w, w.ids[title], "done")
    set_status(w, m1, card)
    git(REPO, "branch", integrate(w, 1), "main")
    real = Real(w)
    own = OwnRun(w, "Milestone 1", log=real.log)
    own.went_live()
    pre = preflight(w)

    answer = ran(live(w, real, acting(real, own.ended), waits=own.waits), pre)

    assert (pre.adopted, own.seen, real.log, real.calls[m2]["base_branch"], shown(answer)) == (
        {m1: own.run_id}, [], [("run", m2), ("end", m2)], integrate(w, 1), {m1: adopted_done(m1), m2: done(m2)},
    )


def titled(card: CardNode) -> str:
    """A branch prefix read from the card's title: `p-` and the title, lower case, its spaces as dashes."""
    return "p-" + card.title.lower().replace(" ", "-")


class Hold:
    """The agent's first `explore`: it sets `inside`, then waits on its run's worker thread until `release` is set (at
    most `HANG_GUARD` seconds) and passes; every later `explore` passes."""

    def __init__(self) -> None:
        self.inside = threading.Event()
        self.release = threading.Event()

    def held(self) -> None:
        self.inside.set()
        self.release.wait(HANG_GUARD)

    def plays(self) -> dict[str, list[Play]]:
        return {"explore": [Acts(self.held), Passes()]}


def a_held_board(hold: Hold, *milestones: tuple[int, tuple[int, ...]]) -> Wired:
    """`a_board(*milestones)` whose agent plays `hold.plays()`."""
    seeds = [seed for n, blocked_by in milestones for seed in a_milestone(n, blocked_by)]
    w = wired(cards=seeds, plays=hold.plays(), uuids=SPREAD_UUIDS, initialized=True)
    w.app.ports.runs.records.locate(REPO)
    return w


def holding(hold: Hold, *actions: Callable[[], object] | None) -> Pause:
    """A pause whose `n`th call, for each of `actions`, waits on a worker thread until a milestone run is inside its
    held launch (at most `HANG_GUARD` seconds), then runs `actions[n]` and returns, or, for a `None`, never ends on its
    own; every later call sets `hold.release` and never ends on its own."""
    calls: list[float] = []

    async def pause(seconds: float) -> None:
        calls.append(seconds)
        n = len(calls) - 1
        if n >= len(actions):
            hold.release.set()
            await endless(seconds)
            return
        await asyncio.to_thread(hold.inside.wait, HANG_GUARD)
        action = actions[n]
        if action is None:
            await endless(seconds)
            return
        action()

    return pause


class Real:
    """The program's own milestone run of `w`, behind a gate for each id of `gated`: a call notes `("run", id)` in `log`,
    its keyword arguments in `calls[id]` and the comments on the card in `posted[id]`, makes the folders `worktrees`
    names known to the command runner, awaits the id's gate, then runs the milestone and notes `("end", id)`.
    A call cancelled at its gate notes `("cancelled", id)` and re-raises."""

    def __init__(self, w: Wired, gated: Sequence[str] = ()) -> None:
        self._w = w
        self._run = w.milestone_runs().run_async
        self.log: Log = []
        self.calls: dict[str, dict[str, Any]] = {}
        self.posted: dict[str, list[tuple[str, str]]] = {}
        self.gates = {card_id: asyncio.Event() for card_id in gated}

    async def __call__(self, card_id: str, **given: Any) -> dict[str, Any]:
        self.log.append(("run", card_id))
        self.calls[card_id] = given
        self.posted[card_id] = comments(self._w, card_id)
        self._w.fakes.commands.directories.update(worktrees(self._w, card_id, given["branch_prefix"]))
        if card_id in self.gates:
            try:
                await self.gates[card_id].wait()
            except asyncio.CancelledError:
                self.log.append(("cancelled", card_id))
                raise
        report = await self._run(card_id, **given)
        self.log.append(("end", card_id))
        return report


def worktrees(w: Wired, card_id: str, prefix: str) -> list[str]:
    """The integrate worktree of the milestone `card_id` of `w`'s board under `prefix`, and the worktree of each of its
    subtasks, as a milestone run names them."""
    tree = w.app.ports.runs.board.tree(card_id, repo_dir=w.repository)
    subtasks = [subtask for story in tree.children for subtask in story.children]
    return [
        str(WORKTREES / f"{prefix}-integrate"),
        *(str(WORKTREES / prefix / f"task-{subtask.title.lower().replace(' ', '-')}-{subtask.id[:8]}") for subtask in subtasks),
    ]


def recorded_runs(w: Wired) -> list[str]:
    """Each run `w`'s store holds an event of, sorted."""
    return sorted({run_id for run_id, _kind in events(w)})


SHOWN = ("milestone_id", "status", "done", "adopted", "blocked_by", "reason")
"""The keys of an entry a test of the real milestone run compares; the rest is the milestone run's own report."""


def shown(answer: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Each entry of `answer["entries"]`, keeping only its keys of `SHOWN`."""
    return {card_id: {key: entry[key] for key in SHOWN if key in entry} for card_id, entry in answer["entries"].items()}


def statuses_of(answer: dict[str, Any]) -> dict[str, str]:
    """Each milestone of `answer["entries"]` with the status of its entry."""
    return {card_id: entry["status"] for card_id, entry in answer["entries"].items()}


def renamed(w: Wired, title: str, new_title: str) -> None:
    """Retitle the card `title` of `w`'s board `new_title` through the program's own `update`."""
    with contextlib.chdir(w.repository):
        result = CliRunner().invoke(w.app.cli, ["update", w.ids[title], "--title", new_title], obj=w.app)
    assert result.exit_code == 0, result.output


def test_a_started_milestone_keeps_the_prefix_and_base_of_its_start_while_its_claims_are_held():
    hold = Hold()
    w = a_held_board(hold, (1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = Real(w)
    service = live(w, real, holding(hold, lambda: renamed(w, "Milestone 1", "Milestone one")))
    pre = w.board_preflights().preflight(root=REPO, base_branch="main", branch_prefix_of=titled, max_concurrent=1)

    answer = asyncio.run(asyncio.wait_for(service.run(pre, GIVEN, branch_prefix_of=titled), HANG_GUARD))

    assert (statuses_of(answer), answer["changes"], real.calls[m2]["base_branch"]) == (
        {m1: "done", m2: "done"}, [], "p-milestone-1-integrate",
    )



def away() -> None:
    """Move `REPO` aside, so that the run store refuses to read its runs and claims."""
    REPO.rename(REPO.with_name("away"))


def back() -> None:
    """Move `REPO` back from where `away` put it."""
    REPO.with_name("away").rename(REPO)


def second_subtask(w: Wired, n: int) -> None:
    """Give `Story <n>` of `w`'s board a second subtask with no edge to the first, so that a run of `Milestone <n>`
    escalates."""
    added(w, [CardSeed(f"Story {n} subtask 2", parent=f"Story {n}")])


def test_a_board_that_froze_and_recovered_blocks_a_dependent_on_its_blocker_not_on_the_freeze():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = Real(w, gated=[m1])

    def frozen() -> None:
        second_subtask(w, 1)
        away()

    answer = ran(live(w, real, acting(real, frozen, back)), preflight(w))

    assert ([change["change"] for change in answer["changes"]], statuses_of(answer), answer["entries"][m2]) == (
        ["frozen"], {m1: "escalated", m2: "blocked"}, blocked(m2, m1),
    )


def test_a_freeze_after_a_set_aside_gives_the_set_aside_milestone_the_frozen_reason():
    w = a_board((1, ()), (3, (1,)))
    m1, m3 = milestone(w, 1), milestone(w, 3)
    real = Real(w, gated=[m1])
    joined: dict[str, str] = {}

    try:
        answer = ran(live(w, real, acting(real, lambda: joined.update(added(w, a_misshapen_milestone(2))), away)), preflight(w))
    finally:
        back()

    m2 = joined["Milestone 2"]
    frozen_detail = answer["changes"][-1]["detail"]
    assert ([change["change"] for change in answer["changes"]], answer["order"], answer["entries"][m2]) == (
        ["set_aside", "frozen"], [m1, m3, m2], blocked_for(m2, frozen_detail),
    )
    assert (answer["entries"][m3], frozen_detail.startswith("RecordsRefusedError: ")) == (blocked_for(m3, frozen_detail), True)


class Killing(Noting):
    """`Noting`, whose every `reread` after the first notes its thread and `("reread", "")`, then raises `killed`."""

    def __init__(self, w: Wired, log: Log, killed: BaseException) -> None:
        super().__init__(w, log)
        self._killed = killed

    def reread(
        self, pre: BoardPreflight, *, branch_prefix_of: Callable[[CardNode], str], started: Collection[str],
    ) -> BoardReread:
        if self.threads:
            self.threads.append(threading.get_ident())
            self.log.append(("reread", ""))
            raise self._killed
        return super().reread(pre, branch_prefix_of=branch_prefix_of, started=started)


def test_a_base_exception_from_the_reread_cancels_the_running_milestones_and_propagates():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    real = Real(w, gated=[m1])
    killed = Killed()
    service, pre = live(w, real, acting(real, nothing), Killing(w, real.log, killed)), preflight(w)

    async def guarded() -> BaseException:
        with pytest.raises(Killed) as caught:
            await asyncio.wait_for(service.run(pre, GIVEN, branch_prefix_of=a_board_prefix), HANG_GUARD)
        return caught.value

    raised = asyncio.run(guarded())

    assert (raised is killed, real.log) == (True, [("reread", ""), ("run", m1), ("reread", ""), ("cancelled", m1)])


class Doubling(Noting):
    """`Noting`, whose `reread` answers the real plan with each milestone's `blocked_by` given twice."""

    def reread(
        self, pre: BoardPreflight, *, branch_prefix_of: Callable[[CardNode], str], started: Collection[str],
    ) -> BoardReread:
        reread = super().reread(pre, branch_prefix_of=branch_prefix_of, started=started)
        cards = [card.model_copy(update={"blocked_by": [*card.blocked_by, *card.blocked_by]}) for card in reread.plan.milestones]
        return dataclasses.replace(reread, plan=dataclasses.replace(reread.plan, milestones=cards))


def test_a_blocker_named_twice_is_named_once_in_the_dependents_blocked_entry():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = Real(w, gated=[m1])

    answer = ran(live(w, real, acting(real, lambda: second_subtask(w, 1)), Doubling(w, real.log)), preflight(w))

    assert (statuses_of(answer), answer["entries"][m2]) == ({m1: "escalated", m2: "blocked"}, blocked(m2, m1))


def test_a_blocker_that_ended_done_is_never_asked_whether_it_landed():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    reads = Reads(w)

    answer = ran(live(w, Real(w), endless, statuses=reads), preflight(w))

    assert (reads.asked, statuses_of(answer)) == ([], {m1: "done", m2: "done"})


def test_an_unlanded_blocker_of_a_started_dependent_is_never_asked_whether_it_landed():
    w = a_board((1, ()), (2, ()))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = Real(w, gated=[m1, m2])
    reads = Reads(w)

    def blocked_meanwhile() -> None:
        edged(w, "block", "Milestone 2", "Milestone 1")
        second_subtask(w, 1)
        marked(w, "Milestone 1", "merged")

    answer = ran(live(w, real, acting(real, blocked_meanwhile), statuses=reads), preflight(w))

    assert (reads.asked, statuses_of(answer)) == ([], {m1: "escalated", m2: "done"})


OWN_PREFIX = "mine"
"""The branch prefix of a milestone run started by hand with `--branch-prefix`."""


def own_run(w: Wired, n: int, prefix: str | None = None, base: str = "main") -> str:
    """Run `Milestone <n>` of `w`'s board to its end as `unlit run --milestone` does, under `prefix` (the prefix a board
    gives it when `None`) from the branch `base`, then move the clock on so that a later run is newer; answers the run's status."""
    card = milestone(w, n)
    w.app.ports.runs.records.locate(REPO)
    under = f"p{card[:8]}" if prefix is None else prefix
    asyncio.run(asyncio.wait_for(Real(w)(card, root=REPO, base_branch=base, branch_prefix=under, **GIVEN), HANG_GUARD))
    status = w.app.ports.runs.statuses.latest_run_status(card, REPO)
    w.fakes.clock.advance(60)
    assert status is not None
    return status


def suites_answer(w: Wired, *codes: int) -> None:
    """The suite of `w`'s runs exits with each of `codes` in turn, the last one repeating."""
    w.fakes.commands.answers = [(["true"], [a_result("", code) for code in codes])]


def holds(branch: str, earlier: str) -> bool:
    """Whether the branch `branch` of `REPO` holds every commit of the branch `earlier`."""
    return git(REPO, "rev-list", f"{branch}..{earlier}") == ""


def built_on(w: Wired, n: int, branch: str) -> bool:
    """Whether the integrate branch of `Milestone <n>` holds the work of the branch `branch`, which `main` does not."""
    return holds(integrate(w, n), branch) and not holds("main", branch)


def a_failed_suite_at_the_join(w: Wired) -> None:
    """The suite passes for the one card of the next run and fails at its joining step, then passes."""
    suites_answer(w, 0, 1, 0)


def test_a_relaunched_board_runs_a_blocker_again_whose_final_suite_failed_and_builds_the_dependent_on_it():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    a_failed_suite_at_the_join(w)
    first = own_run(w, 1)
    closed = w.statuses()["Milestone 1"]
    real = Real(w)

    answer = ran(live(w, real, endless), preflight(w))

    assert (first, closed, statuses_of(answer), real.log, real.calls[m2]["base_branch"]) == (
        "escalated", "done", {m1: "done", m2: "done"}, [("run", m1), ("end", m1), ("run", m2), ("end", m2)],
        integrate(w, 1),
    )
    assert built_on(w, 2, integrate(w, 1))


def test_a_relaunched_board_holds_the_dependent_of_a_blocker_whose_merge_conflict_is_unresolved():
    seeds = [
        *a_milestone(1), CardSeed("Story 1b", parent="Milestone 1"), CardSeed("Story 1b subtask 1", parent="Story 1b"),
        *a_milestone(2, (1,)),
    ]
    w = wired(cards=seeds, plays={"resolve": [Garbles("not json")]}, uuids=SPREAD_UUIDS, initialized=True)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    first = own_run(w, 1)
    closed = w.statuses()["Milestone 1"]
    real = Real(w)

    answer = ran(live(w, real, endless), preflight(w))

    assert (first, closed, statuses_of(answer), real.log, answer["entries"][m2]) == (
        "escalated", "done", {m1: "escalated", m2: "blocked"}, [("run", m1), ("end", m1)], blocked(m2, m1),
    )


@pytest.mark.parametrize("prefix, codes, status, expected_log, base", [
    pytest.param(
        None, (0, 1, 0), "escalated", lambda m1, m2: [("run", m1), ("end", m1), ("run", m2), ("end", m2)],
        lambda w: integrate(w, 1), id="failed_at_its_joining_step",
    ),
    pytest.param(
        OWN_PREFIX, (0,), "done", lambda m1, m2: [("run", m2), ("end", m2)], lambda w: f"{OWN_PREFIX}-integrate",
        id="done_under_its_own_prefix",
    ),
    pytest.param(
        OWN_PREFIX, (0, 1, 0), "escalated", lambda m1, m2: [("run", m1), ("end", m1), ("run", m2), ("end", m2)],
        lambda w: f"{OWN_PREFIX}-integrate", id="failed_under_its_own_prefix",
    ),
])
def test_a_run_adopted_at_launch_that_ended_before_the_first_reread_is_judged_by_how_it_ended(
    prefix, codes, status, expected_log, base,
):
    launched: list[BoardPreflight] = []
    seeds = [*a_milestone(1), *a_milestone(2, (1,))]
    plays = {"explore": [Acts(lambda: launched.append(preflight(w))), Passes()]}
    w = wired(cards=seeds, plays=plays, uuids=SPREAD_UUIDS, initialized=True)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    suites_answer(w, *codes)
    first = own_run(w, 1, prefix)
    real = Real(w)

    answer = ran(live(w, real, endless), launched[0])

    assert (list(launched[0].adopted), first, real.log, real.calls[m2]["base_branch"], set(statuses_of(answer).values())) == (
        [m1], status, expected_log(m1, m2), base(w), {"done"},
    )
    assert built_on(w, 2, base(w))


def test_a_relaunched_board_builds_on_the_branch_of_a_blocker_that_ran_under_its_own_prefix():
    w = a_board((1, ()), (2, (1,)))
    m2 = milestone(w, 2)
    first = own_run(w, 1, OWN_PREFIX)
    real = Real(w)

    answer = ran(live(w, real, endless), preflight(w))

    assert (first, real.log, statuses_of(answer), real.calls[m2]["base_branch"]) == (
        "done", [("run", m2), ("end", m2)], {m2: "done"}, f"{OWN_PREFIX}-integrate",
    )
    assert built_on(w, 2, f"{OWN_PREFIX}-integrate")


def test_a_dependent_of_an_adopted_run_under_its_own_prefix_is_built_on_the_branch_that_run_left():
    hold = Hold()
    w = a_held_board(hold, (1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    by_hand = threading.Thread(target=own_run, args=(w, 1, OWN_PREFIX))
    by_hand.start()
    assert hold.inside.wait(HANG_GUARD)
    real = Real(w)

    async def waits(_seconds: float) -> None:
        hold.release.set()
        await asyncio.to_thread(by_hand.join, HANG_GUARD)

    answer = ran(live(w, real, endless, waits=waits), preflight(w))

    assert (shown(answer)[m1], statuses_of(answer)[m2], real.log, real.calls[m2]["base_branch"]) == (
        adopted_done(m1), "done", [("run", m2), ("end", m2)], f"{OWN_PREFIX}-integrate",
    )
    assert built_on(w, 2, f"{OWN_PREFIX}-integrate")


def test_a_half_built_blocker_that_ran_under_its_own_prefix_never_lets_its_dependent_start():
    story = [CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"])]
    seeds = [*a_milestone(1), *story, *a_milestone(2, (1,))]
    w = wired(cards=seeds, plays={"explore": [Passes(), Garbles("not json")]}, uuids=SPREAD_UUIDS, initialized=True)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    first = own_run(w, 1, OWN_PREFIX)
    half = (w.statuses()["Story 1 subtask 1"], w.statuses()["Story 1 subtask 2"] == "done")
    w.agent.plays.clear()
    real = Real(w)

    answer = ran(live(w, real, endless), preflight(w))

    assert (first, half, real.calls[m1]["branch_prefix"], statuses_of(answer), answer["entries"][m2]) == (
        "escalated", ("done", False), f"p{m1[:8]}", {m1: "escalated", m2: "blocked"}, blocked(m2, m1),
    )


DEAD_PID = 4242
"""The pid of a process of this host that is gone."""


def a_killed_board(*seeds: CardSeed, plays: Mapping[str, Sequence[Play]] | None = None) -> Wired:
    """The program over `REPO` with `seeds` on its board, on a host whose process `DEAD_PID` is gone; `REPO` is located."""
    w = wired(cards=seeds, plays=plays, uuids=SPREAD_UUIDS, initialized=True, alive={DEAD_PID: False})
    w.app.ports.runs.records.locate(REPO)
    return w


def killed_holding(w: Wired, run_id: str) -> None:
    """The process of `run_id` is killed: its lease stays behind, held by `DEAD_PID`."""
    a_lease_row(w, LeaseHolder(run_id, DEAD_PID, HERE, w.fakes.clock.now()))


def abandoned(w: Wired, n: int, blocker: int, run_id: str) -> str:
    """The refusal of `Milestone <n>` for its blocker `Milestone <blocker>`, whose run `run_id` was killed."""
    first = milestone(w, blocker)
    return (
        f"milestone {milestone(w, n)} is blocked by milestone {first}, whose run {run_id} recorded no end and is not"
        f" live: `unlit resume {run_id}`, or mark {first} merged if its work has landed"
    )


def test_a_blocker_whose_run_was_killed_at_its_joining_step_is_no_base():
    w = a_killed_board(*a_milestone(1), *a_milestone(2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    pre = preflight(w)
    w.fakes.commands.answers = [(["true"], [a_result(), Killed(), a_result()])]
    with pytest.raises(Killed):
        own_run(w, 1)
    run_id = mint_run_id(m1, NOW)
    killed_holding(w, run_id)
    real = Real(w)

    with pytest.raises(MilestoneBlockersError) as caught:
        preflight(w)
    answer = ran(live(w, real, endless), pre)

    assert (w.statuses()["Milestone 1"], git(REPO, "branch", "--list", integrate(w, 1)) != "") == ("done", True)
    assert (str(caught.value), real.log, answer["entries"]) == (
        abandoned(w, 2, 1, run_id), [], {m2: blocked_for(m2, f"MilestoneBlockersError: {abandoned(w, 2, 1, run_id)}")},
    )


def test_an_adopted_run_whose_process_is_killed_during_the_wait_never_lets_its_dependent_start():
    w = a_killed_board(*a_milestone(1, status="done"), *a_milestone(2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    git(REPO, "branch", integrate(w, 1), "main")
    own = OwnRun(w, "Milestone 1")
    own.went_live()
    real = Real(w)

    async def waits(_seconds: float) -> None:
        killed_holding(w, own.run_id)

    answer = ran(live(w, real, endless, waits=waits), preflight(w))

    assert (real.log, answer["entries"]) == ([], {
        m1: {"milestone_id": m1, "status": "escalated", "adopted": True},
        m2: blocked(m2, m1),
    })


def test_two_old_failed_milestones_under_one_prefix_that_nothing_waits_for_are_left_alone():
    w = a_board((1, ()), (2, ()), (3, ()))
    m3 = milestone(w, 3)
    suites_answer(w, 0, 1, 0, 1, 0)
    ends = [own_run(w, n, OWN_PREFIX) for n in (1, 2)]
    real = Real(w)

    answer = ran(live(w, real, endless), preflight(w))

    assert (ends, w.statuses()["Milestone 1"], w.statuses()["Milestone 2"], real.log, statuses_of(answer)) == (
        ["escalated"] * 2, "done", "done", [("run", m3), ("end", m3)], {m3: "done"},
    )


def killed() -> None:
    """The process of the run is killed while its agent works."""
    raise Killed


def two_stories_and_a_dependent(plays: Mapping[str, Sequence[Play]] | None = None) -> Wired:
    """`a_killed_board` with `Milestone 1`, whose `Story 1` and `Story 1b` write the same file, and `Milestone 2` blocked
    by it."""
    second = [CardSeed("Story 1b", parent="Milestone 1"), CardSeed("Story 1b subtask 1", parent="Story 1b")]
    return a_killed_board(*a_milestone(1), *second, *a_milestone(2, (1,)), plays=plays)


def killed_at_the_join(w: Wired) -> str:
    """Run `Milestone 1` of `w`'s board until its process is killed, with every card done; answers the run's id."""
    with pytest.raises(Killed):
        own_run(w, 1)
    run_id = mint_run_id(milestone(w, 1), NOW)
    killed_holding(w, run_id)
    assert w.statuses()["Milestone 1"] == "done"
    return run_id


def held_tips(w: Wired, n: int) -> list[bool]:
    """Whether the integrate branch of `Milestone <n>` holds the tip of `Story 1` and that of `Story 1b`."""
    prefix = f"p{milestone(w, 1)[:8]}"
    titles = ("Story 1 subtask 1", "Story 1b subtask 1")
    return [holds(integrate(w, n), f"{prefix}/task-{t.lower().replace(' ', '-')}-{w.ids[t][:8]}") for t in titles]


def test_a_run_killed_at_its_final_suite_is_resumed_to_done_and_the_dependent_is_built_on_the_full_result():
    w = two_stories_and_a_dependent()
    m2 = milestone(w, 2)
    w.fakes.commands.answers = [(["true"], [a_result(), a_result(), a_result(), Killed(), a_result()])]
    run_id = killed_at_the_join(w)

    with pytest.raises(MilestoneBlockersError) as caught:
        preflight(w)
    resumed = w.resumes().resume(run_id, REPO)
    real = Real(w)
    answer = ran(live(w, real, endless), preflight(w))

    assert (str(caught.value), resumed["done"], real.log, statuses_of(answer), real.calls[m2]["base_branch"]) == (
        abandoned(w, 2, 1, run_id), True, [("run", m2), ("end", m2)], {m2: "done"}, integrate(w, 1),
    )
    assert held_tips(w, 2) == [True, True]


def test_a_run_killed_inside_a_merge_is_resumed_to_done_once_a_person_finished_that_merge():
    w = two_stories_and_a_dependent({"resolve": [Acts(killed)]})
    m2 = milestone(w, 2)
    run_id = killed_at_the_join(w)
    partial = held_tips(w, 1)
    joined = WORKTREES / integrate(w, 1)

    with pytest.raises(MilestoneBlockersError) as caught:
        preflight(w)
    unfinished = w.resumes().resume(run_id, REPO)
    git(joined, "checkout", "--theirs", ".")
    git(joined, "add", "--all")
    git(joined, "commit", "-q", "--no-edit")
    resumed = w.resumes().resume(run_id, REPO)
    answer = ran(live(w, Real(w), endless), preflight(w))

    assert (partial, str(caught.value), unfinished["escalated"], str(joined) in unfinished["detail"]) == (
        [True, False], abandoned(w, 2, 1, run_id), True, True,
    )
    assert (resumed["done"], statuses_of(answer), held_tips(w, 2)) == (True, {m2: "done"}, [True, True])


def test_a_story_added_to_a_built_blocker_holds_its_dependent_until_a_milestone_run_built_it():
    w = a_board((1, ()), (2, (1,)))
    m2 = milestone(w, 2)
    first = own_run(w, 1, OWN_PREFIX)
    added_ids = added(w, [CardSeed("Story 1b", parent="Milestone 1"), CardSeed("Story 1b subtask 1", parent="Story 1b")])
    set_status(w, milestone(w, 1), "done")

    with pytest.raises(MilestoneBlockersError, match="done over open cards"):
        preflight(w)
    second = own_run(w, 1, OWN_PREFIX)
    real = Real(w)
    answer = ran(live(w, real, endless), preflight(w))

    tip = f"{OWN_PREFIX}/task-story-1b-subtask-1-{added_ids['Story 1b subtask 1'][:8]}"
    assert (first, second, real.log, statuses_of(answer), built_on(w, 2, tip)) == (
        "done", "done", [("run", m2), ("end", m2)], {m2: "done"}, True,
    )


def test_a_milestone_run_under_its_first_prefix_repairs_a_blocker_that_failed_under_a_second_one():
    story = [CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"])]
    plays = {"explore": [Passes(), Garbles("not json"), Garbles("not json"), Garbles("not json"), Passes()]}
    w = wired(cards=[*a_milestone(1), *story, *a_milestone(2, (1,))], plays=plays, uuids=SPREAD_UUIDS, initialized=True)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    first = own_run(w, 1, OWN_PREFIX)
    second = own_run(w, 1)
    w.agent.plays.clear()
    resumed = w.resumes().resume(mint_run_id(m1, NOW), REPO)
    stuck = ran(live(w, Real(w), endless), preflight(w))
    w.fakes.clock.advance(60)
    repaired = own_run(w, 1, OWN_PREFIX)
    real = Real(w)
    answer = ran(live(w, real, endless), preflight(w))

    assert (first, second, resumed["done"], statuses_of(stuck)) == (
        "escalated", "escalated", True, {m1: "escalated", m2: "blocked"},
    )
    assert (repaired, real.log, real.calls[m2]["base_branch"], statuses_of(answer)) == (
        "done", [("run", m2), ("end", m2)], f"{OWN_PREFIX}-integrate", {m2: "done"},
    )


@pytest.mark.parametrize("cards_too, ended", [(False, "done"), (True, "escalated")], ids=["it_alone", "with_its_card_branches"])
def test_a_blocker_whose_integrate_branch_is_gone_joins_again_only_from_its_card_branches(cards_too, ended):
    w = a_board((1, ()), (2, (1,)))
    own_run(w, 1, OWN_PREFIX)
    listed = git(REPO, "worktree", "list", "--porcelain").splitlines()
    for folder in [line.removeprefix("worktree ") for line in listed if line.startswith("worktree ")][1:]:
        git(REPO, "worktree", "remove", "--force", folder)
    git(REPO, "branch", "-D", f"{OWN_PREFIX}-integrate")
    if cards_too:
        git(REPO, "branch", "-D", f"{OWN_PREFIX}/task-story-1-subtask-1-{w.ids['Story 1 subtask 1'][:8]}")

    with pytest.raises(MilestoneBlockersError, match="when the branches of its cards still exist"):
        preflight(w)

    assert own_run(w, 1, OWN_PREFIX) == ended


class RunAgain(Real):
    """`Real`, whose first run of `Milestone 1`, once it ended, moves the clock on, calls `meanwhile` on a worker thread
    and only then answers: what a person does before the board reads again."""

    def __init__(self, w: Wired, meanwhile: Callable[[], object]) -> None:
        super().__init__(w)
        self._w = w
        self._meanwhile = meanwhile

    async def __call__(self, card_id: str, **given: Any) -> dict[str, Any]:
        report = await super().__call__(card_id, **given)
        if card_id == milestone(self._w, 1):
            self._w.fakes.clock.advance(60)
            await asyncio.to_thread(self._meanwhile)
        return report


def failed_again(w: Wired) -> None:
    """`Milestone 1` is run again by hand and its final suite fails."""
    suites_answer(w, 1, 0)
    assert own_run(w, 1) == "escalated"


def killed_again(w: Wired) -> None:
    """`Milestone 1` is run again by hand and its process is killed at its final suite."""
    w.fakes.commands.answers = [(["true"], [Killed(), a_result()])]
    with pytest.raises(Killed):
        own_run(w, 1)


@pytest.mark.parametrize("again, said", [
    pytest.param(failed_again, lambda m1, run: (
        f"whose run {run} ended escalated after this board run had built it: run it again with"
        f" `unlit run --milestone {m1} --branch-prefix p{m1[:8]}`, or mark {m1} merged if its work has landed"
    ), id="failed"),
    pytest.param(killed_again, lambda m1, run: (
        f"whose run {run} recorded no end and is not live: `unlit resume {run}`, or mark {m1} merged if its work has landed"
    ), id="killed"),
])
def test_a_blocker_run_again_by_hand_that_did_not_end_done_holds_its_dependent_and_no_other(again, said):
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    new: dict[str, str] = {}

    def meanwhile() -> None:
        again(w)
        new.update(added(w, a_milestone(3)))

    real = RunAgain(w, meanwhile)

    answer = ran(live(w, real, endless), preflight(w))

    m3 = new["Milestone 3"]
    run_id = w.app.ports.runs.statuses.own_milestone_runs(REPO).newest(m1).id
    reason = f"MilestoneBlockersError: milestone {m2} is blocked by milestone {m1}, {said(m1, run_id)}"
    assert (real.log, statuses_of(answer), answer["entries"][m2]) == (
        [("run", m1), ("end", m1), ("run", m3), ("end", m3)], {m1: "done", m2: "blocked", m3: "done"}, blocked_for(m2, reason),
    )
    assert {"change": "set_aside", "milestone_id": m2, "detail": reason} in answer["changes"]


def test_a_blocker_run_again_by_hand_and_still_live_is_waited_for_and_its_dependent_built_on_the_new_work():
    hold = Hold()
    seeds = [*a_milestone(1), *a_milestone(2, (1,))]
    w = wired(cards=seeds, plays={"explore": [Passes(), Acts(hold.held), Passes()]}, uuids=SPREAD_UUIDS, initialized=True)
    w.app.ports.runs.records.locate(REPO)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    new: dict[str, str] = {}
    by_hand = threading.Thread(target=own_run, args=(w, 1))

    def meanwhile() -> None:
        new.update(added(w, [CardSeed("Story 1b", parent="Milestone 1"), CardSeed("Story 1b subtask 1", parent="Story 1b")]))
        by_hand.start()
        assert hold.inside.wait(HANG_GUARD)
        new.update(added(w, a_milestone(3)))

    real = RunAgain(w, meanwhile)
    before: Log = []

    async def waits(_seconds: float) -> None:
        before.extend(real.log)
        hold.release.set()
        await asyncio.to_thread(by_hand.join, HANG_GUARD)

    answer = ran(live(w, real, endless, waits=waits), preflight(w))

    tip = f"p{m1[:8]}/task-story-1b-subtask-1-{new['Story 1b subtask 1'][:8]}"
    assert (("run", m2) in before, shown(answer)[m1], statuses_of(answer), answer["order"].count(m1)) == (
        False, adopted_done(m1), {m1: "done", m2: "done", new["Milestone 3"]: "done"}, 1,
    )
    assert built_on(w, 2, tip)


@pytest.mark.parametrize("status", ["done", "todo"])
def test_a_story_added_to_a_blocker_this_board_built_holds_its_dependent(status):
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)

    def meanwhile() -> None:
        added(w, [CardSeed("Story 1b", parent="Milestone 1"), CardSeed("Story 1b subtask 1", parent="Story 1b")])
        set_status(w, m1, status)

    real = RunAgain(w, meanwhile)

    answer = ran(live(w, real, endless), preflight(w))

    assert (real.log, statuses_of(answer), "over open cards" in answer["entries"][m2]["reason"]) == (
        [("run", m1), ("end", m1)], {m1: "done", m2: "blocked"}, True,
    )


class Listings(Reads):
    """`Reads` that also answers `own_milestone_runs` from `w`'s real statuses, noting each call in `listed`."""

    def __init__(self, w: Wired) -> None:
        super().__init__(w)
        self.listed = 0

    def own_milestone_runs(self, root: Path) -> OwnRuns:
        self.listed += 1
        return self._real.own_milestone_runs(root)


def test_a_dependent_of_a_blocker_nobody_touched_starts_at_the_pick_its_blocker_ended_with_one_listing_a_pick():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = Real(w)
    listings = Listings(w)
    ports = w.app.ports.runs
    preflights = BoardPreflightService(
        ports.records, ports.board, ports.steps, w.fakes.clock, listings, w.blocker_bases(),
    )

    ran(live(w, real, endless, preflights, statuses=listings), preflight(w))

    assert (real.log, listings.listed) == ([("run", m1), ("end", m1), ("run", m2), ("end", m2)], 2)


def second_story(w: Wired) -> dict[str, str]:
    """`Story 1b` with its one subtask, added to `Milestone 1` of `w`'s board; each title with its card's id."""
    return added(w, [CardSeed("Story 1b", parent="Milestone 1"), CardSeed("Story 1b subtask 1", parent="Story 1b")])


def built_by_a_story_run(w: Wired) -> str:
    """`Story 1b` is added to `Milestone 1` and built by a story run under `OWN_PREFIX`; answers its card's branch."""
    ids = second_story(w)
    w.fakes.commands.directories.update(worktrees(w, milestone(w, 1), OWN_PREFIX))
    report = asyncio.run(w.story_runs().run(ids["Story 1b"], root=REPO, base_branch="main", branch_prefix=OWN_PREFIX, **GIVEN))
    w.fakes.clock.advance(60)
    assert report["done"] is True
    return f"{OWN_PREFIX}/task-story-1b-subtask-1-{ids['Story 1b subtask 1'][:8]}"


def built_by_hand(w: Wired) -> str:
    """`Story 1b` is added to `Milestone 1`, its card's work committed on its branch by hand and both marked `done`;
    answers that branch."""
    ids = second_story(w)
    branch = f"{OWN_PREFIX}/task-story-1b-subtask-1-{ids['Story 1b subtask 1'][:8]}"
    git(REPO, "checkout", "-q", "-b", branch, "main")
    (REPO / "by-hand.txt").write_text("by hand\n", encoding="utf-8")
    git(REPO, "add", "by-hand.txt")
    git(REPO, "commit", "-q", "-m", "by hand")
    git(REPO, "checkout", "-q", "main")
    for title in ("Story 1b subtask 1", "Story 1b"):
        set_status(w, ids[title], "done")
    return branch


@pytest.mark.parametrize("built", [built_by_a_story_run, built_by_hand])
def test_a_card_finished_outside_the_run_of_a_built_blocker_holds_its_dependent_until_a_milestone_run_joins_it(built):
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    first = own_run(w, 1, OWN_PREFIX)
    branch = built(w)
    set_status(w, m1, "done")
    card = next(card.id for story in w.app.ports.runs.board.tree(m1, repo_dir=REPO).children for card in story.children
                if branch.endswith(card.id[:8]))

    with pytest.raises(MilestoneBlockersError) as caught:
        preflight(w)
    joined = own_run(w, 1, OWN_PREFIX)
    real = Real(w)
    answer = ran(live(w, real, endless), preflight(w))

    assert (first, str(caught.value)) == ("done", (
        f"milestone {m2} is blocked by milestone {m1}, whose branch {OWN_PREFIX}-integrate does not hold the branch {branch}"
        f" of its finished card {card}: join it with `unlit run --milestone {m1} --branch-prefix {OWN_PREFIX}`, or cancel"
        f" the card to leave its work out, or mark {m1} merged if its work has landed"
    ))
    assert (joined, real.log, statuses_of(answer), built_on(w, 2, branch)) == (
        "done", [("run", m2), ("end", m2)], {m2: "done"}, True,
    )


def test_a_card_finished_outside_the_run_of_a_blocker_this_board_built_sets_its_dependent_aside():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)

    def meanwhile() -> None:
        ids = second_story(w)
        git(REPO, "branch", f"p{m1[:8]}/task-story-1b-subtask-1-{ids['Story 1b subtask 1'][:8]}", a_tip("elsewhere"))
        for title in ("Story 1b subtask 1", "Story 1b"):
            set_status(w, ids[title], "done")

    real = RunAgain(w, meanwhile)

    answer = ran(live(w, real, endless), preflight(w))

    assert (real.log, statuses_of(answer), "of its finished card" in answer["entries"][m2]["reason"]) == (
        [("run", m1), ("end", m1)], {m1: "done", m2: "blocked"}, True,
    )


def finished_by_hand(w: Wired) -> None:
    """`Story 1b` is added to `Milestone 1`, its card's branch cut with a commit no other branch holds, both `done`."""
    ids = second_story(w)
    git(REPO, "branch", f"p{milestone(w, 1)[:8]}/task-story-1b-subtask-1-{ids['Story 1b subtask 1'][:8]}", a_tip("elsewhere"))
    for title in ("Story 1b subtask 1", "Story 1b"):
        set_status(w, ids[title], "done")


@pytest.mark.parametrize("change, said", [
    pytest.param(second_story, "over open cards", id="left_open"),
    pytest.param(finished_by_hand, "of its finished card", id="finished_by_hand"),
])
def test_a_story_added_to_an_adopted_blocker_after_its_run_ended_holds_its_dependent(change, said):
    hold = Hold()
    w = a_held_board(hold, (1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    by_hand = threading.Thread(target=own_run, args=(w, 1))
    by_hand.start()
    assert hold.inside.wait(HANG_GUARD)
    real = Real(w)

    def ended() -> None:
        hold.release.set()
        by_hand.join(HANG_GUARD)
        change(w)
        set_status(w, m1, "done")

    async def waits(_seconds: float) -> None:
        await asyncio.to_thread(ended)

    answer = ran(live(w, real, endless, waits=waits), preflight(w))

    assert (real.log, shown(answer)[m1], statuses_of(answer)[m2]) == ([], adopted_done(m1), "blocked")
    assert said in answer["entries"][m2]["reason"]


def two_stories_built(*later: CardSeed) -> Wired:
    """The board of `Milestone 1` with `Story 1` and `Story 1b`, built by its own run, `Milestone 2` blocked by it, and
    `later`."""
    seeds = [
        *a_milestone(1), CardSeed("Story 1b", parent="Milestone 1"), CardSeed("Story 1b subtask 1", parent="Story 1b"),
        *a_milestone(2, (1,)), *later,
    ]
    w = wired(cards=seeds, uuids=SPREAD_UUIDS, initialized=True)
    assert own_run(w, 1) == "done"
    return w


def built_branch(w: Wired, title: str, n: int = 1) -> str:
    """The branch of the card `title` of `Milestone <n>` under the prefix a board gives it."""
    return f"p{milestone(w, n)[:8]}/task-{title.lower().replace(' ', '-')}-{w.ids[title][:8]}"


def followed(text: str) -> None:
    """Run each `git` command `text` gives between backquotes, in its order, as a person would paste it into a shell."""
    commands = re.findall(r"`(git [^`]+)`", text)
    assert commands
    for command in commands:
        subprocess.run(command, shell=True, check=True, capture_output=True)


@pytest.mark.parametrize("take_out, why", [
    pytest.param(lambda w: marked(w, "Story 1b", "canceled"), "is canceled", id="its_story_canceled"),
    pytest.param(lambda w: marked(w, "Story 1b subtask 1", "canceled"), "it is canceled", id="the_card_canceled"),
    pytest.param(lambda w: marked(w, "Story 1b", "archived"), "is archived", id="its_story_archived"),
    pytest.param(lambda w: deleted(w, "Story 1b"), "it is no longer on the milestone", id="its_story_deleted"),
    pytest.param(lambda w: moved(w, "Story 1b", "Milestone 3"), "it is on another milestone now", id="its_story_moved"),
])
def test_work_taken_out_of_a_built_blocker_holds_its_dependent_until_the_blocker_is_joined_without_it(take_out, why):
    w = two_stories_built(CardSeed("Milestone 3", status="canceled"))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    kept, dropped = built_branch(w, "Story 1 subtask 1"), built_branch(w, "Story 1b subtask 1")
    take_out(w)

    with pytest.raises(MilestoneBlockersError) as caught:
        preflight(w)
    followed(str(caught.value))
    again = own_run(w, 1)
    answer = ran(live(w, Real(w), endless), preflight(w))

    text = str(caught.value)
    assert text.startswith(f"milestone {m2} is blocked by milestone {m1}, whose branch {integrate(w, 1)} still holds the work of card ")
    assert (why in text, f"`unlit run --milestone {m1} --branch-prefix p{m1[:8]}`" in text, f"mark {m1} merged" in text) == (True,) * 3
    assert (again, statuses_of(answer), built_on(w, 2, kept), holds(integrate(w, 2), dropped)) == (
        "done", {m2: "done"}, True, False,
    )


@pytest.mark.parametrize("status", ["done", "in_progress"])
def test_a_blocker_with_nothing_left_in_play_is_no_base_until_it_is_canceled_too(status):
    w = two_stories_built()
    m1, m2 = milestone(w, 1), milestone(w, 2)
    marked(w, "Milestone 1", status)
    for title in ("Story 1", "Story 1b"):
        marked(w, title, "canceled")

    with pytest.raises(MilestoneBlockersError, match=f"cancel milestone {m1}"):
        preflight(w)
    marked(w, "Milestone 1", "canceled")
    answer = ran(live(w, Real(w), endless), preflight(w))

    assert (statuses_of(answer), holds(integrate(w, 2), built_branch(w, "Story 1 subtask 1"))) == ({m2: "done"}, False)


def test_work_canceled_while_the_board_runs_sets_the_dependent_aside_and_set_done_again_it_goes_on():
    seeds = [
        *a_milestone(1), CardSeed("Story 1b", parent="Milestone 1"), CardSeed("Story 1b subtask 1", parent="Story 1b"),
        *a_milestone(2, (1,)),
    ]
    w = wired(cards=seeds, uuids=SPREAD_UUIDS, initialized=True)
    w.app.ports.runs.records.locate(REPO)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    real = RunAgain(w, lambda: marked(w, "Story 1b", "canceled"))

    answer = ran(live(w, real, endless), preflight(w))
    marked(w, "Story 1b", "done")
    later = ran(live(w, Real(w), endless), preflight(w))

    reason = answer["entries"][m2]["reason"]
    assert (real.log, statuses_of(answer), f"set story {w.ids['Story 1b']} to `done` again" in reason) == (
        [("run", m1), ("end", m1)], {m1: "done", m2: "blocked"}, True,
    )
    assert (statuses_of(later), built_on(w, 2, built_branch(w, "Story 1b subtask 1"))) == ({m2: "done"}, True)


def test_canceled_work_a_card_in_play_stands_on_stays_and_the_dependent_goes_on_with_one_warning():
    second = CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"])
    w = wired(cards=[*a_milestone(1), second, *a_milestone(2, (1,))], uuids=SPREAD_UUIDS, initialized=True)
    m2 = milestone(w, 2)
    assert own_run(w, 1) == "done"
    marked(w, "Story 1 subtask 1", "canceled")

    answer = ran(live(w, Real(w), endless), preflight(w))

    assert (statuses_of(answer), answer["changes"]) == ({m2: "done"}, [{
        "change": "warning", "milestone_id": m2, "detail": (
            f"card {w.ids['Story 1 subtask 1']} is out of the milestone (it is canceled), but {integrate(w, 1)} still holds its"
            f" work, because card {w.ids['Story 1 subtask 2']} stands on it; only a later card that reverts its commits drops"
            " that work"
        ),
    }])
    assert built_on(w, 2, integrate(w, 1))


def calling_at(w: Wired, title: str, call: Callable[[], object]) -> None:
    """The next agents of `w` make `call` when they implement the card `title`."""
    w.fakes.launcher.agent = CallingAgent({}, {(w.ids[title], "implement"): call})


def canceled_in_hand(w: Wired) -> None:
    """`Milestone 1` is run, the last card of `Story 1` canceled while it is built."""
    calling_at(w, "Story 1 subtask 2", lambda: marked(w, "Story 1 subtask 2", "canceled"))
    assert own_run(w, 1) == "done"


def canceled_while_the_run_goes_on(w: Wired) -> None:
    """The same with the card canceled once it was built, while the run builds the next story."""
    calling_at(w, "Story 1b subtask 1", lambda: marked(w, "Story 1 subtask 2", "canceled"))
    assert own_run(w, 1) == "done"


def canceled_after_a_red_join(w: Wired) -> None:
    """The same with the card canceled after the joined suite was red, and the run resumed."""
    suites_answer(w, 0, 0, 0, 0, 1, 0)
    assert own_run(w, 1) == "escalated"
    marked(w, "Story 1 subtask 2", "canceled")
    [run] = [each for each in w.app.ports.runs.statuses.own_milestone_runs(REPO).runs]
    assert w.milestone_runs().run(None, root=REPO, resume_run_id=run.id, **GIVEN)["done"] is True
    w.fakes.clock.advance(60)


def two_cards_then_a_story() -> Wired:
    """The board of `Milestone 1`, with two cards under `Story 1` and one under `Story 1b`, and `Milestone 2` blocked by it."""
    seeds = [
        *a_milestone(1), CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]),
        CardSeed("Story 1b", parent="Milestone 1"), CardSeed("Story 1b subtask 1", parent="Story 1b"), *a_milestone(2, (1,)),
    ]
    w = wired(cards=seeds, uuids=SPREAD_UUIDS, initialized=True)
    w.app.ports.runs.records.locate(REPO)
    return w


@pytest.mark.parametrize("taken_out", [canceled_in_hand, canceled_while_the_run_goes_on, canceled_after_a_red_join])
def test_a_canceled_last_card_the_blockers_done_run_kept_does_not_hold_its_dependent(taken_out):
    w = two_cards_then_a_story()
    m2 = milestone(w, 2)
    taken_out(w)

    answer = ran(live(w, Real(w), endless), preflight(w))

    card = w.ids["Story 1 subtask 2"]
    assert (statuses_of(answer), [each["change"] for each in answer["changes"]]) == ({m2: "done"}, ["warning"]), answer
    assert f"card {card} is out of the milestone (it is canceled), but {integrate(w, 1)} still holds its work" in (
        answer["changes"][0]["detail"]
    )
    assert built_on(w, 2, built_branch(w, "Story 1 subtask 2"))


def test_a_last_card_canceled_after_the_blockers_run_ended_holds_its_dependent():
    w = two_cards_then_a_story()
    assert own_run(w, 1) == "done"
    marked(w, "Story 1 subtask 2", "canceled")

    with pytest.raises(MilestoneBlockersError, match="still holds the work of card"):
        preflight(w)


def test_a_card_renamed_after_a_story_run_built_it_is_seen_as_missing_from_the_blockers_branch():
    w = a_board((1, ()), (2, (1,)))
    own_run(w, 1, OWN_PREFIX)
    branch = built_by_a_story_run(w)
    card = w.app.ports.runs.board.tree(milestone(w, 1), repo_dir=REPO).children[-1].children[0]
    named = dataclasses.replace(w, ids={**w.ids, card.title: card.id})
    set_status(w, milestone(w, 1), "done")
    retitled(named, card.title, "Another name")

    with pytest.raises(MilestoneBlockersError) as caught:
        preflight(w)
    retitled(named, card.title, card.title)
    joined = own_run(w, 1, OWN_PREFIX)
    answer = ran(live(w, Real(w), endless), preflight(w))

    assert (branch in str(caught.value), "give the card the title it had" in str(caught.value)) == (True, True)
    assert (joined, statuses_of(answer), built_on(w, 2, branch)) == ("done", {milestone(w, 2): "done"}, True)


def test_a_blocker_built_without_the_work_of_its_own_blocker_is_no_base_until_it_is_joined_on_it():
    w = a_board((1, ()), (2, (1,)), (3, (2,)))
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    a_failed_suite_at_the_join(w)
    ends = [own_run(w, 1), own_run(w, 2)]

    with pytest.raises(MilestoneBlockersError) as caught:
        preflight(w)
    followed(str(caught.value))
    ends += [own_run(w, 1), own_run(w, 2, base=integrate(w, 1))]
    real = Real(w)
    answer = ran(live(w, real, endless), preflight(w))

    text = str(caught.value)
    assert text.startswith(
        f"milestone {m3} is blocked by milestone {m2}, whose branch {integrate(w, 2)} does not hold {integrate(w, 1)}, the"
        f" result of milestone {m1} it is blocked by"
    )
    assert (f"`unlit run --milestone {m2} --branch-prefix p{m2[:8]} --base-branch {integrate(w, 1)}`" in text) is True
    assert (ends, real.log, statuses_of(answer)) == (
        ["escalated", "done", "done", "done"], [("run", m3), ("end", m3)], {m3: "done"},
    )
    assert (built_on(w, 3, integrate(w, 1)), built_on(w, 3, integrate(w, 2))) == (True, True)


def test_a_blocker_two_steps_down_that_was_built_on_the_base_branch_is_told_by_the_milestone_that_lacks_it():
    w = a_board((1, ()), (2, (1,)), (3, (2,)), (4, (3,)))
    m1, m2, m4 = (milestone(w, n) for n in (1, 2, 4))
    ends = [own_run(w, 1), own_run(w, 2), own_run(w, 3, base=integrate(w, 2))]

    with pytest.raises(MilestoneBlockersError) as caught:
        preflight(w)
    marked(w, "Milestone 1", "merged")

    assert ends == ["done"] * 3
    assert (f"milestone {m4} " in str(caught.value), f"the result of milestone {m1}" in str(caught.value),
            f"`unlit run --milestone {m2} " in str(caught.value)) == (True, True, True)
    assert statuses_of(ran(live(w, Real(w), endless), preflight(w))) == {m4: "done"}


def test_a_blocker_that_holds_only_a_part_of_its_own_failed_blocker_is_no_base():
    seeds = [
        *a_milestone(1), CardSeed("Story 1b", parent="Milestone 1"), CardSeed("Story 1b subtask 1", parent="Story 1b"),
        *a_milestone(2, (1,)), *a_milestone(3, (2,)),
    ]
    w = wired(cards=seeds, plays={"resolve": [Garbles("not json")]}, uuids=SPREAD_UUIDS, initialized=True)
    m1 = milestone(w, 1)
    first = own_run(w, 1)
    w.agent.plays.clear()
    second = own_run(w, 2, base=integrate(w, 1))

    with pytest.raises(MilestoneBlockersError) as caught:
        preflight(w)

    assert (first, second) == ("escalated", "done")
    assert (built_branch(w, "Story 1b subtask 1") in str(caught.value), f"`unlit run --milestone {m1} " in str(caught.value)) == (
        True, True,
    )


def a_running_board_that_gets(w: Wired, change: Callable[[], object], running: int = 4) -> dict[str, Any]:
    """The answer of the board of `w`, whose `Milestone <running>` is held in its own run until `change` was made and the
    board was read again twice."""
    real = Real(w, gated=[milestone(w, running)])
    return ran(live(w, real, acting(real, change, nothing)), preflight(w))


@pytest.mark.parametrize("reopened", [False, True], ids=["added", "reopened"])
def test_a_milestone_that_joins_during_the_run_is_not_built_on_a_blocker_that_lacks_its_own_blockers_work(reopened):
    w = a_board((1, ()), (2, (1,)), (4, ()), *([(3, (2,))] if reopened else []))
    m2, m4 = milestone(w, 2), milestone(w, 4)
    ends = [own_run(w, 1), own_run(w, 2)]
    new = {"Milestone 3": w.ids["Milestone 3"]} if reopened else {}
    if reopened:
        marked(w, "Milestone 3", "canceled")

    answer = a_running_board_that_gets(
        w, (lambda: marked(w, "Milestone 3", "todo")) if reopened else (lambda: new.update(added(w, a_milestone(3, (2,))))),
    )

    m3 = new["Milestone 3"]
    with pytest.raises(MilestoneBlockersError) as caught:
        preflight(w)
    reason = f"MilestoneBlockersError: {caught.value}"
    assert f"milestone {m3} is blocked by milestone {m2}, whose branch {integrate(w, 2)} does not hold {integrate(w, 1)}" in reason
    assert (ends, statuses_of(answer), answer["entries"][m3], answer["changes"]) == (
        ["done", "done"], {m4: "done", m3: "blocked"}, blocked_for(m3, reason),
        [{"change": "set_aside", "milestone_id": m3, "detail": reason}],
    )


def test_a_milestone_that_joins_during_the_run_is_told_which_blocker_to_take_when_nothing_of_its_own_is_left():
    w = a_board((1, ()), (2, (1,)), (4, ()))
    m1 = milestone(w, 1)
    ends = [own_run(w, 1), own_run(w, 2, base=integrate(w, 1))]
    marked(w, "Story 2", "canceled")
    new: dict[str, str] = {}

    answer = a_running_board_that_gets(w, lambda: new.update(added(w, a_milestone(3, (2,)))))

    m3 = new["Milestone 3"]
    with pytest.raises(MilestoneBlockersError, match=f"block what waits for it by {m1} instead") as caught:
        preflight(w)
    assert (ends, answer["entries"][m3]) == (["done", "done"], blocked_for(m3, f"MilestoneBlockersError: {caught.value}"))


def test_the_warning_of_a_blocker_is_told_once_however_many_picks_its_dependent_waits():
    second = CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"])
    w = wired(cards=[*a_milestone(1), second, *a_milestone(4)], uuids=SPREAD_UUIDS, initialized=True)
    m4 = milestone(w, 4)
    ended = own_run(w, 1)
    marked(w, "Story 1 subtask 1", "canceled")
    new: dict[str, str] = {}

    def held_by_a_merged_one_that_still_runs() -> None:
        marked(w, "Milestone 4", "merged")
        new.update(added(w, a_milestone(2, (1, 4))))

    real = Real(w, gated=[m4])
    noting = Noting(w, real.log)
    answer = ran(live(w, real, acting(real, held_by_a_merged_one_that_still_runs, nothing), noting), preflight(w))

    m2 = new["Milestone 2"]
    waited = real.log[real.log.index(("run", m4)):real.log.index(("run", m2))].count(("reread", ""))
    warnings = [change["milestone_id"] for change in answer["changes"] if change["change"] == "warning"]
    assert (ended, statuses_of(answer), waited, warnings) == ("done", {m4: "done", m2: "done"}, 3, [m2])
