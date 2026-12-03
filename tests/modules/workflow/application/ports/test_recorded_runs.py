import pytest

from tests.fakes.fake_recorded_runs import FakeRecordedRuns
from unlit.modules.workflow.application.ports.recorded_runs import RecordedRuns
from unlit.modules.workflow.domain.errors import RecordedRunUnreadable
from unlit.modules.workflow.domain.journal import RecordedRun

RUN = RecordedRun("r0", ())
UNREADABLE = RecordedRunUnreadable("JournalError: the events of run 'r0' cannot be decoded")


def test_a_known_run_is_answered_and_the_read_recorded():
    port: RecordedRuns = FakeRecordedRuns({"r0": RUN})

    assert (port.read("r0"), port.calls) == (RUN, ["r0"])


@pytest.mark.parametrize("runs, run_id, reason", [
    pytest.param({"r0": UNREADABLE}, "r0", "JournalError: the events of run 'r0' cannot be decoded",
                 id="a scripted error is raised"),
    pytest.param({"r0": RUN}, "r9", "LookupError: run 'r9' has no events", id="an unknown id is a run with no events"),
])
def test_an_unreadable_run_raises(runs, run_id, reason):
    port: RecordedRuns = FakeRecordedRuns(runs)

    with pytest.raises(RecordedRunUnreadable) as caught:
        port.read(run_id)

    assert (caught.value.reason, port.calls) == (reason, [run_id])
