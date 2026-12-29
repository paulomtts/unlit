import asyncio
import contextlib
import os
import re
import sqlite3
import threading
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import timedelta
from functools import partial
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import HERE, NOW, REPO
from tests.modules.runs.application.services.milestone_program import (
    HANG_GUARD,
    PREFIX,
    Held,
    a_board,
    a_story,
    board_lock,
    board_lock_refused,
    branch,
    finished,
    run_id,
    two_stories,
    written,
)
from tests.modules.runs.application.wired import (
    CardSeed,
    Wired,
    a_lease_row,
    added,
    deleted,
    events,
    marked,
    moved,
    rechained,
    to_completion,
    unscripted,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.built_tree import missed_marks
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.refusal_text import refusal_text
from unlit.modules.runs.application.logic.replan_comments import compose_board_refused
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.board_milestone_service import BLOCKER_POLL_SECONDS, Pause
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.replan_service import BOARD_WAIT_POLLS, ReplanService, WatchFactory
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    DependencyCycleError,
    NotResumableError,
    RecordsRefusedError,
    StoryBlockedError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import MilestonePreflight, PlanRefused
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW

KNOWN = "on the board since the run started: "
Change = Callable[[Wired], Mapping[str, str]]
"""A change made to the board inside the held run, answering the id of each card it added by title."""
TOKEN = "the-replan-lease-token"
"""The lease token of the poster `poster_of` builds while no lease of the run is open."""
_POSTED: dict[tuple[Path, str], str] = {}
"""The token of the last poster `poster_of` built, by the store's folder and the run."""


@dataclass(frozen=True)
class Replanned:
    """What one replan of a held run answered, every card id by title once its change was made, and the store's events
    and the board's statuses right before and right after the replan."""

    answer: MilestonePreflight | PlanRefused | None
    ids: Mapping[str, str]
    before: tuple[object, ...]
    after: tuple[object, ...]


def fresh(w: Wired) -> MilestonePreflight:
    """The preflight of a fresh run of `M`."""
    return w.milestone_preflights().preflight(w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX)


def resume_of(w: Wired, pre: MilestonePreflight, accepted: CardNode | None = None) -> MilestonePreflight:
    """What `unlit resume` of the run of `pre` plans now, given the tree `accepted`."""
    return w.milestone_preflights().preflight(
        None, root=REPO, resume_run_id=pre.run_id, accepted=accepted, commands=["true"],
    )


def trail(w: Wired) -> tuple[object, ...]:
    """The store's events and each seeded card's status."""
    return (events(w), w.statuses())


def unchanged(_w: Wired) -> Mapping[str, str]:
    return {}


def with_a3(w: Wired) -> Mapping[str, str]:
    """A subtask `a3` added under `A`, blocked by `a2`."""
    return added(w, [CardSeed("a3", parent="A", blocked_by=["a2"])])


def open_token(w: Wired, run: str) -> str | None:
    """The token of the open lease of the run `run` in `w`'s store, `None` when none is open. Read over a plain
    connection, so a store stamped with another schema version, or locked for writing, is read too."""
    path = w.app.settings.data_dir / "runs.db"
    if not path.exists():
        return None
    with contextlib.closing(sqlite3.connect(path)) as connection:
        row = connection.execute("SELECT token FROM run_leases WHERE run_id = ?", (run,)).fetchone()
    return None if row is None else str(row[0])


def poster_of(w: Wired, pre: MilestonePreflight) -> RunCommentService:
    """A poster of the run of `pre` under the token of its open lease (`TOKEN` when none is open), over the program's
    outbox, board and clock, as `bootstrap/` builds the engine's poster. The token is remembered for `refused_body`."""
    token = open_token(w, pre.run_id) or TOKEN
    _POSTED[(w.app.settings.data_dir, pre.run_id)] = token
    ports = w.app.ports.runs
    return RunCommentService(
        CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock, pre.run_id, token,
    )


def replan_of(
    w: Wired, pre: MilestonePreflight, watch: PlanWatchService | None = None, *, accepted: CardNode | None = None,
    pause: Pause | None = None, stop: StopSignal | None = None, service: ReplanService | None = None,
    poster: RunCommentService | None = None, prepare: Callable[[MilestonePreflight], None] = lambda _new: None,
) -> MilestonePreflight | PlanRefused | None:
    """What one replan of the run of `pre` answers by `service` (`w.replans(pause)` when none is given) over `watch`
    (the service's `watch(pre)` when none is given), with the suite `true`, `stop` (a fresh `StopSignal` when none
    is given), `poster` (`poster_of(w, pre)` when none is given) and `prepare` (one that writes nothing when none is
    given)."""
    replans = w.replans(pause) if service is None else service
    watched = replans.watch(pre) if watch is None else watch
    return asyncio.run(
        replans.replan(
            pre, watched, StopSignal() if stop is None else stop, poster_of(w, pre) if poster is None else poster,
            accepted=accepted, prepare=prepare, waited=to_completion, commands=["true"], allow_no_verification=False,
        ),
    )


def replanned(
    w: Wired, pre: MilestonePreflight, change: Change = unchanged, *, accepted: CardNode | None = None,
    watch: PlanWatchService | None = None, pause: Pause | None = None,
) -> Replanned:
    """One replan of the run of `pre` while the run is held by the recorded stage, made after `change`, pausing with
    `pause` (`unscripted(w)` when none is given)."""
    with w.engine().recorded(pre):
        ids = {**w.ids, **change(w)}
        before = trail(w)
        answer = replan_of(w, pre, watch, accepted=accepted, pause=pause)
        return Replanned(answer, ids, before, trail(w))


class Pauses:
    """A scripted pause that never sleeps: each `seconds` it is handed is added to `seconds`, then the n-th pause, from
    1, calls the step `steps` holds for n, when there is one."""

    def __init__(self, steps: Mapping[int, Callable[[], object]] | None = None) -> None:
        self.steps = dict(steps or {})
        self.seconds: list[float] = []

    async def __call__(self, seconds: float) -> None:
        self.seconds.append(seconds)
        step = self.steps.get(len(self.seconds))
        if step is not None:
            step()


def with_unchained_a3(w: Wired) -> Mapping[str, str]:
    """A subtask `a3` added under `A` with no blocker, so `A` is not one chain and the resume preflight refuses it."""
    return added(w, [CardSeed("a3", parent="A")])


def refusal(w: Wired, pre: MilestonePreflight) -> str:
    """The text `CardShapeError: <message>` of the refusal the resume preflight of the run of `pre` makes now."""
    with pytest.raises(CardShapeError) as direct:
        resume_of(w, pre)
    return f"CardShapeError: {direct.value}"


def raising_at(error: Exception, *numbers: int) -> Callable[[int], None]:
    """A `read` for `reading` that raises `error` at each read whose number, from 1, is in `numbers`."""

    def read(number: int) -> None:
        if number in numbers:
            raise error

    return read


def reading(
    w: Wired, monkeypatch: pytest.MonkeyPatch, pause: Pause, read: Callable[[int], None] = lambda _number: None,
) -> tuple[ReplanService, list[int]]:
    """A replan as `w.replans(pause)` builds it, whose preflight first adds the number of that read, from 1, to the list
    answered and calls `read` with it, then makes the real preflight."""
    preflights = w.milestone_preflights()
    real = preflights.preflight
    reads: list[int] = []

    def counted(*args: Any, **kwargs: Any) -> MilestonePreflight:
        reads.append(len(reads) + 1)
        read(reads[-1])
        return real(*args, **kwargs)

    monkeypatch.setattr(preflights, "preflight", counted)
    ports = w.app.ports.runs
    return ReplanService(preflights, ports.board, ports.records, pause, PlanWatchService, w.fakes.clock), reads


def keeping(handed: list[list[str]]) -> WatchFactory:
    """A `WatchFactory` that builds the real watch and adds each `built` it is handed to `handed`."""

    def watches(board: RunsBoard, root: Path, milestone: CardNode, built: Collection[str]) -> PlanWatchService:
        handed.append(list(built))
        return PlanWatchService(board, root, milestone, built)

    return watches


def subtask_ids(pre: MilestonePreflight, story_id: str) -> list[str]:
    [story] = [each for each in pre.plan.stories if each.id == story_id]
    return [subtask.id for subtask in story.subtasks]


def planned_ids(pre: MilestonePreflight) -> list[str]:
    """The id of each story of `pre`'s levels."""
    return [planned.story.id for level in pre.levels for planned in level]


def remaining_ids(pre: MilestonePreflight) -> list[str]:
    return [subtask.id for story in pre.plan.stories for subtask in remaining_subtasks(story)]


def replan_notices(w: Wired) -> list[tuple[str, dict[str, Any]]]:
    """Each `board_replan` warning the store holds, of every run, oldest first, as `(run_id, payload)`."""
    warnings = [run for run, kind in events(w) if kind == "warning"]
    return [
        (run, payload) for run, payload in zip(warnings, written(w, "warning"), strict=True)
        if payload.get("code") == "board_replan"
    ]


def noticed(w: Wired, pre: MilestonePreflight, change: Change) -> tuple[Replanned, list[tuple[str, str]]]:
    """One replan of the run of `pre` after `change`, as `replanned` makes it, with the events the replan added to the
    store, `(run_id, kind)` oldest first; it asserts that the replan queued no comment."""
    outbox = w.app.ports.runs.outbox
    seen: list[tuple[list[tuple[str, str]], Sequence[object]]] = []

    def changed(w: Wired) -> Mapping[str, str]:
        ids = change(w)
        seen.append((events(w), outbox.pending_comments(None, None)))
        return ids

    result = replanned(w, pre, changed)
    [(before, queued)] = seen
    assert outbox.pending_comments(None, None) == queued
    return result, events(w)[len(before):]


def four_changes(w: Wired) -> Mapping[str, str]:
    """`d0`, `done`, then `n1` added under `B`, `d0`'s branch cut; `a2` canceled; `b1` moved under `A`, blocked by `a1`."""
    ids = added(w, [CardSeed("d0", parent="B", status="done"), CardSeed("n1", parent="B", blocked_by=["d0"])])
    finished(replace(w, ids={**w.ids, **ids}), "d0")
    marked(w, "a2", "canceled")
    moved(w, "b1", "A")
    rechained(w, "b1", "a1")
    return ids


def swapped(w: Wired) -> Mapping[str, str]:
    """`a2` before `a1` in `A`: `a2` blocked by nothing, `a1` blocked by `a2`."""
    rechained(w, "a2")
    rechained(w, "a1", "a2")
    return {}


def an_interrupted_run_that_built_a1(w: Wired) -> None:
    """The run `run_id(w)` of `M`, recorded `escalated` with the row of `a1` `done` on `a1`'s branch, held by nobody."""
    run = Run(
        id=run_id(w), workflow=MILESTONE_WORKFLOW, repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
        status="escalated", started_at=NOW, config=RunConfig(max_concurrent_stories=1), milestone_id=w.ids["M"],
    )
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)
        records.record_story(StoryRun(card_id=w.ids["A"], title="A", level=0, status="started"))
        records.record_subtask(
            w.ids["A"], SubtaskRun(card_id=w.ids["a1"], branch=branch(w, "a1"), base_branch="main", status="done"),
        )


