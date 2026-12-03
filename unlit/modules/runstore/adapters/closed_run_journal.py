from unlit.modules.runstore.contract import PhaseEntry, SubtaskEntry
from unlit.modules.runstore.domain.errors import NoRunOpenError


class ClosedRunJournal:
    """`RunJournal` of a process that holds no run: every write raises `NoRunOpenError`."""

    def record_phase(self, story_id: str, card_id: str, phase: PhaseEntry) -> None:
        """Raises `NoRunOpenError`; nothing is written."""
        raise NoRunOpenError()

    def record_subtask(self, story_id: str, subtask: SubtaskEntry) -> None:
        """Raises `NoRunOpenError`; nothing is written."""
        raise NoRunOpenError()
