import threading
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

import pytest

from tests.fakes.edges import DATA, REPO, SANDBOX
from tests.modules.runs.application.wired import CardSeed, RunSeed, Wired, a_lease_row, wired
from tests.modules.runs.builders import a_run
from unlit.modules.runs.application.logic.comments import compose_canceled, key
from unlit.modules.runs.application.ports.outbox_records import OutboxRecords
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runs.domain.outbox import PendingComment

RUN = "20261203T120000Z-0000000a"
OTHER_RUN = "20261203T115900Z-0000beef"
CARD = "card-476f1040"
START = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
NOW = datetime(2026, 12, 3, 13, 0, tzinfo=UTC)
BRANCH = "m12/task-x-476f1040"
RELAUNCH = "unlit run --milestone ms-21f4cf06"
ELSEWHERE = SANDBOX / "elsewhere"
BOARD_LOCK = "BOARD_LOCK"
TAKEN_OVER = LeaseHolder(run_id=RUN, pid=1, host="another-host", heartbeat_at=NOW)
LOST = f"this process lost the lease of run {RUN!r}: pid 1 on another-host holds it now"
NO_RUN = (
    "NoRunOpenError: this process holds no run to record into: a run's records are written by the process that runs it"
)


@dataclass
class Rig:
    """One test's program over `wired`, with the outbox service it builds. Rows are written with card titles: `real`
    puts each seeded title's card id in place of the title, `named` puts it back and writes each of `names` (a real
    text) as its label. `labels` names the board comments a step added before the flush; `where` is the folder the
    flush asks for."""

    w: Wired
    service: CommentOutboxService
    where: Path = REPO
    names: dict[str, str] = field(default_factory=dict)
    labels: dict[str, str] = field(default_factory=dict)

    def card(self, title: str) -> str:
        return self.w.ids.get(title, title)

    def real(self, text: str) -> str:
        for title, card_id in self.w.ids.items():
            text = text.replace(title, card_id)
        return text

    def named(self, text: str) -> str:
        for title, card_id in self.w.ids.items():
            text = text.replace(card_id, title)
        for real, name in self.names.items():
            text = text.replace(real, name)
        return text

    def translated(self, written: Comment) -> Comment:
        return Comment(card_id=self.card(written.card_id), key=self.real(written.key), body=self.real(written.body))


@dataclass(frozen=True)
class Cards:
    """The cards a rig seeds on the board, by title."""

    titles: tuple[str, ...]


Step = Callable[[Rig], None]


@contextmanager
def a_rig(*steps: Cards | Step) -> Iterator[Rig]:
    """A board in `REPO` holding the titles of every `Cards`, the runs `RUN` and `OTHER_RUN` recorded, the clock at
    `NOW`, and `RUN` held for the whole `with`; each other step applied in order."""
    titles = [title for step in steps if isinstance(step, Cards) for title in step.titles]
    recorded = [RunSeed(a_run().model_copy(update={"id": run_id, "repo_dir": REPO})) for run_id in (RUN, OTHER_RUN)]
    w = wired(cards=[CardSeed(title) for title in titles], recorded=recorded, now=NOW, initialized=True)
    ports = w.app.ports.runs
    ports.records.locate(REPO)
    each = Rig(w, CommentOutboxService(ports.outbox, ports.board, w.fakes.clock))
    with ports.records.hold(RUN, ()):
        for step in steps:
            if not isinstance(step, Cards):
                step(each)
        yield each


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


def cards(*titles: str) -> Cards:
    return Cards(titles)


def queued(queued_comment: Comment, minutes: int, run_id: str = RUN) -> Step:
    def seed(each: Rig) -> None:
        each.service.enqueue(each.translated(queued_comment), run_id=run_id, now=at(minutes))
    return seed


def on_board(title: str, body: str, label: str, author: str = "a person") -> Step:
    def seed(each: Rig) -> None:
        added = each.w.app.ports.runs.board.comment_add(each.card(title), each.real(body), author=author, repo_dir=REPO)
        each.labels[added] = label
    return seed


def down(each: Rig) -> None:
    ELSEWHERE.mkdir(exist_ok=True)
    each.where = ELSEWHERE


