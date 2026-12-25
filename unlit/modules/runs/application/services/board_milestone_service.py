import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from unlit.kernel.logic.canceled import canonical_status
from unlit.modules.runs.application.logic.milestone_status import milestone_status
from unlit.modules.runs.application.ports.milestone_statuses import MilestoneStatuses
from unlit.modules.runs.domain.errors import ClaimedError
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


class BoardMilestoneService:
    """The work of one milestone of a board run: the re-read of a blocker, the wait for a milestone's run that lives in
    another process, and the run of one fresh milestone through `milestones`. The board and the records are read only
    through `statuses`, and every wait is `pause`. Construction does nothing."""

    def __init__(self, milestones: MilestoneRun, statuses: MilestoneStatuses, pause: Pause) -> None:
        self._milestones = milestones
        self._statuses = statuses
        self._pause = pause

    async def landed(self, milestone_id: str, root: Path) -> bool:
        """Whether the milestone landed: true only when its card on the board of `root` is `done` or `merged` and its
        newest run, if there is one, is `done`. A read that raises an `Exception` answers false and is not raised."""
        try:
            card = await asyncio.to_thread(self._statuses.card_status, milestone_id, root)
            if card not in LANDED:
                return False
            return await asyncio.to_thread(self._statuses.latest_run_status, milestone_id, root) in (None, "done")
        except Exception:
            return False

    async def adopted(self, milestone_id: str, run_id: str, root: Path) -> dict[str, Any]:
        """Wait for the run `run_id` of the milestone, live in another process, and answer the milestone's entry.

        While `statuses.run_is_live` of that run is true it waits `pause(BLOCKER_POLL_SECONDS)` and reads again; no
        other run of the milestone is read. A read that raises an `Exception` counts as live for that read, but
        `UNREADABLE_POLLS` such reads in a row answer `{"milestone_id", "status": "escalated", "adopted": True,
        "error": "<type name>: <message>"}` of the last. Once the run is not live the entry is `{"milestone_id",
        "status", "adopted": True}`: `done` when `statuses.run_status` of that run is `done` and the milestone's card is
        `done` or `merged`, else that run's status when it is one of `ENDED`, else `escalated`, a read that raises
        included.
        """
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

    async def dispatch(
        self, pre: BoardPreflight, card: CardNode, given: dict[str, Any], slots: asyncio.Semaphore,
    ) -> dict[str, Any]:
        """Run the milestone `card` through `milestones` and answer its entry.

        `milestones` is awaited with the card id, `root=pre.root`, `base_branch=pre.bases[card.id]`,
        `branch_prefix=pre.prefixes[card.id]`, `slots` and every key of `given`; the entry is `{"milestone_id",
        "status": milestone_status(report), **report}`. A `ClaimedError` whose `run_id` `statuses.runs_milestone`, read
        on a worker thread, says is a run of this very milestone answers `adopted(card.id, error.run_id, pre.root)`:
        the wait for that run, its entry carrying `"adopted": True`. Any other `Exception`, a missing base or prefix, a
        `ClaimedError` of another run and one whose read raises an `Exception` included, answers `{"milestone_id",
        "status": "escalated", "error": "<type name>: <message>"}`; a `BaseException` that is not an `Exception`
        propagates.
        """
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
            if isinstance(error, ClaimedError) and await self._runs_milestone(error.run_id, card.id, pre.root):
                return await self.adopted(card.id, error.run_id, pre.root)
            return {"milestone_id": card.id, "status": "escalated", "error": f"{type(error).__name__}: {error}"}
        return {"milestone_id": card.id, "status": milestone_status(report), **report}

    async def _runs_milestone(self, run_id: str, milestone_id: str, root: Path) -> bool:
        try:
            return await asyncio.to_thread(self._statuses.runs_milestone, run_id, milestone_id, root)
        except Exception:
            return False
