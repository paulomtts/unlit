"""Use cases: record the run, a story, a subtask row and an attempt of the run this process holds."""
import pytest

from tests.fakes.fake_run_holds import FakeRunHolds
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import RecordAttempt, Recorded, RecordRefused, RecordRun, RecordStory, RecordSubtaskRow
from unlit.modules.runstore.domain.errors import NoRunOpenError, StoreBusyError

BUSY = StoreBusyError("record_run", 5, 10.0)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
RUN = {"id": "r1"}
STORY = {"card_id": "s1"}
SUBTASK = {"card_id": "c1"}
ATTEMPT = {"n": 1}
CONTROLLER_METHOD = {
    RecordRun: "record_run",
    RecordStory: "record_story",
    RecordSubtaskRow: "record_subtask_row",
    RecordAttempt: "record_attempt",
}
WRITES = [
    pytest.param(RecordRun(RUN), "record_run", (RUN,), id="run"),
    pytest.param(RecordStory(STORY), "record_story", (STORY,), id="story"),
    pytest.param(RecordSubtaskRow("s1", SUBTASK), "record_subtask_row", ("s1", SUBTASK), id="subtask row"),
    pytest.param(
        RecordAttempt("s1", "c1", "explore", ATTEMPT), "record_attempt", ("s1", "c1", "explore", ATTEMPT), id="attempt"
    ),
]


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FakeRunHolds(), RecordRun(RUN), Recorded(), id="recorded run"),
    pytest.param(FakeRunHolds(), RecordStory(STORY), Recorded(), id="recorded story"),
    pytest.param(FakeRunHolds(), RecordSubtaskRow("s1", SUBTASK), Recorded(), id="recorded subtask row"),
    pytest.param(FakeRunHolds(), RecordAttempt("s1", "c1", "explore", ATTEMPT), Recorded(), id="recorded attempt"),
    pytest.param(
        FakeRunHolds(raises={"record_run": BUSY}), RecordRun(RUN), RecordRefused("StoreBusyError", str(BUSY)),
        id="refused busy",
    ),
    pytest.param(
        FakeRunHolds(raises={"record_run": NoRunOpenError()}), RecordRun(RUN), RecordRefused("NoRunOpenError", NO_RUN),
        id="refused no run",
    ),
    pytest.param(
        FakeRunHolds(raises={"record_story": NoRunOpenError()}), RecordStory(STORY),
        RecordRefused("NoRunOpenError", NO_RUN), id="refused no run story",
    ),
    pytest.param(
        FakeRunHolds(raises={"record_subtask_row": BUSY}), RecordSubtaskRow("s1", SUBTASK),
        RecordRefused("StoreBusyError", str(BUSY)), id="refused busy subtask row",
    ),
    pytest.param(
        FakeRunHolds(raises={"record_attempt": NoRunOpenError()}), RecordAttempt("s1", "c1", "explore", ATTEMPT),
        RecordRefused("NoRunOpenError", NO_RUN), id="refused no run attempt",
    ),
])
def test_record_row_result(given, when, then):
    assert getattr(controller(holds=given), CONTROLLER_METHOD[type(when)])(when) == then


@pytest.mark.parametrize("when, port, sent", WRITES)
def test_each_row_is_written_as_given(when, port, sent) -> None:
    holds = FakeRunHolds()
    getattr(controller(holds=holds), CONTROLLER_METHOD[type(when)])(when)
    assert holds.called(port) == [sent]