def lock_refused(each: Rig) -> None:
    with each.w.app.ports.runs.board.write_lock(REPO):
        pass
    [lock] = DATA.rglob("*.board.lock")
    lock.unlink()
    lock.mkdir()
    each.names[str(lock)] = BOARD_LOCK


def failures(record_key: str, count: int) -> Step:
    def seed(each: Rig) -> None:
        for _ in range(count):
            each.w.app.ports.runs.outbox.record_comment_failure(each.real(record_key))
    return seed


def lock_taken() -> bool:
    """Whether the board's write lock was ever taken: its lock file exists under `DATA`."""
    return any(DATA.rglob("*.board.lock"))


def rows(each: Rig) -> list[tuple]:
    """Each outbox row of the store, in the order queued: its key, state, failures, and comment id, an id a step put
    on the board written as its label and any other as `NEW`."""
    with each.w.app.run_store.connect() as connection:
        found = connection.execute(
            "SELECT key, state, failed_attempts, comment_id FROM board_comments ORDER BY rowid"
        ).fetchall()
    return [
        (each.named(row["key"]), row["state"], row["failed_attempts"],
         None if row["comment_id"] is None else each.labels.get(row["comment_id"], NEW))
        for row in found
    ]


def stored(each: Rig, *columns: str) -> list[tuple]:
    """The named columns of every outbox row, in the order queued; a `*_at` column read as a datetime, text named."""
    with each.w.app.run_store.connect() as connection:
        found = connection.execute(f"SELECT {', '.join(columns)} FROM board_comments ORDER BY rowid").fetchall()
    return [
        tuple(
            datetime.fromisoformat(row[column]) if column.endswith("_at") and row[column] is not None
            else each.named(row[column]) if isinstance(row[column], str) else row[column]
            for column in columns
        )
        for row in found
    ]


def board_posts(each: Rig) -> list[tuple[str, str, str, str]]:
    """Every comment on a seeded card that no step put there, in the order the board added them, as
    `("comment_add", title, body, author)`."""
    board = each.w.app.ports.runs.board
    added = [
        (UUID(found.id), title, found.body, found.author)
        for title, card_id in each.w.ids.items()
        for found in board.comment_list(card_id, repo_dir=REPO)
        if found.id not in each.labels
    ]
    return [("comment_add", title, each.named(body), author) for _, title, body, author in sorted(added)]


def outcome(each: Rig, warnings: list[str]) -> tuple:
    """What a flush left: its warnings, the comments it put on the board, and the outbox rows."""
    return [each.named(warning) for warning in warnings], board_posts(each), rows(each)


def raised_by(call: Callable[[], object]) -> BaseException:
    try:
        call()
    except BaseException as error:
        return error
    raise AssertionError("nothing was raised")


