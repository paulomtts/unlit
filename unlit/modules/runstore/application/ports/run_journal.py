from typing import Protocol

from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry


class RunJournal(Protocol):
    """Where the records of the run this process holds are written."""

    def record_phase(self, story_id: str, card_id: str, phase: PhaseEntry) -> None:
        """Write `phase` of the card `card_id` in the story `story_id`, replacing the phase of that name.
        `StoreBusyError` when the store gave up after its retries, `NoRunOpenError` when there is no run to record into;
        anything else propagates."""
        ...

    def record_subtask(self, story_id: str, subtask: SubtaskEntry) -> None:
        """Write `subtask` of the story `story_id`, without its phases, replacing the subtask of that card.
        `StoreBusyError` when the store gave up after its retries, `NoRunOpenError` when there is no run to record into;
        anything else propagates."""
        ...

    def save_checkpoint(self, card_id: str, checkpoint: CheckpointEntry) -> None:
        """Write `checkpoint` as the next checkpoint of the card `card_id`, with its floor when it has one.
        `StoreBusyError` when the store gave up after its retries, `NoRunOpenError` when there is no run to record into;
        anything else propagates."""
        ...
