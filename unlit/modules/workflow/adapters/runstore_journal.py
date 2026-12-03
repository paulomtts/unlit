from typing import Protocol

from unlit.modules.runstore.contract import (
    CheckpointEntry,
    FloorEntry,
    PhaseEntry,
    RecordPhase,
    RecordPhaseResult,
    RecordRefused,
    RecordSubtask,
    RecordSubtaskResult,
    SaveCheckpoint,
    SaveCheckpointResult,
    SubtaskEntry,
)
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy
from unlit.modules.workflow.domain.journal import PhaseRecord
from unlit.modules.workflow.domain.subtask import SubtaskFacts
from unlit.modules.workflow.domain.subtask_summary import SubtaskStatus


class _Runstore(Protocol):
    def record_phase(self, cmd: RecordPhase) -> RecordPhaseResult: ...

    def record_subtask(self, cmd: RecordSubtask) -> RecordSubtaskResult: ...

    def save_checkpoint(self, cmd: SaveCheckpoint) -> SaveCheckpointResult: ...


class RunstoreJournal:
    """`StepJournal` and `CheckpointJournal` over the run store: each write is a `runstore` command, and a refusal is
    raised."""

    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore

    def record_phase(self, story_id: str, card_id: str, phase: PhaseRecord) -> None:
        """Record `phase` of `card_id` in `story_id`. `JournalBusy` with the store's text when the store gave up after
        its retries; `EngineError` naming the refusal for any other."""
        entry = PhaseEntry(phase.name, phase.kind, phase.status, phase.started_at, phase.ended_at, phase.detail)
        _settle(self._runstore.record_phase(RecordPhase(story_id, card_id, entry)))

    def record_subtask(self, story_id: str, subtask: SubtaskFacts, status: SubtaskStatus) -> None:
        """Record `subtask` of `story_id` with `status`. `JournalBusy` with the store's text when the store gave up
        after its retries; `EngineError` naming the refusal for any other."""
        entry = SubtaskEntry(subtask.card_id, subtask.branch, subtask.base_branch, status, subtask.worktree_path)
        _settle(self._runstore.record_subtask(RecordSubtask(story_id, entry)))

    def save_checkpoint(self, card_id: str, checkpoint: CheckpointRecord) -> None:
        """Save `checkpoint` as the next checkpoint of `card_id`, its floor as a `FloorEntry`. `JournalBusy` with the
        store's text when the store gave up after its retries; `EngineError` naming the refusal for any other."""
        floor = checkpoint.floor
        entry = CheckpointEntry(
            checkpoint.workflow,
            checkpoint.digest,
            checkpoint.reason,
            checkpoint.agent,
            checkpoint.saved_at,
            None if floor is None else FloorEntry(floor.phase, floor.loop, floor.source_run, floor.floor),
        )
        _settle(self._runstore.save_checkpoint(SaveCheckpoint(card_id, entry)))


def _settle(result: RecordPhaseResult | RecordSubtaskResult | SaveCheckpointResult) -> None:
    if not isinstance(result, RecordRefused):
        return
    if result.kind == "StoreBusyError":
        raise JournalBusy(result.message)
    raise EngineError(f"the run journal refused the write: {result.kind}: {result.message}")
