from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_outbox_records import FakeOutboxRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from unlit.modules.runs.application.logic.comments import compose_canceled, key
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import BoardLockError, RecordsRefusedError

RUN = "r1"
OTHER_RUN = "r2"
CARD = "card-476f1040"
REPO = Path("/w/repo")
START = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
NOW = datetime(2026, 12, 3, 13, 0, tzinfo=UTC)
BRANCH = "m12/task-x-476f1040"
RELAUNCH = "unlit run --milestone ms-21f4cf06"


class LeaseLost(BaseException):
    """A lost lease, as the store raises it: a `BaseException`, never caught as a failure."""


class Crash(Exception):
    """A crash between the post and the mark."""


@dataclass
class Rig:
    records: FakeOutboxRecords
    runs_board: FakeRunsBoard
    clock: FakeClock
    service: CommentOutboxService
    seeded: int = 0


def rig() -> Rig:
    runs_board = FakeRunsBoard()
    records = FakeOutboxRecords(witness=lambda: runs_board.board.lock_held, caller_holds=True)
    clock = FakeClock(NOW)
    return Rig(records, runs_board, clock, CommentOutboxService(records, runs_board, clock))


def at(minutes: int) -> datetime:
    return START + timedelta(minutes=minutes)


def comment(card_id: str, event: str, run_id: str = RUN) -> Comment:
    comment_key = key(run_id, card_id, event)
    return Comment(card_id=card_id, key=comment_key, body=f"unlit · {event} · run {run_id}\nunlit-key: {comment_key}")


def legacy_cancel(card_id: str) -> Comment:
    comment_key = key(RUN, card_id, "cancelled")
    body = "\n".join([f"unlit · cancelled · run {RUN}", f"branch: {BRANCH}", f"relaunch: `{RELAUNCH}`",
                      f"unlit-key: {comment_key}"])
    return Comment(card_id=card_id, key=comment_key, body=body)


def current_cancel(card_id: str) -> Comment:
    return compose_canceled(run_id=RUN, card_id=card_id, before_phase=None, branch=BRANCH, relaunch=RELAUNCH)


def cards(*card_ids: str) -> Callable[[Rig], None]:
    def seed(each: Rig) -> None:
        for card_id in card_ids:
            each.runs_board.board.add_card(card_id, card_id=card_id)
    return seed


def queued(queued_comment: Comment, minutes: int, run_id: str = RUN) -> Callable[[Rig], None]:
    def seed(each: Rig) -> None:
        each.service.enqueue(queued_comment, run_id=run_id, now=at(minutes))
    return seed


def on_board(card_id: str, body: str, comment_id: str) -> Callable[[Rig], None]:
    def seed(each: Rig) -> None:
        each.runs_board.board.add_comment(card_id, body, comment_id=comment_id)
    return seed


def down(each: Rig) -> None:
    each.runs_board.down = True


def failing(card_id: str) -> Callable[[Rig], None]:
    def seed(each: Rig) -> None:
        each.runs_board.failing.add(card_id)
    return seed


def lock_refused(kind: str) -> Callable[[Rig], None]:
    def seed(each: Rig) -> None:
        each.runs_board.lock_error = BoardLockError(f"the board lock was not taken ({kind})", kind=kind)
    return seed


def failures(record_key: str, count: int) -> Callable[[Rig], None]:
    def seed(each: Rig) -> None:
        for _ in range(count):
            each.records.record_comment_failure(record_key)
        each.records.calls.clear()
    return seed


def built(*steps: Callable[[Rig], None]) -> Rig:
    each = rig()
    for step in steps:
        step(each)
    each.seeded = len(each.runs_board.board.comments)
    return each


def outcome(each: Rig, warnings: list[str]) -> tuple:
    """What a flush left: its warnings, the board's writes, and each row's key, state, failures and comment id, an id
    the flush's own post made written as `NEW`."""
    added = {stored.id for stored in each.runs_board.board.comments[each.seeded:]}
    rows = [(row.key, row.state, row.failed_attempts, NEW if row.comment_id in added else row.comment_id)
            for row in each.records.rows.values()]
    return warnings, each.runs_board.board.writes, rows


