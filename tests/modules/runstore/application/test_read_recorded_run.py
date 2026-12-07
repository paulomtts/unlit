"""Use case: read a run as its events last recorded it."""
import pytest

from tests.fakes.fake_run_reads import FakeRunReads
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import ReadRecordedRun, RecordedUnreadable, RunRecorded
from unlit.modules.runstore.domain.errors import JournalError, RefusedValueError

WHEN = ReadRecordedRun("r1")


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FakeRunReads({"recorded_run": {"id": "r1"}}), WHEN, RunRecorded({"id": "r1"}), id="recorded"),
    pytest.param(
        FakeRunReads(raises={"recorded_run": JournalError("run 'r1' has no events")}),
        WHEN,
        RecordedUnreadable("JournalError: run 'r1' has no events"),
        id="unreadable",
    ),
    pytest.param(
        FakeRunReads(raises={"recorded_run": RefusedValueError("ValueError", "bad line")}),
        WHEN,
        RecordedUnreadable("ValueError: bad line"),
        id="unreadable value",
    ),
])
def test_read_recorded_run_result(given, when, then):
    assert controller(reads=given).read_recorded_run(when) == then
