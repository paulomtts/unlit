"""Use case: record one phase of a subtask of the run this process holds."""
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock, call

import pytest

from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.application.ports.run_journal import RunJournal
from unlit.modules.runstore.contract import PhaseEntry, Recorded, RecordPhase, RecordRefused
from unlit.modules.runstore.domain.errors import NoRunOpenError, StoreBusyError

AT = datetime(2026, 9, 30, tzinfo=UTC)
ENTRY = PhaseEntry("verify", "deterministic", "failed", AT, AT + timedelta(seconds=5), "ValueError: gate blew up")
BUSY = StoreBusyError("record_phase", 5, 10.0)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(None, RecordPhase("223f9973", "4957ac74", ENTRY), Recorded(), id="recorded"),
    pytest.param(
        BUSY, RecordPhase("223f9973", "4957ac74", ENTRY), RecordRefused("StoreBusyError", str(BUSY)), id="refused busy",
    ),
    pytest.param(
        NoRunOpenError(), RecordPhase("223f9973", "4957ac74", ENTRY), RecordRefused("NoRunOpenError", NO_RUN),
        id="refused no run",
    ),
])
def test_record_phase_result(given, when, then):
    journal = Mock(spec=RunJournal)
    journal.record_phase.side_effect = given
    result = controller(journal=journal).record_phase(when)
    assert (result, journal.record_phase.call_args_list) == (then, [call("223f9973", "4957ac74", ENTRY)])


def test_a_value_error_from_the_journal_propagates():
    journal = Mock(spec=RunJournal)
    journal.record_phase.side_effect = ValueError("not a status")
    with pytest.raises(ValueError, match="not a status"):
        controller(journal=journal).record_phase(RecordPhase("223f9973", "4957ac74", ENTRY))
