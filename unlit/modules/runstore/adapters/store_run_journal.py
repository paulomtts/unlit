from unlit.modules.runs.contract import PhaseRun, SubtaskRun
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.domain.published import PhaseEntry, SubtaskEntry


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
