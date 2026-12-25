import asyncio
from collections.abc import Callable, Collection, Mapping
from typing import Any

from unlit.modules.runs.application.logic.board_plan_diff import board_plan_diff
from unlit.modules.runs.application.services.board_milestone_service import (
    BLOCKER_POLL_SECONDS,
    BoardMilestoneService,
    Pause,
)
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode

Entries = dict[str, dict[str, Any]]
"""Each milestone's entry, keyed by milestone id."""


class LiveBoardService:
    """A board run as a loop that reads the board again at every pick: a milestone added meanwhile joins, one that left
    the board before it started is never run, and a started one runs to its end whatever the board says. The board is
    read only through `preflight.reread`, on a worker thread, and `milestones.landed`; each milestone runs through
    `milestones.dispatch`; every wait is `pause`. Construction does nothing."""

    def __init__(self, preflight: BoardPreflightService, milestones: BoardMilestoneService, pause: Pause) -> None:
        self._preflight = preflight
        self._milestones = milestones
        self._pause = pause

    async def run(
        self, pre: BoardPreflight, given: dict[str, Any], *, branch_prefix_of: Callable[[CardNode], str],
    ) -> dict[str, Any]:
        """Run the board `pre` plans, reading it again at every pick, and answer `{"entries", "order", "changes",
        "plan"}`.

        A pick re-reads the board with `preflight.reread` on a worker thread, given the current plan (`pre` at first),
        `branch_prefix_of` and the ids started so far; it appends `board_plan_diff` of the current and the new plan to
        `changes` and takes the new plan. Then it starts, in plan order, each milestone of the plan that is not started,
        not a key of `plan.adopted`, and has no unmet blocker. Its blockers are the distinct ids of its `blocked_by` in
        the new plan, an id given twice counting once. A blocker with a `done` entry is met. One that has no entry is
        unmet when it was started (it still runs), is a milestone of the plan, or is set aside by the re-read, and met
        otherwise. One whose entry is not `done` is unmet when it is a milestone of the plan, and otherwise unless
        `milestones.landed(blocker, plan.root)` answers true; `landed` is awaited at most once per distinct such blocker
        per pick, only for blockers of milestones not started, and a read that fails answers false. A milestone's id is
        noted as started before its dispatch, so each one is dispatched at most once per call, with the plan of its
        pick, its base and prefix included, `given` and the one semaphore of `pre.max_concurrent` made for the call. The
        first pick is at launch.
        While a milestone runs, the next pick comes when a run ends or `pause(BLOCKER_POLL_SECONDS)` ends, whichever
        comes first: every run that ended gives its entry and a pause still pending is cancelled and awaited before it.
        The loop ends at the first pick after which nothing runs. A started milestone the board drops is not
        interrupted.

        `entries` maps each started milestone to its dispatch entry and each milestone of the last plan not started to
        `{"milestone_id", "status": "blocked", "blocked_by"}`, its unmet blockers as the last pick judged them, `landed`
        not being asked again, in `blocked_by` order, each once. `order` is the started ids in start order, then the
        blocked ids in plan order. `changes` holds every pick's changes in pick order and `plan` is the last plan.

        An exception that escapes a pick or a run (a `BaseException` that is not an `Exception` from a milestone run,
        the call itself being cancelled, or a refusal `reread` raises) cancels every running milestone and the pending
        pause, awaits their end and propagates unchanged; nothing is answered.
        """
        slots = asyncio.Semaphore(pre.max_concurrent)
        plan = pre
        set_aside: Mapping[str, str] = {}
        started: list[str] = []
        entries: Entries = {}
        changes: list[dict[str, str]] = []
        running: dict[asyncio.Task[dict[str, Any]], str] = {}
        unmet: dict[str, list[str]] = {}
        try:
            while True:
                reread = await asyncio.to_thread(
                    self._preflight.reread, plan, branch_prefix_of=branch_prefix_of, started=tuple(started),
                )
                changes.extend(board_plan_diff(plan, reread.plan, started))
                plan, set_aside = reread.plan, reread.set_aside
                held = _held(plan, set_aside, started, entries)
                held |= await self._unlanded(plan, held, started, entries)
                unmet = {card.id: _waits_on(card, held, entries) for card in plan.milestones if card.id not in started}
                for card in plan.milestones:
                    if card.id in started or card.id in plan.adopted or unmet[card.id]:
                        continue
                    started.append(card.id)
                    running[asyncio.create_task(self._milestones.dispatch(plan, card, given, slots))] = card.id
                if not running:
                    break
                await self._wake(running)
                for task in [task for task in running if task.done()]:
                    entries[running[task]] = task.result()
                    del running[task]
        except BaseException:
            for task in running:
                task.cancel()
            await asyncio.gather(*running, return_exceptions=True)
            raise
        blocked = [card for card in plan.milestones if card.id not in started]
        for card in blocked:
            entries[card.id] = {"milestone_id": card.id, "status": "blocked", "blocked_by": unmet[card.id]}
        return {"entries": entries, "order": [*started, *(card.id for card in blocked)], "changes": changes, "plan": plan}

    async def _unlanded(
        self, plan: BoardPreflight, held: Collection[str], started: Collection[str], entries: Entries,
    ) -> set[str]:
        asked = dict.fromkeys(
            blocker
            for card in plan.milestones
            if card.id not in started
            for blocker in card.blocked_by
            if blocker not in held and blocker in entries and entries[blocker]["status"] != "done"
        )
        return {blocker for blocker in asked if not await self._milestones.landed(blocker, plan.root)}

    async def _wake(self, running: Collection[asyncio.Task[dict[str, Any]]]) -> None:
        pause = asyncio.ensure_future(self._pause(BLOCKER_POLL_SECONDS))
        try:
            await asyncio.wait({*running, pause}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            pause.cancel()
            await asyncio.gather(pause, return_exceptions=True)


def _held(plan: BoardPreflight, set_aside: Mapping[str, str], started: Collection[str], entries: Entries) -> set[str]:
    return {card.id for card in plan.milestones} | set(set_aside) | {card_id for card_id in started if card_id not in entries}


def _waits_on(card: CardNode, held: Collection[str], entries: Entries) -> list[str]:
    return [
        blocker
        for blocker in dict.fromkeys(card.blocked_by)
        if blocker in held and entries.get(blocker, {}).get("status") != "done"
    ]
