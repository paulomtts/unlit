"""Unit: `ClosedRunJournal` refuses every write: the process holds no run."""
from datetime import UTC, datetime

import pytest

from unlit.modules.runstore.adapters.closed_run_journal import ClosedRunJournal
from unlit.modules.runstore.domain.errors import NoRunOpenError
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry

NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
PHASE = PhaseEntry("verify", "deterministic", "started", datetime(2026, 9, 30, tzinfo=UTC), None, None)
SUBTASK = SubtaskEntry("4957ac74", "m13/task-add-gateverdict-and-the-4957ac74", "m13/story-base", "done", None)
CHECKPOINT = CheckpointEntry("floors", "d1", "turn", {"name": "a"}, datetime(2026, 9, 26, tzinfo=UTC), None)


@pytest.mark.parametrize("write", [
    pytest.param(lambda journal: journal.record_phase("223f9973", "4957ac74", PHASE), id="a phase"),
    pytest.param(lambda journal: journal.record_subtask("223f9973", SUBTASK), id="a subtask"),
    pytest.param(lambda journal: journal.save_checkpoint("921ed349", CHECKPOINT), id="a checkpoint"),
])
def test_the_closed_journal_refuses_every_write(write):
    with pytest.raises(NoRunOpenError) as caught:
        write(ClosedRunJournal())
    assert str(caught.value) == NO_RUN
