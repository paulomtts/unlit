"""Unit: `RunstoreJournal` turns each write into a `runstore` command and its result into the port's answer."""
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.modules.runstore.contract import PhaseEntry, Recorded, RecordPhase, RecordRefused, RecordSubtask, SubtaskEntry
from unlit.modules.workflow.adapters.runstore_journal import RunstoreJournal
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy
from unlit.modules.workflow.domain.journal import PhaseRecord

AT = datetime(2026, 9, 30, tzinfo=UTC)
BRANCH = "m13/task-add-gateverdict-and-the-4957ac74"


@dataclass(frozen=True)
class Subtask:
    card_id: str
    branch: str
    base_branch: str
    worktree_path: Path | None


@dataclass
class StubRunstore:
    """Answers every command with `answer`; keeps each command sent."""

    answer: object
    sent: list[object] = field(default_factory=list)

    def record_phase(self, cmd):
        self.sent.append(cmd)
        return self.answer

    def record_subtask(self, cmd):
        self.sent.append(cmd)
        return self.answer


WRITES = [
    pytest.param(lambda journal: journal.record_phase(
        "223f9973", "4957ac74", PhaseRecord("verify", "deterministic", "started", AT, None, None)), id="a phase"),
    pytest.param(lambda journal: journal.record_subtask(
        "223f9973", Subtask("4957ac74", BRANCH, "m13/story-base", None), "done"), id="a subtask"),
]


def test_record_phase_sends_the_phase():
    runstore = StubRunstore(Recorded())
    phase = PhaseRecord("verify", "deterministic", "failed", AT, AT + timedelta(seconds=5), "boom")
    RunstoreJournal(runstore).record_phase("223f9973", "4957ac74", phase)
    assert runstore.sent == [RecordPhase("223f9973", "4957ac74", PhaseEntry(
        "verify", "deterministic", "failed", AT, AT + timedelta(seconds=5), "boom"))]


@pytest.mark.parametrize("worktree", [
    pytest.param(Path("/w"), id="with a worktree"),
    pytest.param(None, id="before there is a worktree"),
])
def test_record_subtask_sends_the_subtask_with_its_status(worktree):
    runstore = StubRunstore(Recorded())
    RunstoreJournal(runstore).record_subtask("223f9973", Subtask("4957ac74", BRANCH, "m13/story-base", worktree), "escalated")
    assert runstore.sent == [RecordSubtask("223f9973", SubtaskEntry("4957ac74", BRANCH, "m13/story-base", "escalated", worktree))]


@pytest.mark.parametrize("write", WRITES)
def test_a_recorded_write_returns_nothing(write):
    assert write(RunstoreJournal(StubRunstore(Recorded()))) is None


@pytest.mark.parametrize("write", WRITES)
def test_a_busy_refusal_is_journal_busy(write):
    with pytest.raises(JournalBusy) as caught:
        write(RunstoreJournal(StubRunstore(RecordRefused("StoreBusyError", "m"))))
    assert str(caught.value) == "m"


@pytest.mark.parametrize("write", WRITES)
def test_any_other_refusal_is_an_engine_error(write):
    with pytest.raises(EngineError) as caught:
        write(RunstoreJournal(StubRunstore(RecordRefused("NoRunOpenError", "n"))))
    assert (str(caught.value), caught.value.phase, caught.value.function, caught.value.parameter) == (
        "the run journal refused the write: NoRunOpenError: n", None, None, None)
