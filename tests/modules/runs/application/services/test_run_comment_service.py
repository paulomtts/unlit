from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_outbox_records import FakeOutboxRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import BoardLockError

REPO = Path("/w/repo")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
RUN_ID = "20260930T080030Z-0000000a"
OTHER_RUN = "20260930T075900Z-0000beef"
TOKEN = "lease-token"
CARD, OTHER_CARD = "card-1", "card-2"
KEY = f"{RUN_ID}/{CARD}/done"
BODY = f"unlit · done · run {RUN_ID}\nbranch: m3/a\nunlit-key: {KEY}"
COMMENT = Comment(card_id=CARD, key=KEY, body=BODY)
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")


def a_poster() -> tuple[RunCommentService, FakeOutboxRecords, FakeRunsBoard]:
    board = FakeRunsBoard()
    board.board.add_card("card one", card_id=CARD)
    board.board.add_card("card two", card_id=OTHER_CARD)
    outbox = FakeOutboxRecords(caller_holds=True)
    clock = FakeClock(NOW)
    return RunCommentService(CommentOutboxService(outbox, board, clock), clock, RUN_ID, TOKEN), outbox, board


def test_the_poster_keeps_its_run_and_token_and_construction_touches_nothing():
    poster, outbox, board = a_poster()

    assert (poster.run_id, poster.token, outbox.calls, board.board.writes) == (RUN_ID, TOKEN, [], [])


def test_post_queues_under_the_run_at_the_clocks_now_then_flushes_only_its_card():
    poster, outbox, board = a_poster()
    outbox.enqueue_comment(run_id=RUN_ID, card_id=OTHER_CARD, key="other", body="on the other card", now=NOW)

    warnings = poster.post(COMMENT, REPO)

    row = outbox.rows[KEY]
    assert (warnings, row.run_id, row.queued_at, row.state, outbox.rows["other"].state) == (
        [], RUN_ID, NOW, "posted", "pending",
    )
    assert board.board.writes == [("comment_add", CARD, BODY, "unlit")]
    assert BODY.splitlines()[-1] == f"unlit-key: {KEY}"


def test_a_board_refusal_is_one_warning_and_the_comment_stays_pending():
    poster, outbox, board = a_poster()
    board.lock_error = LOCK_BUSY

    warnings = poster.post(COMMENT, REPO)

    assert (warnings, outbox.rows[KEY].state, board.board.writes) == (
        [f"board comment {KEY} on card {CARD} not posted (attempt 1 of 3), will retry: the board lock is busy"],
        "pending",
        [],
    )


def test_a_flush_failing_other_than_on_the_board_propagates():
    poster, outbox, _board = a_poster()
    failure = RuntimeError("the outbox is gone")
    outbox.errors["pending_comments"] = [failure]

    with pytest.raises(RuntimeError) as caught:
        poster.post(COMMENT, REPO)

    assert (caught.value, outbox.rows[KEY].state) == (failure, "pending")


def test_a_leftover_row_of_an_earlier_run_on_the_same_card_is_posted_by_the_same_call():
    poster, outbox, board = a_poster()
    outbox.enqueue_comment(
        run_id=OTHER_RUN, card_id=CARD, key="leftover", body="left over", now=NOW - timedelta(hours=1),
    )

    warnings = poster.post(COMMENT, REPO)

    assert (warnings, [write[2] for write in board.board.writes]) == ([], ["left over", BODY])