A = comment("card-a", "done")
B = comment("card-b", "done")
C = comment("card-c", "done")
OTHER = comment("card-a", "done", run_id=OTHER_RUN)
DOWN = "the board is down"
NEW = "new"


def posted(posted_comment: Comment) -> tuple[str, str, str, str]:
    return ("comment_add", posted_comment.card_id, posted_comment.body, "unlit")


def will_retry(failed: Comment, attempt: int, error: str) -> str:
    return (f"board comment {failed.key} on card {failed.card_id} not posted (attempt {attempt} of 3), will retry:"
            f" {error}")


def abandoned(failed: Comment, attempts: int, error: str) -> str:
    return f"board comment {failed.key} on card {failed.card_id} abandoned after {attempts} failed attempts: {error}"


ROWS = [
    pytest.param((cards("card-a", "card-b", "card-c"), queued(B, 2), queued(C, 3), queued(A, 1)), {},
                 ([], [posted(A), posted(B), posted(C)], [(B.key, "posted", 0, NEW), (C.key, "posted", 0, NEW),
                                                          (A.key, "posted", 0, NEW)]),
                 id="pending comments are posted oldest first as unlit"),
    pytest.param((cards("card-a", "card-b"), queued(A, 0), queued(B, 1)), {"run_id": RUN, "card_ids": ["card-b"]},
                 ([], [posted(B)], [(A.key, "pending", 0, None), (B.key, "posted", 0, NEW)]),
                 id="the card filter keeps only the cards named"),
    pytest.param((cards("card-a"), queued(A, 0), queued(OTHER, 1, run_id=OTHER_RUN)), {"run_id": OTHER_RUN},
                 ([], [posted(OTHER)], [(A.key, "pending", 0, None), (OTHER.key, "posted", 0, NEW)]),
                 id="the run filter keeps only that run's comments"),
    pytest.param((cards("card-a"), queued(A, 0)), {"card_ids": []},
                 ([], [], [(A.key, "pending", 0, None)]),
                 id="an empty card filter posts nothing"),
    pytest.param((cards("card-a"), queued(A, 0), on_board("card-a", A.body + "\n\n  ", "c-prior")), {},
                 ([], [], [(A.key, "posted", 0, "c-prior")]),
                 id="a comment already posted with trailing whitespace is reused"),
    pytest.param((cards(CARD), queued(current_cancel(CARD), 0), on_board(CARD, legacy_cancel(CARD).body, "c-legacy")),
                 {}, ([], [], [(current_cancel(CARD).key, "posted", 0, "c-legacy")]),
                 id="a legacy cancel comment already on the board is reused"),
    pytest.param((cards("card-a"), queued(A, 0), on_board("card-a", A.body + "\nunlit-key: r1/card-a/other", "c-other"),
                  on_board("card-a", f"see unlit-key: {A.key} quoted\nthanks", "c-quote")), {},
                 ([], [posted(A)], [(A.key, "posted", 0, NEW)]),
                 id="a comment ending in another key or quoting the marker is not a match"),
    pytest.param((cards("card-a"), queued(A, 0), on_board("card-a", A.body, "c-first"),
                  on_board("card-a", A.body, "c-second")), {},
                 ([], [], [(A.key, "posted", 0, "c-first")]),
                 id="the first matching comment wins"),
    pytest.param((cards("card-a", "card-b"), queued(A, 0), queued(B, 1), down), {},
                 ([will_retry(A, 1, DOWN), will_retry(B, 1, DOWN)], [],
                  [(A.key, "pending", 1, None), (B.key, "pending", 1, None)]),
                 id="a board that is down leaves every comment pending with one warning each"),
    pytest.param((cards("card-a"), queued(A, 0), failures(A.key, 2), down), {},
                 ([abandoned(A, 3, DOWN)], [], [(A.key, "abandoned", 3, None)]),
                 id="the third failure abandons the comment with one warning"),
    pytest.param((cards("card-a"), queued(A, 0), failures(A.key, 3)), {},
                 ([], [], [(A.key, "abandoned", 3, None)]),
                 id="an abandoned comment is never posted"),
    pytest.param((cards("card-a", "card-b"), queued(A, 0), queued(B, 1), failing("card-a")), {},
                 ([will_retry(A, 1, "card card-a is failing")], [posted(B)],
                  [(A.key, "pending", 1, None), (B.key, "posted", 0, NEW)]),
                 id="one failing card does not block the others"),
    pytest.param((cards("card-b"), queued(A, 0), queued(B, 1)), {},
                 ([will_retry(A, 1, "no entity with id card-a")], [posted(B)],
                  [(A.key, "pending", 1, None), (B.key, "posted", 0, NEW)]),
                 id="a card gone from the board is a counted failure"),
    pytest.param((cards("card-a"), queued(A, 0), lock_refused("LockTimeoutError")), {},
                 ([will_retry(A, 1, "the board lock was not taken (LockTimeoutError)")], [],
                  [(A.key, "pending", 1, None)]),
                 id="a board lock timeout is a counted board failure"),
    pytest.param((cards("card-a"), queued(A, 0), lock_refused("OSError")), {},
                 ([will_retry(A, 1, "the board lock was not taken (OSError)")], [], [(A.key, "pending", 1, None)]),
                 id="a refused board lock is a counted board failure"),
]


