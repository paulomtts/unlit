from unlit.modules.runstore.application.ports.run_journal import RunJournal
from unlit.modules.runstore.contract import RecordPhase, RecordSubtask, SaveCheckpoint


class JournalService:
    """Writes the records of the run this process holds."""

    def __init__(self, journal: RunJournal) -> None:
        self._journal = journal

    def record_phase(self, cmd: RecordPhase) -> None:
        """Write the command's phase; the journal's errors propagate."""
        self._journal.record_phase(cmd.story_id, cmd.card_id, cmd.phase)

    def record_subtask(self, cmd: RecordSubtask) -> None:
        """Write the command's subtask; the journal's errors propagate."""
        self._journal.record_subtask(cmd.story_id, cmd.subtask)

    def save_checkpoint(self, cmd: SaveCheckpoint) -> None:
        """Write the command's checkpoint; the journal's errors propagate."""
        self._journal.save_checkpoint(cmd.card_id, cmd.checkpoint)
