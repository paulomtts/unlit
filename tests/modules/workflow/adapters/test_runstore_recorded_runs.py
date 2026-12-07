from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.modules.runstore.contract import ReadRecordedRun, RecordedUnreadable, RunRecorded
from unlit.modules.workflow.adapters.runstore_recorded_runs import RunstoreRecordedRuns
from unlit.modules.workflow.domain.dispatch import Dispatch
from unlit.modules.workflow.domain.errors import RecordedRunUnreadable
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord, RecordedPhase, RecordedRun, RecordedSubtask

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
DISPATCH = {"harness": "claude", "model": "opus", "role": "coder", "cwd": "/w/wt", "prompt_path": "/d/p",
            "result_path": "/d/r", "timeout": 1800.0}
RUN = {
    "id": "r1", "stories": [{"card_id": "s1", "subtasks": [{"card_id": "c1", "phases": [{
        "name": "implement", "kind": "agent", "status": "started", "started_at": "2026-12-04T09:00:00Z",
        "ended_at": None, "detail": None, "attempts": [{
            "n": 1, "dispatch": DISPATCH, "status": "ok", "exit_code": 0, "duration": 4.5, "prompt_path": "/d/p",
            "result_path": "/d/r", "stdout_path": "/d/o",
        }],
    }]}]}],
}


class Stub:
    def __init__(self, answer: object) -> None:
        self.answer = answer
        self.sent: list[object] = []

    def read_recorded_run(self, cmd: object) -> object:
        self.sent.append(cmd)
        return self.answer


def test_a_recorded_run_is_its_subtasks_phases_and_attempts() -> None:
    stub = Stub(RunRecorded(RUN))
    attempt = AttemptRecord(1, Dispatch.model_validate(DISPATCH), "ok", 0, 4.5, Path("/d/p"), Path("/d/r"), Path("/d/o"))
    phase = RecordedPhase(PhaseRecord("implement", "agent", "started", AT, None, None), (attempt,))
    assert (RunstoreRecordedRuns(stub).read("r1"), stub.sent) == (
        RecordedRun("r1", (RecordedSubtask("s1", "c1", (phase,)),)), [ReadRecordedRun("r1")]
    )


def test_an_unreadable_run_raises_its_reason() -> None:
    with pytest.raises(RecordedRunUnreadable) as unreadable:
        RunstoreRecordedRuns(Stub(RecordedUnreadable("JournalError: run 'r1' has no events"))).read("r1")
    assert unreadable.value.reason == "JournalError: run 'r1' has no events"
