"""Use case: count a failed post of a queued board comment."""
import pytest

from tests.fakes.edges import NOW, REPO
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    EnqueueComment,
    FailureCounted,
    HoldRun,
    RecordCommentFailure,
    Recorded,
    RecordRefused,
    ReleaseRun,
    RunHeld,
)

NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
WHEN = RecordCommentFailure("k1")


def _queue(runstore, queued, prior_failures):
    if queued:
        assert runstore.enqueue_comment(EnqueueComment("r1", "k1", "c1", NOW, "body")) == Recorded()
    for attempts in range(1, prior_failures + 1):
        assert runstore.record_comment_failure(RecordCommentFailure("k1")) == FailureCounted(attempts, 3)


def _record(runstore, given, when):
    held, queued, prior_failures = given
    if not held:
        return runstore.record_comment_failure(when)
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    try:
        _queue(runstore, queued, prior_failures)
        return runstore.record_comment_failure(when)
    finally:
        runstore.release_run(ReleaseRun(hold.token))


@pytest.mark.parametrize("given, when, then", [
    pytest.param((True, True, 1), WHEN, FailureCounted(2, 3), id="counted"),
    pytest.param((True, False, 0), WHEN, FailureCounted(0, 3), id="unknown key"),
    pytest.param((False, False, 0), WHEN, RecordRefused("NoRunOpenError", NO_RUN), id="refused no run"),
])
def test_record_comment_failure_result(given, when, then):
    assert _record(controller(runs=[RecordedRunSeed("r1")]), given, when) == then
