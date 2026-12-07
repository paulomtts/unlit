from collections.abc import Mapping
from pathlib import Path

from unlit.modules.runstore.application.logic.holders import holder_entry, saved_entry
from unlit.modules.runstore.application.ports.run_reads import RunReads
from unlit.modules.runstore.application.services.repo_read_service import RepoReadService
from unlit.modules.runstore.contract import (
    FindLiveClaim,
    ListCheckpointCards,
    LoadRun,
    LocateRepo,
    PendingComments,
    ReadRecordedRun,
    ShowLiveLease,
    ShowOpenCheckpoint,
    ShowRunCheckpoint,
)
from unlit.modules.runstore.domain.published import ClaimEntry, HolderEntry, QueuedEntry, SavedEntry


class RecordReadService(RepoReadService[RunReads]):
    """The reads a run's driver makes of the records, each repository located first (`RepoDirError` when it is no
    folder), each lease judged live at one clock reading on this host."""

    def locate(self, cmd: LocateRepo) -> Path:
        """The located repository."""
        return self._root(cmd.repo_dir)

    def load_run(self, cmd: LoadRun) -> Mapping[str, object] | None:
        """The command's run in the located repository's project, or `None`."""
        return self._reader.load_run(self._root(cmd.repo_dir), cmd.run_id)

    def recorded_run(self, cmd: ReadRecordedRun) -> Mapping[str, object]:
        """The command's run as its events replay."""
        return self._reader.recorded_run(cmd.run_id)

    def open_checkpoint(self, cmd: ShowOpenCheckpoint) -> SavedEntry | None:
        """The command's newest open checkpoint, or `None`."""
        row = self._reader.latest_open_checkpoint(cmd.card_id, cmd.workflow)
        return None if row is None else saved_entry(row)

    def run_checkpoint(self, cmd: ShowRunCheckpoint) -> SavedEntry | None:
        """The command's run's newest checkpoint of its card, of reason `turn` only with `turn_only`, or `None`."""
        row = self._reader.latest_run_checkpoint(cmd.run_id, cmd.card_id, turn_only=cmd.turn_only)
        return None if row is None else saved_entry(row)

    def checkpoint_cards(self, cmd: ListCheckpointCards) -> tuple[tuple[str, str], ...]:
        """The command's run's checkpoint pairs."""
        return tuple(self._reader.checkpoint_cards(cmd.run_id))

    def live_claim(self, cmd: FindLiveClaim) -> ClaimEntry | None:
        """The command's first live conflict, or `None`."""
        found = self._reader.live_claim(self._root(cmd.repo_dir), cmd.keys, cmd.excluding, self._liveness())
        return None if found is None else ClaimEntry(found[0], holder_entry(found[1]))

    def live_lease(self, cmd: ShowLiveLease) -> HolderEntry | None:
        """The command's run's live lease, or `None`; the repository is located first."""
        self._root(cmd.repo_dir)
        row = self._reader.live_lease(cmd.run_id, self._liveness())
        return None if row is None else holder_entry(row)

    def pending_comments(self, cmd: PendingComments) -> tuple[QueuedEntry, ...]:
        """The command's pending comments, oldest first."""
        rows = self._reader.pending_comments(cmd.run_id, cmd.card_ids)
        return tuple(QueuedEntry(row.run_id, row.card_id, row.key, row.body, row.failed_attempts) for row in rows)
