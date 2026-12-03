from typing import Protocol

from unlit.modules.workflow.domain.checkpoint import CheckpointRecord


class CheckpointJournal(Protocol):
    """Where the checkpoints of a running subtask's agent are saved."""

    def save_checkpoint(self, card_id: str, checkpoint: CheckpointRecord) -> None:
        """Save `checkpoint` as the next checkpoint of the card `card_id` in the run this process holds. `JournalBusy`
        when the journal gave up after its own retries (nothing was written); any other error propagates."""
        ...