@pytest.mark.parametrize("given, when, then", ROWS)
def test_flush(given, when, then):
    each = built(*given)
    assert outcome(each, each.service.flush(REPO, **when)) == then


def test_enqueue_queues_one_pending_row_per_key():
    each = built(queued(A, 0))
    each.service.enqueue(Comment(card_id=A.card_id, key=A.key, body="another body"), run_id=RUN, now=at(1))
    assert [(row.key, row.body, row.state, row.queued_at) for row in each.records.rows.values()] == [
        (A.key, A.body, "pending", at(0))]


def test_a_legacy_queued_cancel_comment_is_not_queued_again():
    each = built(queued(legacy_cancel(CARD), 0))
    each.service.enqueue(current_cancel(CARD), run_id=RUN, now=at(1))
    assert [(row.key, row.body) for row in each.records.rows.values()] == [(current_cancel(CARD).key,
                                                                           legacy_cancel(CARD).body)]


@pytest.mark.parametrize("error", [
    pytest.param(LeaseLost("taken over by t2"), id="a lost lease"),
    pytest.param(RecordsRefusedError("StoreBusyError", "the store stayed busy"), id="a store refusal"),
])
def test_enqueue_on_a_refusing_store_raises_and_writes_no_row(error):
    each = rig()
    each.records.errors["enqueue_comment"] = [error]
    with pytest.raises(type(error)) as raised:
        each.service.enqueue(A, run_id=RUN, now=at(0))
    assert (raised.value, each.records.rows) == (error, {})


def test_each_posted_comment_is_marked_with_its_id_and_the_clock_s_now():
    each = built(cards("card-a", "card-b"), queued(A, 0), queued(B, 1))
    each.service.flush(REPO)
    ids = [stored.id for stored in each.runs_board.board.comments]
    marked = [(row.comment_id, row.posted_at) for row in each.records.rows.values()]
    assert (marked, each.clock.reads) == ([(ids[0], NOW), (ids[1], NOW)], 2)


def test_flush_calls_the_board_only_under_its_write_lock_once_per_row():
    each = built(cards("card-a", "card-b"), queued(A, 0), queued(B, 1))
    each.service.flush(REPO)
    fake = each.runs_board.board
    assert fake.calls == [("comment_list", True), ("comment_add", True)] * 2
    assert (fake.lock_entries, fake.lock_dirs, fake.call_dirs, fake.lock_held) == (2, [REPO, REPO], [REPO] * 4, False)


def test_flush_with_nothing_pending_never_touches_the_board():
    each = built(cards("card-a"))
    fake = each.runs_board.board
    assert each.service.flush(REPO) == []
    assert (fake.calls, fake.lock_entries, fake.lock_dirs, each.clock.reads) == ([], 0, [], 0)


