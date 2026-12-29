import asyncio
import dataclasses
from collections.abc import Awaitable, Callable, Collection, Sequence
from functools import partial
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.built_tree import missed_marks
from unlit.modules.runs.application.logic.pending_work import plan_changes
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.published import CardNode

WatchFactory = Callable[[RunsBoard, Path, CardNode, Collection[str]], PlanWatchService]
"""Builds the watch of one run over the board given, at the repository root given, holding the milestone node given as
its measure and the card ids given as built, from `(board, root, milestone, built)`; `PlanWatchService` itself is one."""

Waited = Callable[[Callable[[], Any]], Awaitable[Any]]
"""Given a call with no arguments, runs it on a worker thread with the caller's context copied and awaits it to its end,
even when the awaiting task is cancelled; after the call has ended, the cancellation propagates. Its result is the
call's result; an exception of the call propagates."""


class ReplanService:
    """Answers, for a milestone run that is being driven, whether its plan still stands or what the new plan is.

    Holds no state of any run: every call takes all it needs from its arguments, so calls for different runs, on one
    event loop or on several threads, never see each other. Construction reads and writes nothing. Its only write is
    the one `board_replan` notice of each replan that plans again, made through `records` by the `waited` given;
    nothing it does writes to the board or git.
    """

    def __init__(
        self, preflight: MilestonePreflightService, board: RunsBoard, records: RunRecords, watches: WatchFactory,
    ) -> None:
        self._preflight = preflight
        self._board = board
        self._records = records
        self._watches = watches

    def watch(self, pre: MilestonePreflight) -> PlanWatchService:
        """A new watch of the run of `pre`, built by `watches` over the board at `pre.root`, holding
        `pre.milestone_card`, with built every subtask id of `missed_marks(pre.milestone_card, pre.plan)` in the order
        it gives. Reads and writes nothing and raises nothing of its own."""
        return self._watches(self._board, pre.root, pre.milestone_card, _built(pre))

    async def replan(
        self,
        pre: MilestonePreflight,
        watch: PlanWatchService,
        *,
        accepted: CardNode | None,
        waited: Waited,
        commands: Sequence[str],
        allow_no_verification: bool,
    ) -> MilestonePreflight:
        """The preflight in force for the held run of `pre` once the board is read again, `watch` being that run's watch.

        When `watch.asked` is false, `watch.pick(None)` is made on a worker thread; when it answers `True` the answer is
        `pre` itself, nothing is recorded and `waited` is not called. Otherwise, with no pick when `watch.asked` is
        true, the resume preflight of the run `pre.run_id` at `pre.root` is made on a worker thread with `accepted`,
        `commands` and `allow_no_verification`, as `unlit resume` makes it. Then exactly one notice is recorded through
        `waited`, by `record_notice("warning", payload)` with no story id and no card id, in the run the calling context
        holds: the payload is exactly `code` `board_replan`, `text` (one plain sentence naming how many cards joined and
        how many left), and `added` and `removed`, the two sorted lists of `plan_changes(pre.plan, new plan,
        watch.taken)`. No comment is written. Only after the notice is `watch.replanned` given the new milestone node,
        the subtask ids of its `missed_marks` and the id of every remaining subtask of the new plan, in census order;
        and the answer is `pre` with `milestone_card`, `plan`, `levels`, `tips`, `keys` and `warnings` of the new
        preflight, every other field `pre`'s.

        An exception of the pick or of the preflight propagates unchanged, with no notice written and `watch.replanned`
        not called. An exception of `record_notice` (`LeaseLostError`, `ValueError`) propagates through `waited` and
        `watch.replanned` is not called; a store refusal it swallows lets the replan go on. When the awaiting task is
        cancelled while the notice is written, the write ends first, then the cancellation propagates and
        `watch.replanned` is not called. The event loop stays free during both reads.
        """
        if not watch.asked and await asyncio.to_thread(watch.pick, None):
            return pre
        new = await asyncio.to_thread(
            self._preflight.preflight,
            None,
            root=pre.root,
            resume_run_id=pre.run_id,
            accepted=accepted,
            commands=commands,
            allow_no_verification=allow_no_verification,
        )
        changes = plan_changes(pre.plan, new.plan, watch.taken)
        await waited(partial(self._records.record_notice, "warning", _notice(changes)))
        remaining = [subtask.id for story in new.plan.stories for subtask in remaining_subtasks(story)]
        watch.replanned(new.milestone_card, _built(new), remaining)
        return dataclasses.replace(
            pre,
            milestone_card=new.milestone_card,
            plan=new.plan,
            levels=new.levels,
            tips=new.tips,
            keys=new.keys,
            warnings=new.warnings,
        )


def _built(pre: MilestonePreflight) -> list[str]:
    return [card for _story, cards in missed_marks(pre.milestone_card, pre.plan) for card in cards]


def _notice(changes: dict[str, list[str]]) -> dict[str, object]:
    joined, left = changes["added"], changes["removed"]
    text = (
        "The board changed while the run was driven, so it planned again: "
        f"{_cards(len(joined))} joined, {_cards(len(left))} left."
    )
    return {"code": "board_replan", "text": text, "added": joined, "removed": left}


def _cards(count: int) -> str:
    return "1 card" if count == 1 else f"{count} cards"
