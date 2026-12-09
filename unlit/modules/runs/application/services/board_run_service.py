import asyncio
from collections.abc import Awaitable, Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.milestone_status import milestone_status
from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRunner
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.domain.models import CheckConfig, Launcher
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode

MilestoneRun = Callable[..., Awaitable[dict[str, Any]]]
"""Runs one fresh milestone in the caller's event loop and answers its report, awaited with the keyword arguments of
`MilestoneRunService.run_async` (`slots` included); production passes that very method."""


class BoardRunService:
    """One run of every open milestone on the board: the board preflight, then each open milestone run through
    `milestones` as one node of a graph run by `GraphRunner`, all their lanes sharing one slot budget. A board run has
    no run row of its own: each milestone keeps its own. Construction does nothing."""

    def __init__(self, preflight: BoardPreflightService, milestones: MilestoneRun, graph: GraphRunner) -> None:
        self._preflight = preflight
        self._milestones = milestones
        self._graph = graph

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

        Nothing is read from the board, no prefix or base is derived and no claim is checked; `pre` is not changed.
        With no open milestone it answers `ok` true and no milestones, and starts no event loop. Otherwise one event
        loop runs one node per open milestone, in `pre.milestones` order, under one `asyncio.Semaphore(
        pre.max_concurrent)` that every milestone's lanes share. A milestone starts once every open milestone of its
        `blocked_by` has ended; a blocker that is not open is satisfied. With a blocker that did not end `done` it is
        not run and its entry is `{"milestone_id", "status": "blocked", "blocked_by": [those blockers, in order]}`.
        Otherwise it is awaited through `milestones` with its id, `root=pre.root`, its own base from `pre.bases` and
        prefix from `pre.prefixes`, the bound `pre.max_concurrent`, the shared semaphore as `slots`, and every run
        argument given; its entry is `{"milestone_id", "status": milestone_status(report), **report}`. A milestone
        that raises an `Exception`, a missing base or prefix included, is `{"milestone_id", "status": "escalated",
        "error": "<type name>: <message>"}`, its siblings undisturbed and its dependents blocked on it.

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

        def node(card: CardNode) -> GraphNode:
            blockers = tuple(blocker for blocker in dict.fromkeys(card.blocked_by) if blocker in open_ids)

            async def work() -> str:
                unclean = [blocker for blocker in blockers if entries[blocker]["status"] != "done"]
                if unclean:
                    entries[card.id] = {"milestone_id": card.id, "status": "blocked", "blocked_by": unclean}
                else:
                    entries[card.id] = await self._dispatch(pre, card, given, slots)
                return card.id

            return GraphNode(id=card.id, blockers=blockers, work=work)

        await self._graph.run([node(card) for card in pre.milestones])
        return entries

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