def test_a_settled_board_answers_the_very_preflight_and_records_nothing():
    w = two_stories()
    pre = fresh(w)

    result = replanned(w, pre)

    assert (result.answer is pre, result.after) == (True, result.before)


def test_a_card_added_gives_a_plan_that_holds_it_and_keeps_the_runs_own_record():
    w = two_stories()
    pre = fresh(w)

    result = replanned(w, pre, with_a3)

    answer, ids = result.answer, result.ids
    assert (subtask_ids(answer, ids["A"]), card_claim(ids["a3"]) in answer.keys) == (
        [ids["a1"], ids["a2"], ids["a3"]], True,
    )
    assert (
        answer.root, answer.run_id, answer.run_record, answer.max_concurrent, answer.base_branch, answer.branch_prefix,
    ) == (pre.root, pre.run_id, pre.run_record, pre.max_concurrent, pre.base_branch, pre.branch_prefix)
    assert result.after == ([*result.before[0], (run_id(w), "warning")], result.before[1])


def test_the_new_plan_is_never_marked_resumed_for_a_fresh_run():
    w = two_stories()
    pre = fresh(w)

    answer = replanned(w, pre, with_a3).answer

    assert (answer is pre, pre.resumed, answer.resumed) == (False, None, None)


def test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan():
    w = two_stories()
    marked(w, "a1", "in_progress")
    an_interrupted_run_that_built_a1(w)
    pre = w.milestone_preflights().preflight(None, root=REPO, resume_run_id=run_id(w))
    handed: list[list[str]] = []
    watch = ReplanService(
        w.milestone_preflights(), w.app.ports.runs.board, w.app.ports.runs.records, unscripted(w), keeping(handed),
        w.fakes.clock,
    ).watch(pre)

    result = replanned(w, pre, watch=watch)

    assert missed_marks(pre.milestone_card, pre.plan) == [(w.ids["A"], [w.ids["a1"]])]
    assert (result.answer is pre, handed, w.statuses()["a1"], result.after) == (
        True, [[w.ids["a1"]]], "done", result.before,
    )


