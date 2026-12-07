"""Use case: count a failed post of a queued board comment."""
import pytest

from tests.fakes.fake_run_holds import FakeRunHolds
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import FailureCounted, RecordCommentFailure, RecordRefused
from unlit.modules.runstore.domain.errors import NoRunOpenError

NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
WHEN = RecordCommentFailure("k1")


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FakeRunHolds({"record_comment_failure": 2}), WHEN, FailureCounted(2, 3), id="counted"),
    pytest.param(FakeRunHolds(), WHEN, FailureCounted(0, 3), id="unknown key"),
    pytest.param(
        FakeRunHolds(raises={"record_comment_failure": NoRunOpenError()}), WHEN, RecordRefused("NoRunOpenError", NO_RUN),
        id="refused no run",
    ),
])
def test_record_comment_failure_result(given, when, then):
    assert controller(holds=given).record_comment_failure(when) == then
