import asyncio
import contextlib
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.board_change_comment import board_change_comment
from unlit.modules.runs.application.logic.board_plan_diff import board_plan_diff
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.board_milestone_service import (
    BLOCKER_POLL_SECONDS,
    BoardMilestoneService,
    Pause,
)
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode

Entries = dict[str, dict[str, Any]]
"""Each milestone's entry, keyed by milestone id."""


class LiveBoardService:
    """A board run as a loop that reads the board again at every pick: a milestone added meanwhile joins, one that left
    the board before it started is never run, and a started one runs to its end whatever the board says. The board is
    read only through `preflight.reread`, on a worker thread, and `milestones.landed`, and written only by the comments
    `board.comment_add` adds; each milestone runs through `milestones.dispatch`, or is waited for through
    `milestones.adopted` when another process already runs it; every wait is `pause`. Construction does nothing."""

    def __init__(
        self, preflight: BoardPreflightService, milestones: BoardMilestoneService, board: RunsBoard, pause: Pause,
    ) -> None:
        self._preflight = preflight
        self._milestones = milestones
        self._board = board
        self._pause = pause

    async def run(
        self, pre: BoardPreflight, given: dict[str, Any], *, branch_prefix_of: Callable[[CardNode], str],
    ) -> dict[str, Any]:
        """Run the board `pre` plans, reading it again at every pick, and answer `{"entries", "order", "changes",
        "plan"}`.

        A pick re-reads the board with `preflight.reread` on a worker thread, given the current plan (`pre` at first),
        `branch_prefix_of` and the ids started so far. When the re-read answers, the pick appends to `changes`
        `board_plan_diff` of the current and the new plan, then, in `set_aside` order, `{"change": "set_aside",
        "milestone_id", "detail": <its set_aside text>}` for each milestone the re-read set aside whose id and text were
        not appended before in this call, then `{"change": "warning", "milestone_id", "detail"}` for each of its `warnings` in
        the same way, and takes the new plan and `set_aside`. For each change the pick appended whose
        `board_change_comment` is not `None`, in order, it writes that comment on the change's milestone card with
        `board.comment_add`, author `unlit`, on a worker thread, before it starts anything; a `BoardError` it raises is
        dropped and not retried. Then it starts, in plan order, each milestone of the plan that is not started: one that is
        a key of `plan.adopted` waits for that run with `milestones.adopted(id, plan.adopted[id], plan.root)`, its
        blockers not consulted, and is never dispatched; any other is dispatched when it has no unmet blocker. Its
        blockers are the distinct ids of its `blocked_by` in the new plan, an id given twice counting once. A blocker
        with a `done` entry is met. One that has no entry is unmet when it was started (it still runs), is a milestone
        of the plan, or is set aside by the re-read, and met otherwise. One whose entry is not `done` is unmet when it
        is a milestone of the plan, and otherwise unless `milestones.landed(blocker, plan.root)` answers true; `landed`
        is awaited at most once per distinct such blocker per pick, only for blockers of milestones not started, and a
        read that fails answers false. A milestone's id is noted as started before its dispatch or its adopted wait, so
        each one is dispatched at most once per call; a dispatched one gets the plan of its pick, its base and prefix
        included, `given` and the one semaphore of `pre.max_concurrent` made for the call. The first pick is at launch.
        While a milestone runs, the next pick comes when a run ends or `pause(BLOCKER_POLL_SECONDS)` ends, whichever
        comes first: every run that ended gives its entry and a pause still pending is cancelled and awaited before it.
        The loop ends at the first pick after which nothing runs. A started milestone the board drops is not
        interrupted.

        Each re-read is given the ids whose entry was ever `done` as the plan's `finished`. A milestone with a `done` entry
        that the re-read finds live again (`again`: a person ran it once more) loses that entry before anything is
        started and is waited for with `milestones.adopted`, like any adopted run: until that run ends it is running, its
        dependents wait, and its entry is then the one of that wait. One whose newest run did not end well makes the
        re-read set its dependents aside.

        When the re-read raises an `Exception`, the board is frozen for that pick: `{"change": "frozen", "milestone_id":
        "", "detail": "<type name>: <message>"}` is appended when that detail was not appended before in this call, the
        plan and `set_aside` stay those of the last re-read that answered (`pre` and none before the first), and nothing
        is diffed, asked, commented or started; running milestones go on. A pick that answers ends the frozen state.

        `entries` maps each started milestone to its dispatch entry or its adopted wait's entry. When the last pick's
        re-read answered, each milestone of the last plan not started maps to `{"milestone_id", "status": "blocked",
        "blocked_by"}`, its unmet blockers as the last pick judged them, `landed` not being asked again, in
        `blocked_by` order, each once, and each milestone of the last `set_aside` not started to `{"milestone_id",
        "status": "blocked", "reason": <its set_aside text>}`; when it raised, each of them maps to `{"milestone_id",
        "status": "blocked", "reason": <that pick's frozen detail>}`. `order` is the started ids in start order, then
        the plan's blocked ids in plan order, then those set-aside ids in `set_aside` order. `changes` holds every
        pick's changes in pick order and `plan` is the last plan that answered.

        An exception that escapes a pick or a run (a `BaseException` that is not an `Exception` from a milestone run, a
        re-read or a comment, the call itself being cancelled, or an `Exception` other than `BoardError` from
        `comment_add`) cancels every running milestone and the pending pause, awaits their end and propagates unchanged;
        nothing is answered.
        """
        slots = asyncio.Semaphore(pre.max_concurrent)
        plan = pre
        set_aside: Mapping[str, str] = {}
        frozen: str | None = None
        started: list[str] = []
        entries: Entries = {}
        changes: list[dict[str, str]] = []
        seen: set[tuple[str, str, str]] = set()
        running: dict[asyncio.Task[dict[str, Any]], str] = {}
        unmet: dict[str, list[str]] = {}
        try:
            while True:
                try:
                    reread = await asyncio.to_thread(
                        self._preflight.reread, plan, branch_prefix_of=branch_prefix_of, started=tuple(started),
                    )
                except Exception as error:
                    frozen = f"{type(error).__name__}: {error}"
                    changes.extend(_fresh([_change("frozen", "", frozen)], seen))
                else:
                    frozen = None
                    aside = [_change("set_aside", card_id, reason) for card_id, reason in reread.set_aside.items()]
                    warned = [_change("warning", card_id, text) for card_id, text in reread.warnings.items()]
                    picked = [*board_plan_diff(plan, reread.plan, started), *_fresh([*aside, *warned], seen)]
                    changes.extend(picked)
                    plan, set_aside = reread.plan, reread.set_aside
                    await self._comment(picked, plan.root)
                    for card_id, run_id in reread.again.items():
                        if entries.get(card_id, {}).get("status") == "done":
                            del entries[card_id]
                            running[asyncio.create_task(self._milestones.adopted(card_id, run_id, plan.root))] = card_id
                    held = _held(plan, set_aside, started, entries)
                    held |= await self._unlanded(plan, held, started, entries)
                    unmet = {card.id: _waits_on(card, held, entries) for card in plan.milestones if card.id not in started}
                    for card in plan.milestones:
                        if card.id in started:
                            continue
                        if card.id in plan.adopted:
                            work = self._milestones.adopted(card.id, plan.adopted[card.id], plan.root)
                        elif not unmet[card.id]:
                            work = self._milestones.dispatch(plan, card, given, slots)
                        else:
                            continue
                        started.append(card.id)
                        running[asyncio.create_task(work)] = card.id
                if not running:
                    break
                await self._wake(running)
                for task in [task for task in running if task.done()]:
                    entries[running[task]] = task.result()
                    del running[task]
                ended = {card_id for card_id, entry in entries.items() if entry["status"] == "done"}
                plan = replace(plan, finished=plan.finished | ended)
        except BaseException:
            for task in running:
                task.cancel()
            await asyncio.gather(*running, return_exceptions=True)
            raise
        blocked = [card.id for card in plan.milestones if card.id not in started]
        aside_ids = [card_id for card_id in set_aside if card_id not in started]
        for card_id in blocked:
            entries[card_id] = _blocked(card_id, "blocked_by", unmet[card_id]) if frozen is None else _blocked(card_id, "reason", frozen)
        for card_id in aside_ids:
            entries[card_id] = _blocked(card_id, "reason", set_aside[card_id] if frozen is None else frozen)
        return {"entries": entries, "order": [*started, *blocked, *aside_ids], "changes": changes, "plan": plan}

    async def _comment(self, changes: Iterable[Mapping[str, str]], root: Path) -> None:
        for change in changes:
            body = board_change_comment(change)
            if body is None:
                continue
            with contextlib.suppress(BoardError):
                await asyncio.to_thread(self._board.comment_add, change["milestone_id"], body, author="unlit", repo_dir=root)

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


def _change(change: str, milestone_id: str, detail: str) -> dict[str, str]:
    return {"change": change, "milestone_id": milestone_id, "detail": detail}


def _fresh(found: Iterable[dict[str, str]], seen: set[tuple[str, str, str]]) -> list[dict[str, str]]:
    fresh: list[dict[str, str]] = []
    for change in found:
        key = (change["change"], change["milestone_id"], change["detail"])
        if key not in seen:
            seen.add(key)
            fresh.append(change)
    return fresh


def _blocked(card_id: str, key: str, value: object) -> dict[str, Any]:
    return {"milestone_id": card_id, "status": "blocked", key: value}
