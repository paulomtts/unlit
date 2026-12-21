"""Use case: list the pending board comments."""
import pytest

from tests.fakes.edges import NOW, REPO
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store
from unlit.modules.runstore.contract import (
    CommentsPending,
    EnqueueComment,
    HoldRun,
    PendingComments,
    QueuedEntry,
    ReadRefused,
    Recorded,
    ReleaseRun,
    RunHeld,
)

WHEN = PendingComments("r1", ("c1",))


def _queue(runstore, run_id, queued):
    hold = runstore.hold_run(HoldRun(REPO, run_id))
    assert isinstance(hold, RunHeld), hold
    try:
        for key, card_id, body in queued:
            assert runstore.enqueue_comment(EnqueueComment(run_id, key, card_id, NOW, body)) == Recorded()
    finally:
        runstore.release_run(ReleaseRun(hold.token))


def _runstore(queued, newer):
    runstore = controller(runs=[RecordedRunSeed("r1")])
    if queued:
        _queue(runstore, "r1", queued)
    if newer:
        newer_store()
    return runstore


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        ((("k1", "c1", "hello"),), False),
        WHEN,
        CommentsPending((QueuedEntry("r1", "c1", "k1", "hello", 0),)),
        id="pending",
    ),
    pytest.param(((), False), WHEN, CommentsPending(()), id="none"),
    pytest.param(((), True), WHEN, ReadRefused("StoreSchemaError", NEWER_REFUSAL), id="refused"),
])
def test_pending_comments_result(given, when, then):
    assert _runstore(*given).pending_comments(when) == then


def test_the_filters_are_sent_as_given() -> None:
    runstore = controller(runs=[RecordedRunSeed("r1"), RecordedRunSeed("r2")])
    _queue(runstore, "r1", (("k1", "c1", "one"), ("k2", "c2", "two")))
    _queue(runstore, "r2", (("k3", "c1", "three"),))
    assert runstore.pending_comments(WHEN) == CommentsPending((QueuedEntry("r1", "c1", "k1", "one", 0),))
