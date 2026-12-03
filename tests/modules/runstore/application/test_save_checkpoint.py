"""Use case: save one checkpoint of a subtask of the run this process holds."""
from datetime import UTC, datetime
from unittest.mock import Mock, call

import pytest

from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.application.ports.run_journal import RunJournal
from unlit.modules.runstore.contract import CheckpointEntry, FloorEntry, Recorded, RecordRefused, SaveCheckpoint
from unlit.modules.runstore.domain.errors import NoRunOpenError, StoreBusyError

CARD_ID = "921ed349"
AT = datetime(2026, 9, 26, tzinfo=UTC)
ENTRY = CheckpointEntry(
    "floors", "d1", "turn", {"name": "subtask-921ed349"}, AT, FloorEntry("explore", 0, "run-2026-09-26-02", 2)
)
BUSY = StoreBusyError("save_checkpoint", 5, 10.0)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(None, SaveCheckpoint(CARD_ID, ENTRY), Recorded(), id="recorded"),
    pytest.param(BUSY, SaveCheckpoint(CARD_ID, ENTRY), RecordRefused("StoreBusyError", str(BUSY)), id="refused busy"),
    pytest.param(
        NoRunOpenError(), SaveCheckpoint(CARD_ID, ENTRY), RecordRefused("NoRunOpenError", NO_RUN), id="refused no run",
    ),
])
def test_save_checkpoint_result(given, when, then):
    journal = Mock(spec=RunJournal)
    journal.save_checkpoint.side_effect = given
    result = controller(journal=journal).save_checkpoint(when)
    assert (result, journal.save_checkpoint.call_args_list) == (then, [call(CARD_ID, ENTRY)])


def test_a_type_error_from_the_journal_propagates():
    journal = Mock(spec=RunJournal)
    journal.save_checkpoint.side_effect = TypeError("Object of type set is not JSON serializable")
    with pytest.raises(TypeError, match="not JSON serializable"):
        controller(journal=journal).save_checkpoint(SaveCheckpoint(CARD_ID, ENTRY))
