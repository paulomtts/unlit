from typing import Protocol

from unlit.modules.workflow.domain.journal import RecordedRun


class RecordedRuns(Protocol):
    """Where the runner reads what another run recorded."""

    def read(self, run_id: str) -> RecordedRun:
        """The run `run_id`'s recorded subtasks, phases and attempts as its events last recorded them, never a
        projection. `RecordedRunUnreadable` when the run's records cannot be read, a run with no events included, its
        `reason` naming the failure as `"<class>: <text>"`."""
        ...
