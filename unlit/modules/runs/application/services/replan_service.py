import asyncio
import dataclasses
from collections.abc import Callable, Collection, Sequence
from pathlib import Path

from unlit.modules.runs.application.logic.built_tree import missed_marks
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.published import CardNode

WatchFactory = Callable[[RunsBoard, Path, CardNode, Collection[str]], PlanWatchService]
"""Builds the watch of one run over the board given, at the repository root given, holding the milestone node given as
its measure and the card ids given as built, from `(board, root, milestone, built)`; `PlanWatchService` itself is one."""


class ReplanService:
    """Answers, for a milestone run that is being driven, whether its plan still stands or what the new plan is.

    Holds no state of any run: every call takes all it needs from its arguments, so calls for different runs, on one
    event loop or on several threads, never see each other. Construction reads and writes nothing. Nothing it does
    writes to the store, the board or git.
    """

    def __init__(self, preflight: MilestonePreflightService, board: RunsBoard, watches: WatchFactory) -> None:
        self._preflight = preflight
        self._board = board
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
        commands: Sequence[str],
        allow_no_verification: bool,
    ) -> MilestonePreflight:
        """The preflight in force for the held run of `pre` once the board is read again, `watch` being that run's watch.

        When `watch.asked` is false, `watch.pick(None)` is made on a worker thread; when it answers `True` the answer is
        `pre` itself and nothing else happens. Otherwise, with no pick when `watch.asked` is true, the resume preflight
        of the run `pre.run_id` at `pre.root` is made on a worker thread with `accepted`, `commands` and
        `allow_no_verification`, as `unlit resume` makes it; then `watch.replanned` is given the new milestone node,
        the subtask ids of its `missed_marks` and the id of every remaining subtask of the new plan, in census order;
        and the answer is `pre` with `milestone_card`, `plan`, `levels`, `tips`, `keys` and `warnings` of the new
        preflight, every other field `pre`'s. An exception of the pick or of the preflight propagates unchanged, and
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
