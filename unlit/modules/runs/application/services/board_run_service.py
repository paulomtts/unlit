import asyncio
from collections.abc import Awaitable, Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRunner
from unlit.modules.runs.application.services.board_milestone_service import (
    BLOCKER_POLL_SECONDS,
    BoardMilestoneService,
    Pause,
)
from unlit.modules.runs.application.services.board_milestone_service import ENDED as ENDED
from unlit.modules.runs.application.services.board_milestone_service import LANDED as LANDED
from unlit.modules.runs.application.services.board_milestone_service import UNREADABLE_POLLS as UNREADABLE_POLLS
from unlit.modules.runs.application.services.board_milestone_service import MilestoneRun as MilestoneRun
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.live_board_service import LiveBoardService
from unlit.modules.runs.domain.models import CheckConfig, Launcher
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode


class BoardRunService:
    """One run of every open milestone on the board: the board preflight, then each open milestone run through
    `milestones`, the `BoardMilestoneService` it is given, as one node of a graph run by `GraphRunner`, all their lanes
    sharing one slot budget, or, when the engine is given a prefix reader, through `live`, the loop that reads the
    board again at every pick. A blocker that did not end `done` in the board run is re-read through that service's
    `MilestoneStatuses`, waiting with `pause` between re-reads, and a milestone the preflight adopted is waited for the
    same way instead of being run. A board run has no run row of its own: each milestone keeps its own. Construction
    does nothing."""

    def __init__(
        self,
        preflight: BoardPreflightService,
        milestones: BoardMilestoneService,
        graph: GraphRunner,
        pause: Pause,
        live: LiveBoardService,
    ) -> None:
        self._preflight = preflight
        self._milestones = milestones
        self._graph = graph
        self._pause = pause
        self._live = live

    def run(
        self,
        *,
        root: Path,
        base_branch: str | None,
        branch_prefix_of: Callable[[CardNode], str],
        max_concurrent: int = 1,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
        """Run every open milestone of the board of the repository at `root`, and answer the board's payload.

        The board preflight runs first with `root`, `base_branch`, `branch_prefix_of` and `max_concurrent`; its
        refusals propagate unchanged and no milestone starts. Then it answers what `engine` answers for that preflight,
        `branch_prefix_of` and the run arguments: the live engine.
        """
        pre = self._preflight.preflight(
            root=root, base_branch=base_branch, branch_prefix_of=branch_prefix_of, max_concurrent=max_concurrent,
        )
        return self.engine(
            pre,
            branch_prefix_of=branch_prefix_of,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
        )

    def engine(
        self,
        pre: BoardPreflight,
        *,
        branch_prefix_of: Callable[[CardNode], str] | None = None,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
        """Run the open milestones `pre` approved, and answer the board's payload: with `branch_prefix_of` the live
        engine below, without it the fixed engine, which answers `{"ok", "board": True, "levels", "milestones"}` as the
        rest of this docstring states and never calls `live`.

        The live engine runs `live.run(pre, given, branch_prefix_of=branch_prefix_of)` in one event loop, `given` being
        the run arguments with `max_concurrent` taken from `pre.max_concurrent`; the graph is not used, and it runs
        even when `pre` has no open milestone, so it must not be called inside a running event loop. It answers
        `{"ok", "board": True, "levels", "milestones", "changes"}`, keys in that order: `levels` is
        `pre.levels_payload`, then one level `{"level": <the next number>, "milestones": [<id>]}` for each milestone of a
        `joined` change of `changes` that has an entry and is in no earlier level, in the order of its first such
        change; `milestones` holds the loop's entries, first those of `pre.milestones` that have one, in that order, then
        those of every other id of the loop's `order`, in that order; `changes` is the loop's `changes`, and `ok` is
        true only when every entry is `done`. Whatever `live.run` raises propagates
        unchanged, with no answer.

        No prefix or base is derived, no claim is checked and `pre` is not changed; the board and the records are
        read only through `statuses`, the statuses of the `BoardMilestoneService` it is given, as below. With no open
        milestone it answers `ok` true and no milestones, and starts no event loop. Otherwise one event loop runs one
        node per open milestone, in `pre.milestones` order, under one `asyncio.Semaphore(pre.max_concurrent)` that
        every milestone's lanes share. A milestone starts once every open milestone of its `blocked_by` has ended; a
        blocker that is not open, or that ended `done`, is satisfied and is never re-read.

        A blocker that did not end `done` may have been resumed by another process since, so it is re-read through
        `statuses`: its card on the board of `pre.root`, then, when the card is `done` or `merged`, its newest run.
        It is satisfied when the card is `done` or `merged` and the newest run, if there is one, is `done`. A re-read
        that raises an `Exception` counts as not satisfied for that re-read and is not raised. While a blocker is not
        satisfied and some other milestone of this board run is inside its own run (awaited through `milestones`, the
        milestone run of the `BoardMilestoneService`), the milestone waits for `pause(BLOCKER_POLL_SECONDS)` or for
        any such run to end, whichever comes first, then re-reads the blockers still not satisfied. When no milestone
        is inside its own run at a re-read, the waiting milestone is not run and its entry is `{"milestone_id",
        "status": "blocked", "blocked_by": [those blockers, in order]}`; its dependents judge it as any blocker that
        did not end `done`. The rule that keeps a board run from waiting forever with nothing running: a waiting
        milestone never counts as inside its own run, and each milestone enters its own run at most once, so once the
        last milestone run has ended every waiting milestone is blocked at its next re-read, which that end wakes at
        once.

        A milestone with every blocker satisfied is awaited through `milestones` with its id, `root=pre.root`, its own
        base from `pre.bases` and prefix from `pre.prefixes`, the bound `pre.max_concurrent`, the shared semaphore as
        `slots`, and every run argument given; its entry is `{"milestone_id", "status": milestone_status(report),
        **report}`. A milestone that raises an `Exception`, a missing base or prefix included, is `{"milestone_id",
        "status": "escalated", "error": "<type name>: <message>"}`, its siblings undisturbed.

        A milestone of `pre.adopted` already has its own live run in another process, the run `pre.adopted` maps it to:
        it is never awaited through `milestones` and takes no claim. Its node starts at once, whatever its blockers, and
        counts as inside its own run until its wait ends. It reads `statuses.run_is_live` of that run by its id and,
        while that is true, waits `pause(BLOCKER_POLL_SECONDS)` and reads again; another run of the milestone, newer or
        older, is never read. A read that raises an `Exception` counts as live for that read, but `UNREADABLE_POLLS`
        such reads in a row end the wait with `{"milestone_id", "status": "escalated", "adopted": True, "error": "<type
        name>: <message>"}` of the last. Once the run is not live its entry is `{"milestone_id", "status", "adopted":
        True}`: `done` when `statuses.run_status` of that run is `done` and the milestone's card is `done` or `merged`,
        else that run's status when it is one of `ENDED`, else `escalated`, a read that raises included. Its dependents
        judge the entry as any other. The wait never outlasts the run: a lease is live only while its process
        heartbeats, so a run whose process is gone stops being live within the store's stale limit, and a live run that
        never ends is the owner's to stop or cancel, which ends its lease.

        `levels` is `pre.levels_payload`, `milestones` holds one entry per open milestone in `pre.milestones` order,
        and `ok` is true only when every entry is `done`. A `BaseException` from a milestone that is not an
        `Exception` ends the run: every other running milestone is cancelled and that exception propagates, with no
        answer.
        """
        given: dict[str, Any] = {
            "commands": commands,
            "allow_no_verification": allow_no_verification,
            "launcher": launcher,
            "isolation_warning": isolation_warning,
            "max_concurrent": pre.max_concurrent,
            "harness_timeout": harness_timeout,
            "harness_timeouts": harness_timeouts,
            "max_limit_wait_hours": max_limit_wait_hours,
            "checks": checks,
            "task_edits": task_edits,
        }
        if branch_prefix_of is not None:
            return _live_payload(pre, asyncio.run(self._live.run(pre, given, branch_prefix_of=branch_prefix_of)))
        if not pre.milestones:
            return {"ok": True, "board": True, "levels": pre.levels_payload, "milestones": []}
        entries = asyncio.run(self._board(pre, given))
        milestones = [entries[card.id] for card in pre.milestones]
        return {
            "ok": all(entry["status"] == "done" for entry in milestones),
            "board": True,
            "levels": pre.levels_payload,
            "milestones": milestones,
        }

    async def _board(self, pre: BoardPreflight, given: dict[str, Any]) -> dict[str, dict[str, Any]]:
        slots = asyncio.Semaphore(pre.max_concurrent)
        open_ids = {card.id for card in pre.milestones}
        entries: dict[str, dict[str, Any]] = {}
        running = _Running()

        def node(card: CardNode) -> GraphNode:
            if card.id in pre.adopted:
                return GraphNode(id=card.id, blockers=(), work=lambda: adopted(card))
            blockers = tuple(blocker for blocker in dict.fromkeys(card.blocked_by) if blocker in open_ids)

            async def work() -> str:
                unmet = [blocker for blocker in blockers if entries[blocker]["status"] != "done"]
                while unmet:
                    unmet = [blocker for blocker in unmet if not await self._milestones.landed(blocker, pre.root)]
                    if not unmet or not running.count:
                        break
                    await running.until_one_ends(self._pause(BLOCKER_POLL_SECONDS))
                if unmet:
                    entries[card.id] = {"milestone_id": card.id, "status": "blocked", "blocked_by": unmet}
                else:
                    running.count += 1
                    try:
                        entries[card.id] = await self._milestones.dispatch(pre, card, given, slots)
                    finally:
                        running.ended()
                return card.id

            return GraphNode(id=card.id, blockers=blockers, work=work)

        async def adopted(card: CardNode) -> str:
            running.count += 1
            try:
                entries[card.id] = await self._milestones.adopted(card.id, pre.adopted[card.id], pre.root)
            finally:
                running.ended()
            return card.id

        await self._graph.run([node(card) for card in pre.milestones])
        return entries


class _Running:
    """How many milestones of one board run are inside their own run, and a wait for the next of them to end."""

    def __init__(self) -> None:
        self.count = 0
        self._ended = asyncio.Event()

    def ended(self) -> None:
        self.count -= 1
        self._ended.set()
        self._ended = asyncio.Event()

    async def until_one_ends(self, pause: Awaitable[None]) -> None:
        waits = [asyncio.ensure_future(pause), asyncio.ensure_future(self._ended.wait())]
        try:
            await asyncio.wait(waits, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for each in waits:
                each.cancel()
            await asyncio.gather(*waits, return_exceptions=True)


def _levels(launch: list[dict[str, Any]], changes: list[dict[str, Any]], entries: dict[str, Any]) -> list[dict[str, Any]]:
    seen = {card_id for level in launch for card_id in level["milestones"]}
    joined = [
        change["milestone_id"] for change in changes
        if change["change"] == "joined" and change["milestone_id"] in entries and change["milestone_id"] not in seen
    ]
    later = [{"level": len(launch) + i, "milestones": [card_id]} for i, card_id in enumerate(dict.fromkeys(joined))]
    return [*launch, *later]


def _live_payload(pre: BoardPreflight, answer: dict[str, Any]) -> dict[str, Any]:
    entries = answer["entries"]
    launched = [card.id for card in pre.milestones if card.id in entries]
    joined = [card_id for card_id in dict.fromkeys(answer["order"]) if card_id not in launched]
    milestones = [entries[card_id] for card_id in [*launched, *joined]]
    return {
        "ok": all(entry["status"] == "done" for entry in milestones),
        "board": True,
        "levels": _levels(pre.levels_payload, answer["changes"], entries),
        "milestones": milestones,
        "changes": answer["changes"],
    }
