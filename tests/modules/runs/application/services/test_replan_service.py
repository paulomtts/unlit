import asyncio
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from pathlib import Path

import pytest

from tests.fakes.edges import NOW, REPO
from tests.modules.runs.application.services.milestone_program import (
    HANG_GUARD,
    PREFIX,
    Held,
    branch,
    run_id,
    two_stories,
)
from tests.modules.runs.application.wired import CardSeed, Wired, added, events, marked
from unlit.modules.runs.application.logic.built_tree import missed_marks
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.replan_service import ReplanService, WatchFactory
from unlit.modules.runs.domain.models import Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW

KNOWN = "on the board since the run started: "
Change = Callable[[Wired], Mapping[str, str]]
"""A change made to the board inside the held run, answering the id of each card it added by title."""


@dataclass(frozen=True)
class Replanned:
    """What one replan of a held run answered, every card id by title once its change was made, and the store's events
    and the board's statuses right before and right after the replan."""

    answer: MilestonePreflight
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


def replan_of(
    w: Wired, pre: MilestonePreflight, watch: PlanWatchService | None = None, *, accepted: CardNode | None = None,
) -> MilestonePreflight:
    """What one replan of the run of `pre` answers over `watch` (`w.replans().watch(pre)` when none is given), with the
    suite `true`."""
    service = w.replans()
    watched = service.watch(pre) if watch is None else watch
    return asyncio.run(
        service.replan(pre, watched, accepted=accepted, commands=["true"], allow_no_verification=False),
    )


def replanned(
    w: Wired, pre: MilestonePreflight, change: Change = unchanged, *, accepted: CardNode | None = None,
    watch: PlanWatchService | None = None,
) -> Replanned:
    """One replan of the run of `pre` while the run is held by the recorded stage, made after `change`."""
    with w.engine().recorded(pre):
        ids = {**w.ids, **change(w)}
        before = trail(w)
        answer = replan_of(w, pre, watch, accepted=accepted)
        return Replanned(answer, ids, before, trail(w))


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
    assert result.after == result.before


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
    watch = ReplanService(w.milestone_preflights(), w.app.ports.runs.board, keeping(handed)).watch(pre)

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
            service.replan(pre, watch, accepted=None, commands=["true"], allow_no_verification=False),
        )
        entered = await asyncio.to_thread(hold.entered.wait, HANG_GUARD)
        ran = await asyncio.create_task(other())
        hold.go.set()
        return entered, ran, await replan

    with w.engine().recorded(pre):
        monkeypatch.setattr(board, "tree", hold.before(board.tree))
        entered, ran, answer = asyncio.run(both())

    assert (entered, ran, answer is pre, hold.released) == (True, "ran", True, [True])
