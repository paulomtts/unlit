from typing import Protocol

from unlit.modules.workflow.domain.journal import PhaseRecord
from unlit.modules.workflow.domain.subtask import SubtaskFacts
from unlit.modules.workflow.domain.subtask_summary import SubtaskStatus


class StepJournal(Protocol):
    """Where a subtask's deterministic phases, and the subtask's own status, are recorded."""

    def record_phase(self, story_id: str, card_id: str, phase: PhaseRecord) -> None:
        """Record `phase` of the card `card_id` of the story `story_id`, replacing the earlier record of the phase of
        that name. `JournalBusy` when the journal gave up after its own retries (the write did not happen); any other
        error propagates."""
        ...

    def record_subtask(self, story_id: str, subtask: SubtaskFacts, status: SubtaskStatus) -> None:
        """Record `subtask` of the story `story_id` (its card id, branch, base branch and worktree, as `subtask` gives
        them) with `status`, replacing its earlier record. `JournalBusy` when the journal gave up after its own retries
        (the write did not happen); any other error propagates."""
        ...