A = comment("card-a", "done")
B = comment("card-b", "done")
C = comment("card-c", "done")
OTHER = comment("card-a", "done", run_id=OTHER_RUN)
DOWN = f"no registered project at or above {ELSEWHERE}; run `unlit init` there"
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
    pytest.param((cards("card-a"), queued(A, 0),
                  on_board("card-a", A.body + f"\nunlit-key: {RUN}/card-a/other", "c-other"),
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
    pytest.param((cards("card-b"), queued(A, 0), queued(B, 1)), {},
                 ([will_retry(A, 1, "no entity with id card-a")], [posted(B)],
                  [(A.key, "pending", 1, None), (B.key, "posted", 0, NEW)]),
                 id="a card gone from the board is a counted failure"),
    pytest.param((cards("card-a"), queued(A, 0), lock_refused), {},
                 ([will_retry(A, 1, f"[Errno 21] Is a directory: '{BOARD_LOCK}'")], [], [(A.key, "pending", 1, None)]),
                 id="a refused board lock is a counted board failure"),
]


@pytest.mark.parametrize("given, when, then", ROWS)
def test_flush(given, when, then):
    with a_rig(*given) as each:
        asked = dict(when)
        if asked.get("card_ids") is not None:
            asked["card_ids"] = [each.card(title) for title in asked["card_ids"]]
        assert outcome(each, each.service.flush(each.where, **asked)) == then


def test_enqueue_queues_one_pending_row_per_key():
    with a_rig(queued(A, 0)) as each:
        each.service.enqueue(Comment(card_id=A.card_id, key=A.key, body="another body"), run_id=RUN, now=at(1))
        assert stored(each, "key", "body", "state", "created_at") == [(A.key, A.body, "pending", at(0))]


def test_a_legacy_queued_cancel_comment_is_not_queued_again():
    with a_rig(queued(legacy_cancel(CARD), 0)) as each:
        each.service.enqueue(current_cancel(CARD), run_id=RUN, now=at(1))
        assert stored(each, "key", "body") == [(current_cancel(CARD).key, legacy_cancel(CARD).body)]


@pytest.mark.parametrize("held, refused", [
    pytest.param(True, ("LeaseLostError", LOST), id="a lost lease"),
    pytest.param(False, ("RecordsRefusedError", NO_RUN), id="a store refusal"),
])
def test_enqueue_on_a_refusing_store_raises_and_writes_no_row(held, refused):
    def enqueue() -> None:
        each.service.enqueue(A, run_id=RUN, now=at(0))

    with a_rig() as each:
        if held:
            a_lease_row(each.w, TAKEN_OVER)
            error = raised_by(enqueue)
    if not held:
        error = raised_by(enqueue)
    assert ((type(error).__name__, str(error)), rows(each)) == (refused, [])


def test_each_posted_comment_is_marked_with_its_id_and_the_clock_s_now():
    with a_rig(cards("card-a", "card-b"), queued(A, 0), queued(B, 1)) as each:
        each.service.flush(REPO)
        board = each.w.app.ports.runs.board
        ids = [found.id for title in ("card-a", "card-b")
               for found in board.comment_list(each.card(title), repo_dir=REPO)]
        assert stored(each, "comment_id", "posted_at") == [(ids[0], NOW), (ids[1], NOW)]


def test_flush_calls_the_board_only_under_its_write_lock_once_per_row():
    with a_rig(cards("card-a", "card-b"), queued(A, 0), queued(B, 1)) as each:
        first = each.service.flush(REPO)
        again = each.service.flush(REPO)
        assert (first, again, board_posts(each), [row[1] for row in rows(each)], lock_taken()) == (
            [], [], [posted(A), posted(B)], ["posted", "posted"], True,
        )


def test_flush_with_nothing_pending_never_touches_the_board():
    with a_rig(cards("card-a")) as each:
        reads = each.w.fakes.clock.reads
        assert each.service.flush(REPO) == []
        assert (board_posts(each), rows(each), each.w.fakes.clock.reads, lock_taken()) == ([], [], reads, False)


def test_a_crash_between_post_and_mark_never_double_posts():
    with a_rig(cards("card-a"), queued(A, 0), on_board("card-a", A.body, "c-crashed", author="unlit")) as each:
        assert each.service.flush(REPO) == []
        assert (rows(each), board_posts(each), each.w.posts()) == (
            [(A.key, "posted", 0, "c-crashed")], [], {"card-a": [each.real(A.body)]},
        )


class BothRead:
    """The real outbox records `records`, whose `pending_comments` returns only once `parties` callers have read."""

    def __init__(self, records: OutboxRecords, parties: int) -> None:
        self._records = records
        self._barrier = threading.Barrier(parties, timeout=30)

    def __getattr__(self, name: str) -> object:
        return getattr(self._records, name)

    def pending_comments(self, run_id: str | None, card_ids: Sequence[str] | None) -> list[PendingComment]:
        found = self._records.pending_comments(run_id, card_ids)
        self._barrier.wait()
        return found


def test_two_story_runs_flushing_one_milestone_comment_at_once_post_it_once():
    milestone = comment("milestone", "done", run_id=OTHER_RUN)
    with a_rig(cards("milestone", "story-a", "story-b"), queued(milestone, 0, run_id=OTHER_RUN)) as each:
        ports = each.w.app.ports.runs
        records = BothRead(ports.outbox, 2)
        flushes = {story: CommentOutboxService(records, ports.board, each.w.fakes.clock) for story in ("story-a", "story-b")}
        warnings: dict[str, list[str]] = {}

        def flush(story: str) -> None:
            warnings[story] = flushes[story].flush(REPO, card_ids=[each.card("milestone"), each.card(story)])

        workers = [threading.Thread(target=flush, args=(story,)) for story in flushes]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join()
        assert (warnings, board_posts(each), rows(each)) == (
            {"story-a": [], "story-b": []}, [posted(milestone)], [(milestone.key, "posted", 0, NEW)],
        )


def test_board_down_leaves_rows_pending_then_posts_them_later():
    with a_rig(cards("card-a", "card-b"), queued(A, 0), queued(B, 1), down) as each:
        assert len(each.service.flush(each.where)) == 2
        assert each.service.flush(REPO) == []
        assert ([(row[1], row[2]) for row in rows(each)], board_posts(each)) == (
            [("posted", 1), ("posted", 1)], [posted(A), posted(B)],
        )


def test_three_failures_abandon_a_row_with_one_warning_each_flush():
    with a_rig(cards("card-a"), queued(A, 0), down) as each:
        warnings = [[each.named(warning) for warning in each.service.flush(each.where)] for _ in range(3)]
        after = each.service.flush(REPO)
        assert warnings == [[will_retry(A, 1, DOWN)], [will_retry(A, 2, DOWN)], [abandoned(A, 3, DOWN)]]
        assert (after, board_posts(each), rows(each)) == ([], [], [(A.key, "abandoned", 3, None)])


def test_a_lost_lease_while_marking_propagates_and_counts_no_failure():
    with a_rig(cards("card-a"), queued(A, 0)) as each:
        a_lease_row(each.w, TAKEN_OVER)
        error = raised_by(lambda: each.service.flush(REPO))
        assert ((type(error).__name__, str(error)), rows(each), board_posts(each)) == (
            ("LeaseLostError", LOST), [(A.key, "pending", 0, None)], [posted(A)],
        )


def test_a_store_refusal_while_marking_propagates_and_counts_no_failure():
    with a_rig(cards("card-a"), queued(A, 0)) as each:
        pass
    with pytest.raises(RecordsRefusedError) as raised:
        each.service.flush(REPO)
    assert ((raised.value.kind, str(raised.value)), rows(each), board_posts(each)) == (
        ("NoRunOpenError", NO_RUN), [(A.key, "pending", 0, None)], [posted(A)],
    )


def test_a_refused_write_lock_skips_the_flush_and_counts_nothing():
    with a_rig(cards("card-a"), queued(A, 0), lock_refused) as each:
        warnings = each.service.flush_when_writable(REPO, run_id=RUN, card_ids=[each.card("card-a")])
        assert outcome(each, warnings) == ([], [], [(A.key, "pending", 0, None)])


WRITABLE = [
    pytest.param((cards("card-a", "card-b"), queued(A, 0), queued(B, 1)), ["card-b"],
                 ([], [posted(B)], [(A.key, "pending", 0, None), (B.key, "posted", 0, NEW)]),
                 id="only the comments of the cards named are posted"),
    pytest.param((cards("card-a"), queued(A, 0), queued(OTHER, 1, run_id=OTHER_RUN)), ["card-a"],
                 ([], [posted(A)], [(A.key, "posted", 0, NEW), (OTHER.key, "pending", 0, None)]),
                 id="a comment of another run on the cards named is left as it is"),
    pytest.param((cards("card-a"), queued(A, 0), down), ["card-a"],
                 ([will_retry(A, 1, DOWN)], [], [(A.key, "pending", 1, None)]),
                 id="a board that is down is one counted failure and one warning"),
]


@pytest.mark.parametrize("given, card_ids, then", WRITABLE)
def test_a_free_write_lock_flushes_the_comments_of_the_run(given, card_ids, then):
    with a_rig(*given) as each:
        warnings = each.service.flush_when_writable(each.where, run_id=RUN, card_ids=[each.card(title) for title in card_ids])
        assert outcome(each, warnings) == then


def test_the_write_lock_is_free_again_when_the_first_comment_is_posted(monkeypatch):
    with a_rig(cards("card-a"), queued(A, 0)) as each:
        board = each.w.app.ports.runs.board
        real = board.write_lock
        notes: list[str] = []

        @contextmanager
        def noted(repo_dir: Path | None) -> Iterator[None]:
            with real(repo_dir):
                notes.append("enter")
                yield
                notes.append("exit")

        monkeypatch.setattr(board, "write_lock", noted)
        each.service.flush_when_writable(REPO, run_id=RUN, card_ids=[each.card("card-a")])
        assert (notes, rows(each)) == (["enter", "exit", "enter", "exit"], [(A.key, "posted", 0, NEW)])
