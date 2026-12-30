from datetime import timedelta

import pytest

from tests.fakes.edges import NOW, REPO
from tests.modules.runs.application.services.milestone_program import posted as on_the_board
from tests.modules.runs.application.wired import CardSeed, RunSeed, Wired, a_repository, wired
from tests.modules.runs.builders import a_card_uuid, a_run
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.outbox import PendingComment

RUN_ID = "20260930T080030Z-0000000a"
OTHER_RUN = "20260930T075900Z-0000beef"
TOKEN = "lease-token"
CARD, OTHER_CARD = "card one", "card two"
MISSING = a_card_uuid("ffffffff")


def key(card_id: str) -> str:
    return f"{RUN_ID}/{card_id}/done"


def body(card_id: str) -> str:
    return f"unlit · done · run {RUN_ID}\nbranch: m3/a\nunlit-key: {key(card_id)}"


def comment(card_id: str) -> Comment:
    return Comment(card_id=card_id, key=key(card_id), body=body(card_id))


def a_board() -> Wired:
    a_repository()
    runs = [RunSeed(a_run().model_copy(update={"id": run_id, "repo_dir": REPO})) for run_id in (RUN_ID, OTHER_RUN)]
    w = wired(cards=[CardSeed(CARD), CardSeed(OTHER_CARD)], recorded=runs)
    w.app.ports.runs.records.locate(REPO)
    return w


def a_poster(w: Wired, token: str = TOKEN) -> RunCommentService:
    ports = w.app.ports.runs
    return RunCommentService(
        CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock, RUN_ID, token,
    )


def posted(w: Wired, queued: Comment) -> list[str]:
    with w.app.ports.runs.records.hold(RUN_ID, ()) as token:
        return a_poster(w, token).post(queued, REPO)


def pending(w: Wired) -> list[PendingComment]:
    return w.app.ports.runs.outbox.pending_comments(None, None)


def test_the_poster_keeps_its_run_and_token_and_construction_touches_nothing():
    w = a_board()

    poster = a_poster(w)

    assert (poster.run_id, poster.token, pending(w), w.posts()) == (
        RUN_ID, TOKEN, [], {CARD: [], OTHER_CARD: []},
    )


def test_post_queues_under_the_run_at_the_clocks_now_then_flushes_only_its_card():
    w = a_board()
    with w.app.ports.runs.records.hold(RUN_ID, ()):
        w.app.ports.runs.outbox.enqueue_comment(
            run_id=RUN_ID, card_id=w.ids[OTHER_CARD], key="other", body="on the other card", now=NOW,
        )

    warnings = posted(w, comment(w.ids[CARD]))

    assert (warnings, w.posts(), pending(w)) == (
        [],
        {CARD: [body(w.ids[CARD])], OTHER_CARD: []},
        [PendingComment(run_id=RUN_ID, card_id=w.ids[OTHER_CARD], key="other", body="on the other card",
                        failed_attempts=0)],
    )
    assert body(w.ids[CARD]).splitlines()[-1] == f"unlit-key: {key(w.ids[CARD])}"


def test_a_board_refusal_is_one_warning_and_the_comment_stays_pending():
    w = a_board()

    warnings = posted(w, comment(MISSING))

    assert (warnings, pending(w), w.posts()) == (
        [
            f"board comment {key(MISSING)} on card {MISSING} not posted (attempt 1 of 3), will retry: "
            f"no entity with id {MISSING}",
        ],
        [PendingComment(run_id=RUN_ID, card_id=MISSING, key=key(MISSING), body=body(MISSING), failed_attempts=1)],
        {CARD: [], OTHER_CARD: []},
    )


def test_a_leftover_row_of_an_earlier_run_on_the_same_card_is_posted_by_the_same_call():
    w = a_board()
    with w.app.ports.runs.records.hold(OTHER_RUN, ()):
        w.app.ports.runs.outbox.enqueue_comment(
            run_id=OTHER_RUN, card_id=w.ids[CARD], key="leftover", body="left over", now=NOW - timedelta(hours=1),
        )

    warnings = posted(w, comment(w.ids[CARD]))

    assert (warnings, w.posts()[CARD], pending(w)) == ([], ["left over", body(w.ids[CARD])], [])


def test_comments_posted_together_are_all_queued_before_the_first_is_posted(monkeypatch):
    w = a_board()
    board = w.app.ports.runs.board
    first, second = comment(w.ids[CARD]), comment(w.ids[OTHER_CARD])

    def dying(*_args: object, **_given: object) -> str:
        raise KeyboardInterrupt

    monkeypatch.setattr(board, "comment_add", dying)
    with w.app.ports.runs.records.hold(RUN_ID, ()) as token, pytest.raises(KeyboardInterrupt):
        a_poster(w, token).post_together([first, second], REPO)

    assert ([row.key for row in pending(w)], w.posts()) == ([first.key, second.key], {CARD: [], OTHER_CARD: []})


def test_comments_posted_together_are_posted_in_order_across_cards_and_none_is_no_work():
    w = a_board()
    card, other = w.ids[CARD], w.ids[OTHER_CARD]
    comments = [comment(card), comment(other), Comment(card_id=card, key="last", body="the last one\nunlit-key: last")]

    with w.app.ports.runs.records.hold(RUN_ID, ()) as token:
        poster = a_poster(w, token)
        answers = (poster.post_together([], REPO), poster.post_together(comments, REPO))

    assert (answers, pending(w), on_the_board(w)) == (([], []), [], [(each.card_id, each.body) for each in comments])
