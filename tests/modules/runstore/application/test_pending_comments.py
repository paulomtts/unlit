"""Use case: list the pending board comments."""
import pytest

from tests.fakes.fake_run_reads import FakeRunReads
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.contract import CommentsPending, PendingComments, QueuedEntry, ReadRefused
from unlit.modules.runstore.domain.comment_row import CommentRow
from unlit.modules.runstore.domain.errors import StoreBusyError

BUSY = StoreBusyError("read", 1, 5.0)
WHEN = PendingComments("r1", ("c1",))


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        FakeRunReads({"pending_comments": [CommentRow("r1", "c1", "k1", "hello", "pending", None, 1)]}),
        WHEN,
        CommentsPending((QueuedEntry("r1", "c1", "k1", "hello", 1),)),
        id="pending",
    ),
    pytest.param(FakeRunReads(), WHEN, CommentsPending(()), id="none"),
    pytest.param(
        FakeRunReads(raises={"pending_comments": BUSY}), WHEN, ReadRefused("StoreBusyError", str(BUSY)), id="refused"
    ),
])
def test_pending_comments_result(given, when, then):
    assert controller(reads=given).pending_comments(when) == then


def test_the_filters_are_sent_as_given() -> None:
    reads = FakeRunReads()
    controller(reads=reads).pending_comments(WHEN)
    assert reads.called("pending_comments") == [("r1", ("c1",))]
