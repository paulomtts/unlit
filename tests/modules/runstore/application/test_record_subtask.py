"""Use case: record one subtask of the run this process holds, without its phases."""
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.application.ports.run_journal import RunJournal
from unlit.modules.runstore.contract import Recorded, RecordRefused, RecordSubtask, SubtaskEntry
from unlit.modules.runstore.domain.errors import NoRunOpenError, StoreBusyError

ENTRY = SubtaskEntry("4957ac74", "m13/task-add-gateverdict-and-the-4957ac74", "m13/story-base", "escalated", Path("/w"))
BUSY = StoreBusyError("record_subtask", 5, 10.0)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(None, RecordSubtask("223f9973", ENTRY), Recorded(), id="recorded"),
    pytest.param(BUSY, RecordSubtask("223f9973", ENTRY), RecordRefused("StoreBusyError", str(BUSY)), id="refused busy"),
    pytest.param(
        NoRunOpenError(), RecordSubtask("223f9973", ENTRY), RecordRefused("NoRunOpenError", NO_RUN), id="refused no run",
    ),
])
def test_record_subtask_result(given, when, then):
    journal = Mock(spec=RunJournal)
    journal.record_subtask.side_effect = given
    result = controller(journal=journal).record_subtask(when)
    assert (result, journal.record_subtask.call_args_list) == (then, [call("223f9973", ENTRY)])


def test_a_value_error_from_the_journal_propagates():
    journal = Mock(spec=RunJournal)
    journal.record_subtask.side_effect = ValueError("not a status")
    with pytest.raises(ValueError, match="not a status"):
        controller(journal=journal).record_subtask(RecordSubtask("223f9973", ENTRY))
