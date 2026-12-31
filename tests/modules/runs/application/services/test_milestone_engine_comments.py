"""Integration: the resume of a whole milestone run, wired as `bootstrap/` wires it, posts at its start the comments its
run queued for the cards of its own rows, a card whose story was canceled while it was built included; a comment for a
card deleted since is one warning and one failed attempt."""
from typing import Any
from uuid import UUID

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.services.milestone_program import PREFIX, a_board, a_story, playing, run_id
from tests.modules.runs.application.wired import Wired, deleted, marked
from tests.modules.runs.graph_works import Killed


def killed_at_the_first_comment(monkeypatch: pytest.MonkeyPatch) -> Wired:
    """`A` (`a1`, then `a2`) and `B` (`b1`), `A` canceled as `a1` is implemented, and the fresh run of `M` killed as it
    posts its first comment: as the board draws an id for it, both comments of `a1` queued and none posted."""
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    playing(w, calls={("a1", "implement"): lambda: marked(w, "A", "canceled")})
    real = w.fakes.ids.new

    def new() -> UUID:
        if w.statuses()["a1"] == "done" and len(outbox(w)) == 2:
            raise Killed()
        return real()

    with monkeypatch.context() as patched:
        patched.setattr(w.fakes.ids, "new", new)
        with pytest.raises(Killed):
            w.milestone_runs().run(w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"])
    assert (len(keys_of(w, "a1")), w.posts().get("a1", [])) == (2, [])
    return w


def resumed(w: Wired) -> dict[str, Any]:
    """The report of the resume of the run of `M` with the suite `true`, as `bootstrap/` builds it."""
    return w.milestone_runs().run(None, root=REPO, commands=["true"], resume_run_id=run_id(w))


def outbox(w: Wired) -> list[tuple[str, str, str, int]]:
    """The card, key, state and failed attempts of each queued comment of the store, oldest first."""
    with w.app.run_store.connect() as connection:
        rows = connection.execute(
            "SELECT card_id, key, state, failed_attempts FROM board_comments ORDER BY created_at, rowid"
        ).fetchall()
    return [tuple(row) for row in rows]


def keys_of(w: Wired, title: str) -> list[str]:
    """The key of each comment queued for the card `title`, oldest first."""
    return [key for card, key, _, _ in outbox(w) if card == w.ids[title]]


def test_a_comment_queued_for_a_card_of_a_story_canceled_since_is_posted_by_the_resume(monkeypatch):
    w = killed_at_the_first_comment(monkeypatch)

    report = resumed(w)

    keys = keys_of(w, "a1")
    assert report.get("done") is True
    assert [key.rsplit("/", 1)[1] for key in keys] == ["done", "story-canceled-while-running"]
    assert [state for _, _, state, _ in outbox(w) if state == "pending"] == []
    assert [body.splitlines()[-1] for body in w.posts()["a1"]] == [f"unlit-key: {key}" for key in keys]


def test_a_comment_queued_for_a_card_deleted_since_is_one_warning_and_one_failed_attempt(monkeypatch):
    w = killed_at_the_first_comment(monkeypatch)
    a1 = w.ids["a1"]
    deleted(w, "a1")

    report = resumed(w)

    keys = keys_of(w, "a1")
    assert report.get("done") is True
    assert [text for text in report["warnings"] if text.startswith("board comment ")] == [
        f"board comment {key} on card {a1} not posted (attempt 1 of 3), will retry: no entity with id {a1}"
        for key in keys
    ]
    assert [(state, failed) for card, _, state, failed in outbox(w) if card == a1] == [("pending", 1), ("pending", 1)]
