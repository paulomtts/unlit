from collections.abc import Mapping
from typing import Protocol

from unlit.modules.runstore.contract import (
    CheckpointEntry,
    FloorEntry,
    PhaseEntry,
    RecordAttempt,
    RecordNotice,
    RecordPhase,
    RecordPhaseResult,
    RecordRefused,
    RecordRowResult,
    RecordSubtask,
    RecordSubtaskResult,
    SaveCheckpoint,
    SaveCheckpointResult,
    SubtaskEntry,
)
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord
from unlit.modules.workflow.domain.subtask import SubtaskFacts
from unlit.modules.workflow.domain.subtask_summary import SubtaskStatus


class _Runstore(Protocol):
    def record_phase(self, cmd: RecordPhase) -> RecordPhaseResult: ...

    def record_subtask(self, cmd: RecordSubtask) -> RecordSubtaskResult: ...

    def save_checkpoint(self, cmd: SaveCheckpoint) -> SaveCheckpointResult: ...

    def record_attempt(self, cmd: RecordAttempt) -> RecordRowResult: ...

    def record_notice(self, cmd: RecordNotice) -> RecordRowResult: ...


class RunstoreJournal:
    """`StepJournal`, `CheckpointJournal`, `PhaseJournal` and `Notices` over the run store: each write is a `runstore`
    command. Every write but a notice raises the store's refusal; a notice ignores a refusal."""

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

    def record_attempt(self, story_id: str, card_id: str, phase_name: str, attempt: AttemptRecord) -> None:
        """Record `attempt` of `phase_name` of `card_id` in `story_id`. `JournalBusy` with the store's text when the
        store gave up after its retries; `EngineError` naming the refusal for any other."""
        entry = {
            "n": attempt.n,
            "dispatch": attempt.dispatch.model_dump(mode="json"),
            "status": attempt.status,
            "exit_code": attempt.exit_code,
            "duration": attempt.duration,
            "prompt_path": str(attempt.prompt_path),
            "result_path": str(attempt.result_path),
            "stdout_path": str(attempt.stdout_path),
        }
        _settle(self._runstore.record_attempt(RecordAttempt(story_id, card_id, phase_name, entry)))

    def record_notice(
        self,
        kind: str,
        payload: Mapping[str, object],
        *,
        story_id: str | None = None,
        card_id: str | None = None,
        phase: str | None = None,
        attempt: int | None = None,
    ) -> None:
        """Record a notice of `kind` with `payload` and the given coordinates in the run this process holds. A refusal
        (the store busy after its retries, or no run held) is ignored; any error the store raises propagates."""
        self._runstore.record_notice(
            RecordNotice(kind, payload, story_id=story_id, card_id=card_id, phase=phase, attempt=attempt)
        )


def _settle(result: RecordPhaseResult | RecordSubtaskResult | SaveCheckpointResult | RecordRowResult) -> None:
    if not isinstance(result, RecordRefused):
        return
    if result.kind == "StoreBusyError":
        raise JournalBusy(result.message)
    raise EngineError(f"the run journal refused the write: {result.kind}: {result.message}")