def test_a_board_lock_timeout_reaches_no_board_operation():
    each = built(cards("card-a"), queued(A, 0), lock_refused("LockTimeoutError"))
    each.service.flush(REPO)
    fake = each.runs_board.board
    assert (fake.calls, fake.lock_entries, fake.lock_held) == ([], 0, False)


def test_a_failure_is_counted_after_the_lock_is_left():
    each = built(cards("card-a", "card-b"), queued(A, 0), queued(B, 1), failing("card-a"))
    each.service.flush(REPO)
    settled = [(name, witnessed) for name, _key, witnessed in each.records.calls
               if name in ("record_comment_failure", "mark_comment_posted")]
    assert settled == [("record_comment_failure", False), ("mark_comment_posted", True)]


def test_a_crash_between_post_and_mark_never_double_posts():
    each = built(cards("card-a"), queued(A, 0))
    each.records.errors["mark_comment_posted"] = [Crash("died before marking")]
    with pytest.raises(Crash):
        each.service.flush(REPO)
    first = [stored.id for stored in each.runs_board.board.comments]
    after_crash = ([(row.state, row.failed_attempts) for row in each.records.rows.values()],
                   each.runs_board.board.lock_held)
    assert (len(first), after_crash) == (1, ([("pending", 0)], False))
    assert each.service.flush(REPO) == []
    assert ([(row.state, row.comment_id) for row in each.records.rows.values()], each.runs_board.board.writes) == (
        [("posted", first[0])], [posted(A)])


def test_board_down_leaves_rows_pending_then_posts_them_later():
    each = built(cards("card-a", "card-b"), queued(A, 0), queued(B, 1), down)
    assert len(each.service.flush(REPO)) == 2
    each.runs_board.down = False
    assert each.service.flush(REPO) == []
    assert ([(row.state, row.failed_attempts) for row in each.records.rows.values()], each.runs_board.board.writes) == (
        [("posted", 1), ("posted", 1)], [posted(A), posted(B)])


def test_three_failures_abandon_a_row_with_one_warning_each_flush():
    each = built(cards("card-a"), queued(A, 0), down)
    warnings = [each.service.flush(REPO) for _ in range(3)]
    each.runs_board.down = False
    after = each.service.flush(REPO)
    assert warnings == [[will_retry(A, 1, DOWN)], [will_retry(A, 2, DOWN)], [abandoned(A, 3, DOWN)]]
    assert (after, each.runs_board.board.calls, each.runs_board.board.writes) == ([], [], [])


def test_a_lost_lease_while_marking_propagates_and_counts_no_failure():
    each = built(cards("card-a"), queued(A, 0))
    each.records.errors["mark_comment_posted"] = [LeaseLost("taken over by t2")]
    with pytest.raises(LeaseLost):
        each.service.flush(REPO)
    assert ([(row.state, row.failed_attempts) for row in each.records.rows.values()],
            each.runs_board.board.lock_held) == ([("pending", 0)], False)


def test_a_store_refusal_while_reading_propagates_before_the_board_is_touched():
    each = built(cards("card-a"), queued(A, 0))
    each.records.errors["pending_comments"] = [RecordsRefusedError("NoRunOpenError", "no run is open")]
    with pytest.raises(RecordsRefusedError, match="NoRunOpenError: no run is open"):
        each.service.flush(REPO)
    assert (each.runs_board.board.calls, each.runs_board.board.lock_dirs) == ([], [])


def test_a_store_refusal_while_marking_propagates_and_counts_no_failure():
    each = built(cards("card-a"), queued(A, 0))
    each.records.errors["mark_comment_posted"] = [RecordsRefusedError("StoreBusyError", "the store stayed busy")]
    with pytest.raises(RecordsRefusedError, match="StoreBusyError: the store stayed busy"):
        each.service.flush(REPO)
    assert ([(row.state, row.failed_attempts) for row in each.records.rows.values()],
            each.runs_board.board.lock_held) == ([("pending", 0)], False)
