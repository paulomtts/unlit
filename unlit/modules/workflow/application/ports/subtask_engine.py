from typing import Protocol

from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
from unlit.modules.workflow.domain.walk_plan import WalkPlan


class SubtaskEngine(Protocol):
    """Where one subtask's workflow is walked to an end."""

    def walk(self, plan: WalkPlan) -> SubtaskSummary:
        """Walk `plan.deps.workflow` for `plan.deps.subtask` to an end and return the summary: `done`, `escalated` or
        `stopped`, each phase, checkpoint and the subtask's status recorded through `plan.deps`.

        A fresh walk (`plan.saved_agent` `None`) is seeded with `plan.binding` and starts at the first phase; a resumed
        one continues from `plan.saved_agent`. `plan.stale_name` is freed first when set, and the agent's name is free
        again on every exit. Raises `EngineError` for a wiring or workflow fault, with no after-run checkpoint and no
        status; raises `JournalBusy` when a write gave up, after triggering `plan.deps.stop` with the story id when it
        is set, with nothing more written. A `BaseException` that is not an `Exception` propagates, nothing more
        written.
        """
        ...
