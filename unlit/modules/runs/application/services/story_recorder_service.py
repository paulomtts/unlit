from collections.abc import Mapping, Sequence

from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.domain.lane import LaneKind, LaneOutcome
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.stack import RootPlan


class StoryRecorderService:
    """Every row one story's lane writes through `RunRecords`, and every `LaneOutcome` that lane returns.

    It is built from the story's planned rows: `story_row` and `subtask_rows`, keyed by subtask id. Construction writes
    nothing, and the given rows are never changed: every write is a copy of a planned or started row that differs from
    it in `status` only. With `story_row=None` no story row is ever written.

    It holds the lane's running state: the subtasks completed so far, in the order `subtask_done` was called, the
    warnings in arrival order, and the merged base once `base_built` gives it. Every outcome has `story=story_id`,
    `level=level` and `primary=False`, and holds that state as tuples taken when the outcome is built; a later call
    never changes an outcome already returned. The recorder never triggers a stop and raises no lane exception.

    A subtask it cannot find raises `KeyError` and writes nothing.
    """

    def __init__(
        self,
        records: RunRecords,
        story_id: str,
        level: int | None,
        story_row: StoryRun | None,
        subtask_rows: Mapping[str, SubtaskRun],
    ) -> None:
        self._records = records
        self._story_id = story_id
        self._level = level
        self._story_row = story_row
        self._subtask_rows = subtask_rows
        self._started: dict[str, SubtaskRun] = {}
        self._completed: list[str] = []
        self._warnings: list[str] = []
        self._base: RootPlan | None = None

    def started(self, *, subtask_id: str, first: bool) -> SubtaskRun:
        """Record the planned row of `subtask_id` as `started`, then, when `first`, the story row as `started`.

        Answers the started row, the very object written; every later `"started"` write of this subtask copies it. A
        `subtask_id` not among the planned rows raises `KeyError` and writes nothing.
        """
        row = self._subtask_rows[subtask_id].model_copy(update={"status": "started"})
        self._started[subtask_id] = row
        self._records.record_subtask(self._story_id, row)
        if first:
            self._record_story("started")
        return row

    def subtask_done(self, subtask_id: str, tip: str) -> None:
        """Record the started row of `subtask_id` as `done` and count the subtask as completed.

        `tip` is not written. A subtask never started raises `KeyError`, writes nothing and counts nothing.
        """
        row = self._started[subtask_id]
        self._records.record_subtask(self._story_id, row.model_copy(update={"status": "done"}))
        self._completed.append(subtask_id)

    def base_built(self, base: RootPlan) -> None:
        """Every outcome built from now on carries `base`. Writes nothing."""
        self._base = base

    def add_warnings(self, warnings: Sequence[str]) -> None:
        """Keep `warnings`, in order, after those already kept. Writes nothing."""
        self._warnings = [*self._warnings, *warnings]

    def done(self) -> LaneOutcome:
        """Record the story row as `done` and answer the `done` outcome, with no subtask."""
        self._record_story("done")
        return self._outcome("done", None)

    def _record_story(self, status: str) -> None:
        if self._story_row is None:
            return
        self._records.record_story(self._story_row.model_copy(update={"status": status}))

    def _outcome(
        self,
        kind: LaneKind,
        subtask: str | None,
        *,
        failed_phase: str | None = None,
        detail: str | None = None,
        before_phase: str | None = None,
    ) -> LaneOutcome:
        return LaneOutcome(
            kind=kind,
            story=self._story_id,
            level=self._level,
            subtask=subtask,
            failed_phase=failed_phase,
            detail=detail,
            before_phase=before_phase,
            completed=tuple(self._completed),
            warnings=tuple(self._warnings),
            base=self._base,
        )
