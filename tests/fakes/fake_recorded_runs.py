from collections.abc import Mapping

from unlit.modules.workflow.domain.errors import RecordedRunUnreadable
from unlit.modules.workflow.domain.journal import RecordedRun


class FakeRecordedRuns:
    """Answers the scripted run by id, or raises its scripted `RecordedRunUnreadable`; an unknown id is a run with no
    events. `calls` records the ids read."""

    def __init__(self, runs: Mapping[str, RecordedRun | RecordedRunUnreadable]) -> None:
        self.runs = dict(runs)
        self.calls: list[str] = []

    def read(self, run_id: str) -> RecordedRun:
        self.calls.append(run_id)
        if run_id not in self.runs:
            raise RecordedRunUnreadable(f"LookupError: run {run_id!r} has no events")
        held = self.runs[run_id]
        if isinstance(held, RecordedRunUnreadable):
            raise held
        return held
