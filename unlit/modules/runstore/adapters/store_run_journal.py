from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.domain.checkpoint_row import TurnFloor
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry
from unlit.modules.runstore.domain.run_tree import PhaseRun, SubtaskRun


class StoreRunJournal:
    """`RunJournal` over a run's store: each entry is written as the store's own record of it."""

    def __init__(self, store: DbRunStore) -> None:
        self._store = store

    def record_phase(self, story_id: str, card_id: str, phase: PhaseEntry) -> None:
        """Write `phase` as a phase record with no attempts. The store's errors, and the record's `ValidationError` for
        a value it refuses (then nothing is written), propagate unchanged."""
        self._store.record_phase(
            story_id,
            card_id,
            PhaseRun(
                name=phase.name,
                kind=phase.kind,
                status=phase.status,
                started_at=phase.started_at,
                ended_at=phase.ended_at,
                detail=phase.detail,
            ),
        )

    def record_subtask(self, story_id: str, subtask: SubtaskEntry) -> None:
        """Write `subtask` as a subtask record with no phases. The store's errors, and the record's `ValidationError`
        for a value it refuses (then nothing is written), propagate unchanged."""
        self._store.record_subtask(
            story_id,
            SubtaskRun(
                card_id=subtask.card_id,
                branch=subtask.branch,
                base_branch=subtask.base_branch,
                status=subtask.status,
                worktree_path=subtask.worktree_path,
            ),
        )

    def save_checkpoint(self, card_id: str, checkpoint: CheckpointEntry) -> None:
        """Write `checkpoint` as the store's next checkpoint of `card_id`, its floor as the store's `TurnFloor`. The
        store's errors propagate unchanged."""
        floor = checkpoint.floor
        self._store.save_checkpoint(
            card_id,
            workflow=checkpoint.workflow,
            digest=checkpoint.digest,
            reason=checkpoint.reason,
            agent=checkpoint.agent,
            saved_at=checkpoint.saved_at,
            floor=None if floor is None else TurnFloor(floor.phase, floor.loop, floor.source_run, floor.floor),
        )