def test_a_replan_reads_the_board_off_the_loop(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    board = w.app.ports.runs.board
    hold = Held(lambda *_: True)
    service = w.replans()
    watch = service.watch(pre)

    async def other() -> str:
        return "ran"

    async def both() -> tuple[bool, str, MilestonePreflight]:
        replan = asyncio.create_task(
            service.replan(
                pre, watch, StopSignal(), poster_of(w, pre), accepted=None, waited=to_completion, commands=["true"],
                prepare=lambda _new: None, allow_no_verification=False,
            ),
        )
        entered = await asyncio.to_thread(hold.entered.wait, HANG_GUARD)
        ran = await asyncio.create_task(other())
        hold.go.set()
        return entered, ran, await replan

    with w.engine().recorded(pre):
        monkeypatch.setattr(board, "tree", hold.before(board.tree))
        entered, ran, answer = asyncio.run(both())

    assert (entered, ran, answer is pre, hold.released) == (True, "ran", True, [True])


def with_b3(w: Wired) -> Mapping[str, str]:
    """A subtask `b3` added under `B`, blocked by `b2`."""
    return added(w, [CardSeed("b3", parent="B", blocked_by=["b2"])])


def an_open_card_before_a_finished_one() -> Wired:
    """`a_board` of `A` (`a1`, then `a2`) and `B` (`b1`, then `b2`, `done`): `b1` is open before the finished `b2`."""
    return a_board(a_story("A", "a1", "a2"), a_story("B", "b1", "b2", done=["b2"]))


def test_the_watch_measures_from_the_new_board_afterwards():
    w = two_stories()
    pre = fresh(w)
    watch = w.replans().watch(pre)
    asked: list[tuple[bool, bool]] = []

    def drifted_at_a_pick(w: Wired) -> Mapping[str, str]:
        taken = watch.pick(w.ids["a1"])
        ids = with_a3(w)
        asked.append((taken, watch.pick(w.ids["a2"])))
        return ids

    result = replanned(w, pre, drifted_at_a_pick, watch=watch)
    settled = (watch.asked, watch.pick(None))
    added(w, [CardSeed("b2", parent="B", blocked_by=["b1"])])

    assert (asked, result.answer is pre, settled, watch.pick(None)) == ([(True, False)], False, (False, True), False)


def test_the_tree_of_the_start_reaches_the_preflight():
    w = two_stories()
    marked(w, "B", "done")
    pre = fresh(w)

    with w.engine().recorded(pre):
        with_a3(w)
        watch = w.replans().watch(pre)
        kept = replan_of(w, pre, watch, accepted=pre.milestone_card)
        settled = watch.pick(None)
        reopened = replan_of(w, pre, accepted=None)

    b, b1 = w.ids["B"], w.ids["b1"]
    assert (b in planned_ids(pre), b in planned_ids(kept), b1 in remaining_ids(kept), settled) == (
        False, False, False, True,
    )
    assert (b in planned_ids(reopened), b1 in remaining_ids(reopened)) == (True, True)


def test_the_warnings_of_the_new_plan_reach_the_answer():
    w = an_open_card_before_a_finished_one()
    pre = fresh(w)

    answer = replanned(w, pre, with_a3, accepted=pre.milestone_card).answer

    known = resume_of(w, pre, accepted=pre.milestone_card).warnings
    assert (pre.warnings, answer.warnings) == ((), known)
    assert known and all(text.startswith(KNOWN) for text in known)


def test_a_refused_replan_answers_refused_and_the_watch_still_asks():
    w = an_open_card_before_a_finished_one()
    pre = fresh(w)
    watch = w.replans().watch(pre)
    pauses = Pauses()

    answer = replanned(w, pre, with_b3, accepted=pre.milestone_card, watch=watch, pause=pauses).answer

    with pytest.raises(CardShapeError) as direct:
        resume_of(w, pre, accepted=pre.milestone_card)
    assert isinstance(answer, PlanRefused)
    assert (answer, answer.detail.startswith("CardShapeError: stack: "), watch.asked, pauses.seconds) == (
        PlanRefused(f"CardShapeError: {direct.value}"), True, True, [60.0] * 29,
    )


def test_a_replan_makes_the_preflight_off_the_loop(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    preflights = w.milestone_preflights()
    hold = Held(lambda *_: True)
    service = ReplanService(
        preflights, w.app.ports.runs.board, w.app.ports.runs.records, unscripted(w), PlanWatchService, w.fakes.clock,
    )
    watch = service.watch(pre)

    async def other() -> str:
        return "ran"

    async def both() -> tuple[bool, str, MilestonePreflight]:
        replan = asyncio.create_task(
            service.replan(
                pre, watch, StopSignal(), poster_of(w, pre), accepted=None, waited=to_completion, commands=["true"],
                prepare=lambda _new: None, allow_no_verification=False,
            ),
        )
        entered = await asyncio.to_thread(hold.entered.wait, HANG_GUARD)
        ran = await asyncio.create_task(other())
        hold.go.set()
        return entered, ran, await replan

    with w.engine().recorded(pre):
        ids = with_a3(w)
        monkeypatch.setattr(preflights, "preflight", hold.before(preflights.preflight))
        entered, ran, answer = asyncio.run(both())

    assert (entered, ran, ids["a3"] in remaining_ids(answer), hold.released) == (True, "ran", True, [True])


def test_a_replan_is_one_notice_that_names_only_cards_the_new_plan_will_build():
    w = two_stories()
    pre = fresh(w)

    result, new = noticed(w, pre, four_changes)

    ids = result.ids
    [(run, notice)] = replan_notices(w)
    assert (new, run, sorted(notice), notice["code"], notice["added"], notice["removed"]) == (
        [(run_id(w), "warning")], run_id(w), ["added", "code", "removed", "text"], "board_replan", [ids["n1"]],
        [ids["a2"]],
    )
    assert isinstance(notice["text"], str) and notice["text"]


def test_a_change_that_moves_no_card_still_gives_one_notice_with_two_empty_lists():
    w = two_stories()
    pre = fresh(w)

    result, new = noticed(w, pre, swapped)

    [(run, notice)] = replan_notices(w)
    assert (result.answer is pre, new, run, notice["code"], notice["added"], notice["removed"]) == (
        False, [(run_id(w), "warning")], run_id(w), "board_replan", [], [],
    )


def test_a_notice_the_records_refuse_propagates_and_the_watch_still_asks(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    records = w.app.ports.runs.records
    watch = w.replans().watch(pre)

    def refused(*_: object, **__: object) -> None:
        raise ValueError("refused")

    with w.engine().recorded(pre):
        with_a3(w)
        monkeypatch.setattr(records, "record_notice", refused)
        with pytest.raises(ValueError, match="refused"):
            replan_of(w, pre, watch)

    assert (watch.asked, replan_notices(w)) == (True, [])


def test_a_refused_replan_writes_no_notice():
    w = an_open_card_before_a_finished_one()
    pre = fresh(w)

    answer = replanned(w, pre, with_b3, accepted=pre.milestone_card, pause=Pauses()).answer

    assert (isinstance(answer, PlanRefused), replan_notices(w)) == (True, [])


def test_a_cancellation_during_the_notice_is_held_until_the_notice_is_written(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    records = w.app.ports.runs.records
    hold = Held(lambda *args: args[1].get("code") == "board_replan")
    service = w.replans()
    watch = service.watch(pre)

    async def cancelled() -> tuple[bool, bool, bool]:
        replan = asyncio.create_task(
            service.replan(
                pre, watch, StopSignal(), poster_of(w, pre), accepted=None, waited=to_completion, commands=["true"],
                prepare=lambda _new: None, allow_no_verification=False,
            ),
        )
        entered = await asyncio.to_thread(hold.entered.wait, HANG_GUARD)
        replan.cancel()
        for _ in range(5):
            await asyncio.sleep(0)
        held = replan.done()
        hold.go.set()
        try:
            await replan
        except asyncio.CancelledError:
            return entered, held, True
        return entered, held, False

    with w.engine().recorded(pre):
        with_a3(w)
        monkeypatch.setattr(records, "record_notice", hold.before(records.record_notice))
        entered, held, ended_cancelled = asyncio.run(cancelled())

    notices = [run for run, _payload in replan_notices(w)]
    assert (entered, held, ended_cancelled, hold.released, notices, watch.asked) == (
        True, False, True, [True], [run_id(w)], True,
    )


def test_a_stop_requested_before_the_replan_reads_nothing(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    stop = StopSignal()
    stop.request("cancel")
    pauses = Pauses()
    service, reads = reading(w, monkeypatch, pauses)

    with w.engine().recorded(pre):
        with_a3(w)
        watch = service.watch(pre)
        before = trail(w)
        answer = replan_of(w, pre, watch, service=service, stop=stop)
        after = trail(w)

    assert (answer, pauses.seconds, reads, watch.asked, after) == (None, [], [], False, before)


def test_an_unexpected_error_propagates(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()
    service, reads = reading(w, monkeypatch, pauses, raising_at(RuntimeError("boom"), 1))

    with w.engine().recorded(pre):
        with_a3(w)
        with pytest.raises(RuntimeError, match="boom"):
            replan_of(w, pre, service=service)

    assert (reads, pauses.seconds) == ([1], [])


def test_a_cancellation_during_the_pause_propagates():
    w = two_stories()
    pre = fresh(w)

    async def cancelled(_seconds: float) -> None:
        raise asyncio.CancelledError

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        with pytest.raises(asyncio.CancelledError):
            replan_of(w, pre, pause=cancelled)


def test_each_refusal_of_the_board_is_waited_for(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()
    errors = [
        CensusOrderError("siblings in a cycle"), DependencyCycleError("stories in a cycle"),
        CardShapeError("card shape: not one chain"), StoryBlockedError("s1", "S", [("x1", "X")]),
        ClaimedError(ClaimHolder("card:c1", "other-run", 1, "host", NOW), NOW), NotResumableError("nothing to resume"),
    ]

    def refused(number: int) -> None:
        if number <= len(errors):
            raise errors[number - 1]

    service, reads = reading(w, monkeypatch, pauses, refused)

    with w.engine().recorded(pre):
        ids = with_a3(w)
        answer = replan_of(w, pre, service=service)

    assert isinstance(answer, MilestonePreflight)
    assert (len(reads), pauses.seconds, ids["a3"] in remaining_ids(answer)) == (7, [60.0] * 6, True)


def test_a_wait_the_test_did_not_script_fails_it():
    w = two_stories()
    pre = fresh(w)

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        expected = re.escape("the last board_change_refused notice says 'CardShapeError: ")
        with pytest.raises(AssertionError, match=expected):
            replan_of(w, pre)


def test_an_unsound_board_is_read_again_after_each_pause_until_it_is_sound():
    w = two_stories()
    pre = fresh(w)

    with w.engine().recorded(pre):
        ids = with_unchained_a3(w)
        pauses = Pauses({2: lambda: rechained(replace(w, ids={**w.ids, **ids}), "a3", "a2")})
        answer = replan_of(w, pre, pause=pauses)

    assert isinstance(answer, MilestonePreflight)
    assert (pauses.seconds, subtask_ids(answer, w.ids["A"]), len(replan_notices(w))) == (
        [60.0, 60.0], [w.ids["a1"], w.ids["a2"], ids["a3"]], 1,
    )


def test_a_board_never_fixed_answers_refused_after_thirty_reads():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        text = refusal(w, pre)
        answer = replan_of(w, pre, pause=pauses)
        waited = list(pauses.seconds)
        again = replan_of(w, pre, pause=pauses)

    assert (answer, waited, text.startswith("CardShapeError: card shape: ")) == (
        PlanRefused(text), [60.0] * 29, True,
    )
    assert (again, len(pauses.seconds)) == (PlanRefused(text), 58)


def test_a_refusal_that_changed_is_counted_from_one_again():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses({10: lambda: added(w, [CardSeed("a4", parent="A")])})

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        first = refusal(w, pre)
        answer = replan_of(w, pre, pause=pauses)
        second = refusal(w, pre)

    assert (answer, len(pauses.seconds), set(pauses.seconds), first != second) == (
        PlanRefused(second), 39, {60.0}, True,
    )


def test_refusals_that_keep_changing_end_at_the_limit(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()
    cycle = DependencyCycleError("a cycle the test made")
    service, reads = reading(w, monkeypatch, pauses, raising_at(cycle, *range(2, 241, 2)))

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        answer = replan_of(w, pre, service=service)

    assert (answer, len(reads), len(pauses.seconds), set(pauses.seconds)) == (
        PlanRefused("DependencyCycleError: a cycle the test made"), 240, 239, {60.0},
    )


def test_a_stop_requested_during_the_wait_ends_it_with_no_plan(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    stop = StopSignal()
    pauses = Pauses({1: lambda: stop.request("pause")})
    service, reads = reading(w, monkeypatch, pauses)

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        answer = replan_of(w, pre, service=service, stop=stop)

    assert (answer, pauses.seconds, reads) == (None, [60.0], [1])


def refusal_notices(w: Wired) -> list[dict[str, Any]]:
    """The payload of each `board_change_refused` warning the store holds, of every run, oldest first."""
    return [payload for payload in written(w, "warning") if payload.get("code") == "board_change_refused"]


def refused_comments(w: Wired) -> list[str]:
    """The body of each comment on `M` that holds `unlit · board refused`, oldest first."""
    return [body for body in w.posts()["M"] if "unlit · board refused" in body]


def refused_body(w: Wired, pre: MilestonePreflight, detail: str) -> str:
    """The body of the milestone card's comment of the refusal `detail` in the run of `pre`, under the token of the last
    poster `poster_of` built for that run (`TOKEN` when it built none)."""
    return compose_board_refused(
        run_id=pre.run_id, token=_POSTED.get((w.app.settings.data_dir, pre.run_id), TOKEN), milestone_id=w.ids["M"],
        detail=detail, polls=BOARD_WAIT_POLLS, seconds=BLOCKER_POLL_SECONDS,
    ).body


def test_the_reason_is_recorded_and_commented_once_per_distinct_refusal():
    w = two_stories()
    pre = fresh(w)
    seen: dict[str, str] = {}

    with w.engine().recorded(pre):
        ids = dict(with_unchained_a3(w))
        first = refusal(w, pre)

        def grown() -> Wired:
            return replace(w, ids={**w.ids, **ids})

        def add_a4() -> None:
            ids.update(added(grown(), [CardSeed("a4", parent="A")]))

        def delete_a4() -> None:
            seen["second"] = refusal(w, pre)
            deleted(grown(), "a4")
            assert refusal(w, pre) == first

        pauses = Pauses({3: add_a4, 4: delete_a4, 6: lambda: rechained(grown(), "a3", "a2")})
        answer = replan_of(w, pre, pause=pauses)

    second = seen["second"]
    notices = refusal_notices(w)
    assert isinstance(answer, MilestonePreflight)
    assert (first != second, [notice["text"] for notice in notices], [sorted(notice) for notice in notices]) == (
        True, [first, second], [["code", "text"], ["code", "text"]],
    )
    assert refused_comments(w) == [refused_body(w, pre, first), refused_body(w, pre, second)]
    assert pauses.seconds == [60.0] * 6


def test_a_refusal_the_store_could_not_take_is_told_at_the_next_read():
    w = two_stories()
    pre = fresh(w)
    outbox = w.app.ports.runs.outbox
    snapshots: list[tuple[object, ...]] = []

    with w.engine().recorded(pre):
        ids = with_unchained_a3(w)
        text = refusal(w, pre)
        lock = sqlite3.connect(w.app.settings.data_dir / "runs.db", isolation_level=None)
        lock.execute("BEGIN IMMEDIATE")

        def released() -> None:
            snapshots.append((refusal_notices(w), refused_comments(w), outbox.pending_comments(None, None)))
            lock.execute("ROLLBACK")
            lock.close()

        pauses = Pauses({1: released, 2: lambda: rechained(replace(w, ids={**w.ids, **ids}), "a3", "a2")})
        try:
            answer = replan_of(w, pre, pause=pauses)
        finally:
            lock.close()

    [notice] = refusal_notices(w)
    assert snapshots == [([], [], [])]
    assert (notice, refused_comments(w), isinstance(answer, MilestonePreflight), pauses.seconds) == (
        {"code": "board_change_refused", "text": text}, [refused_body(w, pre, text)], True, [60.0, 60.0],
    )


def test_an_error_of_the_comment_other_than_a_store_refusal_ends_the_wait(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    poster = poster_of(w, pre)
    pauses = Pauses()

    def broken(*_: object) -> list[str]:
        raise RuntimeError("boom")

    monkeypatch.setattr(poster, "post", broken)

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        text = refusal(w, pre)
        with pytest.raises(RuntimeError, match="boom"):
            replan_of(w, pre, pause=pauses, poster=poster)

    assert ([notice["text"] for notice in refusal_notices(w)], pauses.seconds) == ([text], [])


def told(w: Wired) -> list[str]:
    """The `text` of each `board_change_refused` warning the store holds, of every run, oldest first."""
    return [notice["text"] for notice in refusal_notices(w)]


def relinked(w: Wired, ref: Path, at: Path) -> None:
    """Point the board's project whose root is `ref` at the folder `at`, through the program's own `init --relink`."""
    with contextlib.chdir(at):
        result = CliRunner().invoke(w.app.cli, ["init", "--relink", str(ref)], obj=w.app)
    assert result.exit_code == 0, result.output


@contextlib.contextmanager
def unregistered(w: Wired, elsewhere: Path) -> Iterator[Callable[[], None]]:
    """While the block runs, the board's project of `REPO` has its root at `elsewhere`, a new folder, so no project is
    registered at or above `REPO`. It answers the call that puts the root back at `REPO`. That call relinks once at
    most, and it is made at the latest when the block ends, on an error too."""
    elsewhere.mkdir()
    relinked(w, REPO, elsewhere)
    back: list[bool] = []

    def relink_back() -> None:
        if not back:
            relinked(w, elsewhere, REPO)
            back.append(True)

    try:
        yield relink_back
    finally:
        relink_back()


def a_done_card_before_b1(w: Wired) -> Wired:
    """`w` with `d0`, `done`, added under `B` and made the only blocker of `b1`; `d0`'s branch is not cut. Answers `w`
    with `d0` among its ids."""
    ids = added(w, [CardSeed("d0", parent="B", status="done")])
    grown = replace(w, ids={**w.ids, **ids})
    rechained(grown, "b1", "d0")
    return grown


def stamped(w: Wired, version: int) -> int:
    """Stamp `w`'s run store with the schema version `version`, answering the version it held before."""
    with contextlib.closing(sqlite3.connect(w.app.settings.data_dir / "runs.db")) as connection:
        held = connection.execute("PRAGMA user_version").fetchone()[0]
        connection.execute(f"PRAGMA user_version = {int(version)}")
    return held


def test_a_board_that_cannot_be_read_at_the_last_pick_is_a_refused_read(tmp_path: Path):
    w = two_stories()
    pre = fresh(w)

    with w.engine().recorded(pre), unregistered(w, tmp_path / "elsewhere") as relink_back:
        with pytest.raises(BoardError) as direct:
            w.app.ports.runs.board.tree(w.ids["M"], repo_dir=REPO)
        pauses = Pauses({1: relink_back})
        answer = replan_of(w, pre, pause=pauses)

    text = f"BoardError: {direct.value}"
    assert (answer is pre, replan_notices(w), told(w), pauses.seconds) == (True, [], [text], [60.0])
    assert text == f"BoardError: no registered project at or above {REPO}; run `unlit init` there"


def test_a_refused_pick_reads_a_changed_board_the_next_time(tmp_path: Path):
    w = two_stories()
    pre = fresh(w)
    grown: dict[str, str] = {}

    with w.engine().recorded(pre), unregistered(w, tmp_path / "elsewhere") as relink_back:

        def back_and_grown() -> None:
            relink_back()
            grown.update(with_a3(w))

        answer = replan_of(w, pre, pause=Pauses({1: back_and_grown}))

    assert isinstance(answer, MilestonePreflight)
    assert (subtask_ids(answer, w.ids["A"]), len(replan_notices(w))) == ([w.ids["a1"], w.ids["a2"], grown["a3"]], 1)


def test_a_git_error_of_the_link_check_is_a_refused_read():
    w = two_stories()
    pre = fresh(w)
    config = REPO / ".git" / "config"

    with w.engine().recorded(pre):
        w = a_done_card_before_b1(w)
        finished(w, "d0")
        kept = config.read_bytes()
        pauses = Pauses({1: lambda: config.write_bytes(kept)})
        config.write_text("[broken\n", encoding="utf-8")
        try:
            with pytest.raises(WorkflowStepError) as direct:
                resume_of(w, pre)
            answer = replan_of(w, pre, pause=pauses)
        finally:
            config.write_bytes(kept)

    text = f"WorkflowStepError: {direct.value}"
    assert isinstance(answer, MilestonePreflight)
    assert (told(w), pauses.seconds, config.read_bytes() == kept) == ([text], [60.0], True)
    assert ("bad config line 1" in text, "'rev-parse'" in text, branch(w, "d0") in text, "exit_code=128" in text) == (
        True, True, True, True,
    )


def test_a_busy_store_is_a_refused_read():
    w = two_stories()
    pre = fresh(w)

    with w.engine().recorded(pre):
        ids = with_a3(w)
        old = stamped(w, 1000)
        pauses = Pauses({1: lambda: stamped(w, old)})
        try:
            with pytest.raises(RecordsRefusedError) as direct:
                resume_of(w, pre)
            answer = replan_of(w, pre, pause=pauses)
        finally:
            restored = stamped(w, old)

    text = f"RecordsRefusedError: {direct.value}"
    assert isinstance(answer, MilestonePreflight)
    assert (subtask_ids(answer, w.ids["A"]), len(replan_notices(w)), pauses.seconds) == (
        [w.ids["a1"], w.ids["a2"], ids["a3"]], 1, [60.0],
    )
    assert (direct.value.kind, text.startswith("RecordsRefusedError: StoreSchemaError: "), restored) == (
        "StoreSchemaError", True, old,
    )


def test_built_work_that_moved_is_refused_naming_the_card():
    w = two_stories()
    marked(w, "a1", "in_progress")
    an_interrupted_run_that_built_a1(w)
    pre = w.milestone_preflights().preflight(None, root=REPO, resume_run_id=run_id(w))

    def put_back() -> None:
        moved(w, "a1", "A")
        rechained(w, "a1")
        rechained(w, "a2", "a1")

    with w.engine().recorded(pre):
        ids = with_a3(w)
        moved(w, "a1", "B")
        rechained(w, "a1", "b1")
        rechained(w, "a2")
        text = refusal(w, pre)
        pauses = Pauses({1: put_back})
        answer = replan_of(w, pre, pause=pauses)

    assert isinstance(answer, MilestonePreflight)
    assert (text.startswith("CardShapeError: built work: "), w.ids["a1"] in text, told(w), pauses.seconds) == (
        True, True, [text], [60.0],
    )
    assert (refused_comments(w), subtask_ids(answer, w.ids["A"])) == (
        [refused_body(w, pre, text)], [w.ids["a1"], w.ids["a2"], ids["a3"]],
    )


def test_a_done_card_that_is_no_link_is_refused_naming_its_branch():
    w = two_stories()
    pre = fresh(w)

    with w.engine().recorded(pre):
        grown = a_done_card_before_b1(w)
        text = refusal(w, pre)
        pauses = Pauses({1: lambda: finished(grown, "d0")})
        answer = replan_of(w, pre, pause=pauses)

    d0 = grown.ids["d0"]
    assert isinstance(answer, MilestonePreflight)
    assert text == (
        f"CardShapeError: stack: card {d0} is done, this run did not build it, and its branch {branch(grown, 'd0')} "
        "does not exist; cancel the card to leave it out of the stack"
    )
    assert (told(w), refused_comments(w), pauses.seconds, subtask_ids(answer, w.ids["B"])) == (
        [text], [refused_body(w, pre, text)], [60.0], [d0, w.ids["b1"]],
    )


OTHER = "the-other-run"
"""A run other than the held one, whose live lease holds `a1` in the held-card tests."""
AGES = (3, 11, 19, 27)
"""Heartbeat ages, in seconds, each under `LEASE_STALE_SECONDS`, that `aged` cycles through."""


def held_by_other(w: Wired, age: float) -> None:
    """`OTHER`'s lease, of this process on `HERE`, beating `age` seconds before the time `w`'s clock reads, and beside
    it `OTHER`'s claim of `a1`, claimed at that time, written straight into the store."""
    claimed_by_other(w, card_claim(w.ids["a1"]), age)


def claimed_by_other(w: Wired, key: str, age: float) -> None:
    """`OTHER`'s lease, of this process on `HERE`, beating `age` seconds before the time `w`'s clock reads, and beside
    it `OTHER`'s claim of `key`, claimed at that time, written straight into the store."""
    now = w.fakes.clock.now()
    a_lease_row(w, LeaseHolder(OTHER, os.getpid(), HERE, now - timedelta(seconds=age)))
    with w.app.run_store.connect() as connection:
        connection.execute(
            "INSERT OR REPLACE INTO run_claims (project_id, key, run_id, token, claimed_at)"
            " SELECT project_id, ?, run_id, token, ? FROM run_leases WHERE run_id = ?",
            (key, now.isoformat(), OTHER),
        )
        connection.commit()


def freed(w: Wired) -> None:
    """`OTHER`'s claims and lease deleted straight from the store."""
    with w.app.run_store.connect() as connection:
        connection.execute("DELETE FROM run_claims WHERE run_id = ?", (OTHER,))
        connection.execute("DELETE FROM run_leases WHERE run_id = ?", (OTHER,))
        connection.commit()


def aged(w: Wired, number: int) -> None:
    """The step of the `number`-th pause: `w`'s clock moves 60 s on and `OTHER`'s hold is written again, its heartbeat
    the `number`-th age of `AGES`, cycling, before the new time."""
    w.fakes.clock.advance(60)
    held_by_other(w, AGES[number % len(AGES)])


def held_text(w: Wired) -> str:
    """The refusal text of `a1` held by `OTHER`."""
    return f"ClaimedError: card {w.ids['a1']} is being driven by run {OTHER}; wait for it, or `unlit pause {OTHER}`"


def blocked_from_outside(w: Wired) -> Wired:
    """`w` with `X`, an open card outside `M` that no run claims, added and made the only blocker of the story `B`.
    Answers `w` with `X` among its ids."""
    grown = replace(w, ids={**w.ids, **added(w, [CardSeed("X")])})
    rechained(grown, "B", "X")
    return grown


def test_a_held_card_whose_holders_heartbeat_age_changes_is_one_refusal():
    w = two_stories()
    pre = fresh(w)

    with w.engine().recorded(pre):
        with_a3(w)
        held_by_other(w, 12)
        with pytest.raises(ClaimedError) as young:
            resume_of(w, pre)
        held_by_other(w, 27)
        with pytest.raises(ClaimedError) as old:
            resume_of(w, pre)
        pauses = Pauses({number: partial(aged, w, number) for number in range(1, BOARD_WAIT_POLLS)})
        answer = replan_of(w, pre, pause=pauses)

    text = held_text(w)
    assert (str(young.value) != str(old.value), refusal_text(young.value), refusal_text(old.value)) == (
        True, text, text,
    )
    assert (answer, pauses.seconds) == (PlanRefused(text), [60.0] * 29)
    assert (refusal_notices(w), refused_comments(w)) == (
        [{"code": "board_change_refused", "text": text}], [refused_body(w, pre, text)],
    )


def test_a_held_card_never_freed_answers_refused_after_thirty_reads_naming_the_card_and_the_run():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()

    with w.engine().recorded(pre):
        with_a3(w)
        held_by_other(w, 12)
        with pytest.raises(ClaimedError) as direct:
            resume_of(w, pre)
        answer = replan_of(w, pre, pause=pauses)

    text = refusal_text(direct.value)
    assert (answer, w.ids["a1"] in text, OTHER in text, pauses.seconds, replan_notices(w)) == (
        PlanRefused(text), True, True, [60.0] * 29, [],
    )


def test_a_story_blocked_from_outside_by_a_card_nobody_runs_answers_refused_after_thirty_reads():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()

    with w.engine().recorded(pre):
        grown = blocked_from_outside(w)
        with pytest.raises(StoryBlockedError) as direct:
            resume_of(grown, pre)
        answer = replan_of(grown, pre, pause=pauses)

    text = refusal_text(direct.value)
    assert (answer, pauses.seconds) == (PlanRefused(text), [60.0] * 29)
    assert (text.startswith("StoryBlockedError: "), grown.ids["B"] in text, grown.ids["X"] in text) == (
        True, True, True,
    )
    assert (told(w), refused_comments(w)) == ([text], [refused_body(w, pre, text)])


def claims(w: Wired) -> dict[str, tuple[str, str, str]]:
    """Each `run_claims` row of `w`'s store, of every run, as `key -> (run_id, token, claimed_at)`."""
    with w.app.run_store.connect() as connection:
        rows = connection.execute("SELECT key, run_id, token, claimed_at FROM run_claims").fetchall()
    return {row["key"]: (row["run_id"], row["token"], row["claimed_at"]) for row in rows}


def test_the_claims_are_those_of_the_new_plan():
    w = two_stories()
    pre = fresh(w)
    watch = w.replans().watch(pre)

    with w.engine().recorded(pre) as run:
        taken = watch.pick(w.ids["a1"])
        ids = {**w.ids, **four_changes(w)}
        w.fakes.clock.advance(5)
        before = claims(w)
        answer = replan_of(w, pre, watch)
        after = claims(w)
        lease = open_token(w, pre.run_id)

    left, joined, a1 = card_claim(ids["a2"]), card_claim(ids["n1"]), card_claim(ids["a1"])
    stayed = [card_claim(ids[title]) for title in ("M", "A", "a1", "B", "b1")]
    assert isinstance(answer, MilestonePreflight)
    assert (taken, left in before, left in after, after[joined][:2], lease) == (
        True, True, False, (pre.run_id, run.token), run.token,
    )
    assert [after[key] for key in stayed] == [before[key] for key in stayed]
    assert set(answer.keys) == {key for key, (owner, _token, _at) in after.items() if owner == pre.run_id}
    assert (answer.keys.count(a1), len(answer.keys)) == (1, len(set(answer.keys)))


def test_a_card_the_run_took_keeps_its_claim_when_it_is_finished():
    w = two_stories()
    pre = fresh(w)
    watch = w.replans().watch(pre)
    a1 = card_claim(w.ids["a1"])

    with w.engine().recorded(pre) as run:
        taken = watch.pick(w.ids["a1"])
        finished(w, "a1")
        marked(w, "a1", "done")
        with_a3(w)
        w.fakes.clock.advance(5)
        before = claims(w)
        answer = replan_of(w, pre, watch)
        own = resume_of(w, pre).keys
        after = claims(w)

    assert isinstance(answer, MilestonePreflight)
    assert (taken, a1 in own, w.ids["a1"] in remaining_ids(answer), answer.keys) == (True, False, False, [*own, a1])
    assert (after[a1], before[a1][:2]) == (before[a1], (pre.run_id, run.token))


def test_a_swap_the_store_refuses_is_a_refused_read_and_changes_no_claim():
    w = two_stories()
    pre = fresh(w)
    poster = poster_of(w, pre)
    pauses = Pauses()

    with w.engine().recorded(pre):
        with_a3(w)
        before = claims(w)
        answer = replan_of(w, pre, pause=pauses, poster=poster)
        after = claims(w)

    assert isinstance(answer, PlanRefused)
    assert (poster.token, answer.detail.startswith("RecordsRefusedError: "), after, replan_notices(w)) == (
        TOKEN, True, before, [],
    )
    assert (told(w), pauses.seconds) == ([answer.detail], [60.0] * 29)


def test_a_held_card_freed_after_two_reads_is_then_claimed_and_planned():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses({2: lambda: freed(w)})
    a1 = card_claim(w.ids["a1"])

    with w.engine().recorded(pre) as run:
        with_a3(w)
        held_by_other(w, 12)
        answer = replan_of(w, pre, pause=pauses)
        after = claims(w)

    assert isinstance(answer, MilestonePreflight)
    assert (pauses.seconds, a1 in answer.keys, after[a1][:2], len(replan_notices(w))) == (
        [60.0, 60.0], True, (pre.run_id, run.token), 1,
    )


def preflighted_then(
    w: Wired, monkeypatch: pytest.MonkeyPatch, pause: Pause, then: Callable[[], object],
) -> ReplanService:
    """A replan as `w.replans(pause)` builds it, whose preflight makes the real preflight, then calls `then` before it
    answers."""
    preflights = w.milestone_preflights()
    real = preflights.preflight

    def answered(*args: Any, **kwargs: Any) -> MilestonePreflight:
        new = real(*args, **kwargs)
        then()
        return new

    monkeypatch.setattr(preflights, "preflight", answered)
    ports = w.app.ports.runs
    return ReplanService(preflights, ports.board, ports.records, pause, PlanWatchService, w.fakes.clock)


def test_a_claim_lost_between_the_preflight_and_the_swap_refuses_and_changes_no_claim(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    stop = StopSignal()
    ids: dict[str, str] = {}
    seen: list[tuple[object, ...]] = []

    def snapshot() -> None:
        seen.append((claims(w), replan_notices(w), watch.asked))
        stop.request("pause")

    pauses = Pauses({1: snapshot})
    service = preflighted_then(w, monkeypatch, pauses, lambda: claimed_by_other(w, card_claim(ids["a3"]), 12))
    watch = service.watch(pre)

    with w.engine().recorded(pre):
        ids.update(with_a3(w))
        before = claims(w)
        now = w.fakes.clock.now()
        answer = replan_of(w, pre, watch, service=service, stop=stop)

    a3 = card_claim(ids["a3"])
    holder = ClaimHolder(a3, OTHER, os.getpid(), HERE, now - timedelta(seconds=12))
    text = refusal_text(ClaimedError(holder, now))
    [(after, notices, asked)] = seen
    assert (answer, pauses.seconds, notices, asked) == (None, [60.0], [], True)
    assert after == {**before, a3: (OTHER, "their-token", now.isoformat())}
    assert text == f"ClaimedError: card {ids['a3']} is being driven by run {OTHER}; wait for it, or `unlit pause {OTHER}`"
    assert (told(w), refused_comments(w)) == ([text], [refused_body(w, pre, text)])


def busy_at_the_next_story_write(w: Wired, monkeypatch: pytest.MonkeyPatch) -> None:
    """The next `record_story` of the program's records is made while a connection of the test's own holds the store
    for writing, so the store refuses it; the store is let go once that call has raised, and every later call goes
    straight to the store."""
    records = w.app.ports.runs.records
    real = records.record_story

    def busy(story: StoryRun) -> None:
        monkeypatch.setattr(records, "record_story", real)
        with contextlib.closing(sqlite3.connect(w.app.settings.data_dir / "runs.db", isolation_level=None)) as lock:
            lock.execute("BEGIN IMMEDIATE")
            real(story)

    monkeypatch.setattr(records, "record_story", busy)


def board_refused_at(w: Wired, handed: list[MilestonePreflight], *numbers: int) -> Callable[[MilestonePreflight], None]:
    """A `prepare` that adds each preflight it is handed to `handed` and, at each call whose number, from 1, is in
    `numbers`, reads from the board a card it does not have, so the board's `BoardError` propagates."""

    def prepare(new: MilestonePreflight) -> None:
        handed.append(new)
        if len(handed) in numbers:
            w.app.ports.runs.board.show("no-such-card", repo_dir=REPO)

    return prepare


def test_after_a_refused_preparation_the_claims_are_those_of_the_plan_that_was_answered(
    monkeypatch: pytest.MonkeyPatch,
):
    w = two_stories()
    pre = fresh(w)
    plans = PlanRecordService(w.app.ports.runs.records)
    handed: list[MilestonePreflight] = []

    def prepare(new: MilestonePreflight) -> None:
        if not handed:
            busy_at_the_next_story_write(w, monkeypatch)
        handed.append(new)
        plans.record_plan(new.levels, root=new.root, branch_prefix=new.branch_prefix)

    with w.engine().recorded(pre):
        ids = dict(with_a3(w))

        def grown() -> Wired:
            return replace(w, ids={**w.ids, **ids})

        def a4_for_a3() -> None:
            deleted(grown(), "a3")
            ids.update(added(grown(), [CardSeed("a4", parent="A", blocked_by=["a2"])]))

        answer = replan_of(w, pre, pause=Pauses({1: a4_for_a3}), prepare=prepare)
        after = claims(w)

    assert isinstance(answer, MilestonePreflight)
    own = {key for key, (owner, _token, _at) in after.items() if owner == pre.run_id}
    assert (ids["a3"] in subtask_ids(handed[0], w.ids["A"]), subtask_ids(answer, w.ids["A"])) == (
        True, [w.ids["a1"], w.ids["a2"], ids["a4"]],
    )
    assert (len(handed), handed[-1] is answer, own == set(answer.keys)) == (2, True, True)
    assert (card_claim(ids["a3"]) in after, card_claim(ids["a4"]) in own) == (False, True)
    assert (len(refusal_notices(w)), len(replan_notices(w))) == (1, 1)


def test_a_preparation_never_possible_answers_refused_after_thirty_reads():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()
    handed: list[MilestonePreflight] = []

    with w.engine().recorded(pre):
        with_a3(w)
        board_lock_refused(w)
        try:
            answer = replan_of(w, pre, pause=pauses, prepare=handed.append)
        finally:
            board_lock().rmdir()

    assert isinstance(answer, PlanRefused)
    assert (answer.detail.startswith("BoardLockError: "), pauses.seconds, handed) == (True, [60.0] * 29, [])
    assert (told(w), replan_notices(w)) == ([answer.detail], [])


def test_a_settled_board_is_never_prepared():
    w = two_stories()
    pre = fresh(w)
    handed: list[MilestonePreflight] = []

    with w.engine().recorded(pre):
        answer = replan_of(w, pre, prepare=handed.append)

    assert (answer is pre, handed) == (True, [])


def test_the_preparation_is_made_inside_the_boards_write_lock_on_the_thread_that_took_it(
    monkeypatch: pytest.MonkeyPatch,
):
    w = two_stories()
    pre = fresh(w)
    board = w.app.ports.runs.board
    real = board.write_lock
    seen: list[tuple[str, object, int]] = []

    @contextlib.contextmanager
    def watched_lock(repo_dir: Path | None) -> Iterator[None]:
        with real(repo_dir):
            seen.append(("taken", repo_dir, threading.get_ident()))
            yield
            seen.append(("left", repo_dir, threading.get_ident()))

    def prepare(new: MilestonePreflight) -> None:
        seen.append(("prepared", new, threading.get_ident()))

    with w.engine().recorded(pre):
        with_a3(w)
        monkeypatch.setattr(board, "write_lock", watched_lock)
        answer = replan_of(w, pre, prepare=prepare)

    (taken, at, first), (prepared, handed, second), (left, _at, third) = seen
    assert (taken, at, prepared, handed is answer, left) == ("taken", REPO, "prepared", True, "left")
    assert (first == second == third, first != threading.get_ident(), len(replan_notices(w))) == (True, True, 1)


def test_a_board_error_inside_the_preparation_is_a_refused_read_and_the_next_read_prepares_again():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()
    handed: list[MilestonePreflight] = []

    with w.engine().recorded(pre):
        with_a3(w)
        with pytest.raises(BoardError) as direct:
            w.app.ports.runs.board.show("no-such-card", repo_dir=REPO)
        answer = replan_of(w, pre, pause=pauses, prepare=board_refused_at(w, handed, 1))

    assert isinstance(answer, MilestonePreflight)
    assert (told(w), pauses.seconds, len(handed), handed[-1] is answer, len(replan_notices(w))) == (
        [refusal_text(direct.value)], [60.0], 2, True, 1,
    )


def test_a_stop_requested_while_a_refused_preparation_waits_answers_none_and_prepares_no_more():
    w = two_stories()
    pre = fresh(w)
    stop = StopSignal()
    pauses = Pauses({1: lambda: stop.request("pause")})
    handed: list[MilestonePreflight] = []

    with w.engine().recorded(pre):
        with_a3(w)
        answer = replan_of(w, pre, pause=pauses, stop=stop, prepare=board_refused_at(w, handed, 1))

    assert (answer, pauses.seconds, len(handed), replan_notices(w), len(told(w))) == (None, [60.0], 1, [], 1)


def test_an_error_of_the_preparation_outside_the_refusals_propagates_with_no_notice():
    w = two_stories()
    pre = fresh(w)
    watch = w.replans().watch(pre)

    def prepare(_new: MilestonePreflight) -> None:
        raise ValueError("not prepared")

    with w.engine().recorded(pre):
        with_a3(w)
        with pytest.raises(ValueError, match="not prepared"):
            replan_of(w, pre, watch, prepare=prepare)

    assert (watch.asked, replan_notices(w), told(w)) == (True, [], [])
