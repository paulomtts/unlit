"""Unit: `RunstoreJournal` turns each write into a `runstore` command and its result into the port's answer."""
from dataclasses import dataclass, field, fields
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.modules.runstore.contract import (
    CheckpointEntry,
    FloorEntry,
    PhaseEntry,
    RecordAttempt,
    Recorded,
    RecordNotice,
    RecordPhase,
    RecordRefused,
    RecordSubtask,
    SaveCheckpoint,
    SubtaskEntry,
)
from unlit.modules.workflow.adapters.runstore_journal import RunstoreJournal
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord
from unlit.modules.workflow.domain.dispatch import Dispatch
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord

AT = datetime(2026, 9, 30, tzinfo=UTC)
BRANCH = "m13/task-add-gateverdict-and-the-4957ac74"
AGENT = {"name": "subtask-921ed349", "queue": []}


@dataclass(frozen=True)
class Subtask:
    card_id: str
    branch: str
    base_branch: str
    worktree_path: Path | None


@dataclass
class StubRunstore:
    """Answers every command with `answer`; keeps each command sent. A notice whose `answer` is an exception raises it."""

    answer: object
    sent: list[object] = field(default_factory=list)

    def record_phase(self, cmd):
        self.sent.append(cmd)
        return self.answer

    def record_subtask(self, cmd):
        self.sent.append(cmd)
        return self.answer

    def save_checkpoint(self, cmd):
        self.sent.append(cmd)
        return self.answer

    def record_attempt(self, cmd):
        self.sent.append(cmd)
        return self.answer

    def record_notice(self, cmd):
        self.sent.append(cmd)
        if isinstance(self.answer, BaseException):
            raise self.answer
        return self.answer


WRITES = [
    pytest.param(lambda journal: journal.record_phase(
        "223f9973", "4957ac74", PhaseRecord("verify", "deterministic", "started", AT, None, None)), id="a phase"),
    pytest.param(lambda journal: journal.record_subtask(
        "223f9973", Subtask("4957ac74", BRANCH, "m13/story-base", None), "done"), id="a subtask"),
    pytest.param(lambda journal: journal.save_checkpoint(
        "921ed349", CheckpointRecord("floors", "d1", "turn", AGENT, AT, None)), id="a checkpoint"),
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


@pytest.mark.parametrize("floor, entry", [
    pytest.param(None, None, id="no floor"),
    pytest.param(Adoption("explore", 1, "run-2026-09-26-02", 2), FloorEntry("explore", 1, "run-2026-09-26-02", 2),
                 id="a floor"),
])
def test_a_checkpoint_is_sent_as_a_save_checkpoint_command(floor, entry):
    runstore = StubRunstore(Recorded())
    RunstoreJournal(runstore).save_checkpoint("921ed349", CheckpointRecord("floors", "d1", "parked", AGENT, AT, floor))
    assert runstore.sent == [SaveCheckpoint("921ed349", CheckpointEntry("floors", "d1", "parked", AGENT, AT, entry))]


def test_an_adoption_has_the_floor_entrys_fields():
    assert [(f.name, f.type) for f in fields(Adoption)] == [(f.name, f.type) for f in fields(FloorEntry)]


ATTEMPT = AttemptRecord(
    2,
    Dispatch(harness="claude", model="opus", role="coder", cwd=Path("/w/wt"), prompt_path=Path("/d/p"),
             result_path=Path("/d/r")),
    "started", None, None, Path("/d/p"), Path("/d/r"), Path("/d/o"),
)


def test_record_attempt_sends_the_attempt_as_json() -> None:
    runstore = StubRunstore(Recorded())
    RunstoreJournal(runstore).record_attempt("223f9973", "4957ac74", "implement", ATTEMPT)
    assert runstore.sent == [RecordAttempt("223f9973", "4957ac74", "implement", {
        "n": 2, "dispatch": ATTEMPT.dispatch.model_dump(mode="json"), "status": "started", "exit_code": None,
        "duration": None, "prompt_path": "/d/p", "result_path": "/d/r", "stdout_path": "/d/o",
    })]


@pytest.mark.parametrize("answer, raised", [
    pytest.param(RecordRefused("StoreBusyError", "busy"), JournalBusy, id="busy"),
    pytest.param(RecordRefused("NoRunOpenError", "no run"), EngineError, id="no run"),
])
def test_a_refused_attempt_raises_as_the_other_writes_do(answer, raised) -> None:
    with pytest.raises(raised):
        RunstoreJournal(StubRunstore(answer)).record_attempt("223f9973", "4957ac74", "implement", ATTEMPT)


def test_record_notice_sends_the_notice() -> None:
    runstore = StubRunstore(Recorded())
    answered = RunstoreJournal(runstore).record_notice(
        "warning", {"code": "step_near_limit"}, story_id="223f9973", card_id="4957ac74", phase="spec", attempt=2)
    assert (answered, runstore.sent) == (None, [RecordNotice(
        "warning", {"code": "step_near_limit"}, story_id="223f9973", card_id="4957ac74", phase="spec", attempt=2)])


@pytest.mark.parametrize("answer", [
    pytest.param(RecordRefused("StoreBusyError", "busy"), id="busy"),
    pytest.param(RecordRefused("NoRunOpenError", "no run"), id="no run"),
])
def test_a_refused_notice_is_not_raised(answer) -> None:
    assert RunstoreJournal(StubRunstore(answer)).record_notice("warning", {"code": "step_near_limit"}) is None


def test_an_error_the_runstore_raises_on_a_notice_propagates() -> None:
    raised = ValueError("'phase_upsert' is not a notice kind")
    with pytest.raises(ValueError, match="not a notice kind") as caught:
        RunstoreJournal(StubRunstore(raised)).record_notice("phase_upsert", {})
    assert caught.value is raised
