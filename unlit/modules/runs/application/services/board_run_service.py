import asyncio
from collections.abc import Awaitable, Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.kernel.logic.canceled import canonical_status
from unlit.modules.runs.application.logic.milestone_status import milestone_status
from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRunner
from unlit.modules.runs.application.ports.milestone_statuses import MilestoneStatuses
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.domain.models import CheckConfig, Launcher
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode

MilestoneRun = Callable[..., Awaitable[dict[str, Any]]]
"""Runs one fresh milestone in the caller's event loop and answers its report, awaited with the keyword arguments of
`MilestoneRunService.run_async` (`slots` included); production passes that very method."""

Pause = Callable[[float], Awaitable[None]]
"""Waits about the given number of seconds; cancelling it ends the wait. Production passes `asyncio.sleep`."""

BLOCKER_POLL_SECONDS = 60.0
"""How long a milestone waits between two re-reads of a blocker that did not end `done` in the board run."""

LANDED = frozenset({"done", "merged"})
"""The card statuses of a milestone that a re-read counts as landed."""

UNREADABLE_POLLS = 3
"""How many reads in a row of an adopted milestone's run may raise before the board stops waiting for that run."""

ENDED = frozenset({"escalated", "stopped", "canceled"})
"""The run statuses an adopted milestone's entry keeps as they are; any other status that is not `done` is `escalated`."""


class BoardRunService:
    """One run of every open milestone on the board: the board preflight, then each open milestone run through
    `milestones` as one node of a graph run by `GraphRunner`, all their lanes sharing one slot budget. A blocker that
    did not end `done` in the board run is re-read through `MilestoneStatuses`, waiting with `pause` between re-reads,
    and a milestone the preflight adopted is waited for the same way instead of being run. A board run has no run row
    of its own: each milestone keeps its own. Construction does nothing."""

    def __init__(
        self,
        preflight: BoardPreflightService,
        milestones: MilestoneRun,
        graph: GraphRunner,
        statuses: MilestoneStatuses,
        pause: Pause,
    ) -> None:
        self._preflight = preflight
        self._milestones = milestones
        self._graph = graph
        self._statuses = statuses
        self._pause = pause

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
        refusals propagate unchanged and no milestone starts. Then it answers what `engine` answers for that preflight
        and the run arguments.
        """
        pre = self._preflight.preflight(
            root=root, base_branch=base_branch, branch_prefix_of=branch_prefix_of, max_concurrent=max_concurrent,
        )
        return self.engine(
            pre,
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
        """Run the open milestones `pre` approved, and answer `{"ok", "board": True, "levels", "milestones"}`.

        No prefix or base is derived, no claim is checked and `pre` is not changed; the board and the records are read
        only through `statuses`, as below. With no open milestone it answers `ok` true and no milestones, and starts no
        event loop. Otherwise one event loop runs one node per open milestone, in `pre.milestones` order, under one
        `asyncio.Semaphore(pre.max_concurrent)` that every milestone's lanes share. A milestone starts once every open
        milestone of its `blocked_by` has ended; a blocker that is not open, or that ended `done`, is satisfied and is
        never re-read.

        A blocker that did not end `done` may have been resumed by another process since, so it is re-read through
        `statuses`: its card on the board of `pre.root`, then, when the card is `done` or `merged`, its newest run. It
        is satisfied when the card is `done` or `merged` and the newest run, if there is one, is `done`. A re-read that
        raises an `Exception` counts as not satisfied for that re-read and is not raised. While a blocker is not
        satisfied and some other milestone of this board run is inside its own run (awaited through `milestones`), the
        milestone waits for `pause(BLOCKER_POLL_SECONDS)` or for any such run to end, whichever comes first, then
        re-reads the blockers still not satisfied. When no milestone is inside its own run at a re-read, the waiting
        milestone is not run and its entry is `{"milestone_id", "status": "blocked", "blocked_by": [those blockers, in
        order]}`; its dependents judge it as any blocker that did not end `done`. The rule that keeps a board run from
        waiting forever with nothing running: a waiting milestone never counts as inside its own run, and each
        milestone enters its own run at most once, so once the last milestone run has ended every waiting milestone is
        blocked at its next re-read, which that end wakes at once.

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
        if not pre.milestones:
            return {"ok": True, "board": True, "levels": pre.levels_payload, "milestones": []}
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
                    unmet = [blocker for blocker in unmet if not await self._landed(blocker, pre.root)]
                    if not unmet or not running.count:
                        break
                    await running.until_one_ends(self._pause(BLOCKER_POLL_SECONDS))
                if unmet:
                    entries[card.id] = {"milestone_id": card.id, "status": "blocked", "blocked_by": unmet}
                else:
                    running.count += 1
                    try:
                        entries[card.id] = await self._dispatch(pre, card, given, slots)
                    finally:
                        running.ended()
                return card.id

            return GraphNode(id=card.id, blockers=blockers, work=work)

        async def adopted(card: CardNode) -> str:
            running.count += 1
            try:
                entries[card.id] = await self._adopted(card.id, pre.adopted[card.id], pre.root)
            finally:
                running.ended()
            return card.id

        await self._graph.run([node(card) for card in pre.milestones])
        return entries

    async def _landed(self, milestone_id: str, root: Path) -> bool:
        try:
            card = await asyncio.to_thread(self._statuses.card_status, milestone_id, root)
            if card not in LANDED:
                return False
            return await asyncio.to_thread(self._statuses.latest_run_status, milestone_id, root) in (None, "done")
        except Exception:
            return False

    async def _adopted(self, milestone_id: str, run_id: str, root: Path) -> dict[str, Any]:
        unreadable = 0
        while True:
            try:
                live = await asyncio.to_thread(self._statuses.run_is_live, run_id, root)
                unreadable = 0
            except Exception as error:
                unreadable += 1
                if unreadable >= UNREADABLE_POLLS:
                    return {
                        "milestone_id": milestone_id, "status": "escalated", "adopted": True,
                        "error": f"{type(error).__name__}: {error}",
                    }
                live = True
            if not live:
                break
            await self._pause(BLOCKER_POLL_SECONDS)
        try:
            status = canonical_status(await asyncio.to_thread(self._statuses.run_status, run_id, root))
            card = await asyncio.to_thread(self._statuses.card_status, milestone_id, root) if status == "done" else None
        except Exception:
            status, card = None, None
        if card in LANDED:
            return {"milestone_id": milestone_id, "status": "done", "adopted": True}
        return {"milestone_id": milestone_id, "status": status if status in ENDED else "escalated", "adopted": True}

    async def _dispatch(
        self, pre: BoardPreflight, card: CardNode, given: dict[str, Any], slots: asyncio.Semaphore,
    ) -> dict[str, Any]:
        try:
            report = await self._milestones(
                card.id,
                root=pre.root,
                base_branch=pre.bases[card.id],
                branch_prefix=pre.prefixes[card.id],
                slots=slots,
                **given,
            )
        except Exception as error:
            return {"milestone_id": card.id, "status": "escalated", "error": f"{type(error).__name__}: {error}"}
        return {"milestone_id": card.id, "status": milestone_status(report), **report}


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
