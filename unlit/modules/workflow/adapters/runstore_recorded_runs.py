from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

from unlit.modules.runstore.contract import ReadRecordedRun, ReadRecordedRunResult, RecordedUnreadable, RunRecorded
from unlit.modules.workflow.domain.dispatch import Dispatch
from unlit.modules.workflow.domain.errors import RecordedRunUnreadable
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord, RecordedPhase, RecordedRun, RecordedSubtask


class _Runstore(Protocol):
    def read_recorded_run(self, cmd: ReadRecordedRun) -> ReadRecordedRunResult: ...


class RunstoreRecordedRuns:
    """`RecordedRuns` over the `runstore` module's controller: a run as its events last recorded it, its subtasks in
    story order, then subtask order."""

    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore

    def read(self, run_id: str) -> RecordedRun:
        match self._runstore.read_recorded_run(ReadRecordedRun(run_id)):
            case RunRecorded(run):
                return RecordedRun(run_id, tuple(
                    RecordedSubtask(story["card_id"], subtask["card_id"], tuple(_phase(each) for each in subtask["phases"]))
                    for story in run["stories"]
                    for subtask in story["subtasks"]
                ))
            case RecordedUnreadable(reason):
                raise RecordedRunUnreadable(reason)


def _phase(phase: Mapping[str, Any]) -> RecordedPhase:
    record = PhaseRecord(
        phase["name"], phase["kind"], phase["status"], _time(phase["started_at"]), _time(phase["ended_at"]),
        phase["detail"],
    )
    return RecordedPhase(record, tuple(_attempt(each) for each in phase["attempts"]))


def _attempt(attempt: Mapping[str, Any]) -> AttemptRecord:
    return AttemptRecord(
        attempt["n"],
        Dispatch.model_validate(attempt["dispatch"]),
        attempt["status"],
        attempt["exit_code"],
        attempt["duration"],
        Path(attempt["prompt_path"] or ""),
        Path(attempt["result_path"] or ""),
        Path(attempt["stdout_path"] or ""),
    )


def _time(text: str | None) -> datetime | None:
    return None if text is None else datetime.fromisoformat(text)
