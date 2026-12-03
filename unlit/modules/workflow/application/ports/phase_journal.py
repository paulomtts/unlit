from typing import Protocol

from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord


class PhaseJournal(Protocol):
    """Where a card's phases, and the attempts at them, are recorded."""

    def record_phase(self, story_id: str, card_id: str, phase: PhaseRecord) -> None:
        """Record `phase` of the card `card_id` of the story `story_id`, replacing the earlier record of the phase of
        that name. `JournalBusy` when the journal gave up after its own retries; any other error propagates."""
        ...

    def record_attempt(self, story_id: str, card_id: str, phase_name: str, attempt: AttemptRecord) -> None:
        """Record `attempt` of the phase `phase_name` of the card `card_id` of the story `story_id`, replacing the
        earlier record with its number. `JournalBusy` when the journal gave up after its own retries; any other error
        propagates."""
        ...
