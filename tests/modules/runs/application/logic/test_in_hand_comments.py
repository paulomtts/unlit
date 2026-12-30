import hashlib

import pytest

from unlit.modules.runs.application.logic.in_hand_comments import (
    changed_fields,
    compose_canceled_while_running,
    compose_edited_while_running,
    compose_story_canceled_while_running,
)
from unlit.modules.runs.domain.published import Card

RUN = "r1"
CARD = "card-476f1040"
STORY = "story-60189137"
BRANCH = "lb3/task-x-476f1040"


def a_card(*, title="Build the thing", description="the long text", status="in_progress", blocked_by=()):
    return Card(id=CARD, title=title, status=status, description=description, blocked_by=list(blocked_by))


@pytest.mark.parametrize(
    "before, after, expected",
    [
        (a_card(), a_card(), ()),
        (a_card(), a_card(title="Build another thing"), ("title",)),
        (a_card(), a_card(description="another long text"), ("description",)),
        (a_card(), a_card(title="Build another thing", description="another long text"), ("title", "description")),
        (a_card(description=None), a_card(description=""), ()),
    ],
    ids=["same", "title", "description", "both", "none_and_empty_are_the_same"],
)
def test_changed_fields(before, after, expected):
    assert changed_fields(before, after) == expected


def test_changed_fields_ignores_other_fields():
    before = a_card()
    after = a_card(status="canceled", blocked_by=["card-0000aaaa"])
    assert changed_fields(before, after) == ()


TITLE = "Build the thing"
DESCRIPTION = "the long text"


def digest(title, description):
    return hashlib.sha256((title + "\0" + (description or "")).encode("utf-8")).hexdigest()[:12]


def edited(*, title=TITLE, description=DESCRIPTION, fields=("title", "description")):
    return compose_edited_while_running(run_id=RUN, card_id=CARD, fields=fields, title=title, description=description)


def test_edited_while_running_text_and_key():
    comment = edited()
    expected_key = f"{RUN}/{CARD}/edited:{digest(TITLE, DESCRIPTION)}"
    assert comment.card_id == CARD
    assert comment.key == expected_key
    assert comment.body == "\n".join(
        [
            "unlit: review needed, this card was edited while it was built",
            "changed: title, description",
            "the run built the text this card had when it started; check its work against the text it has now",
            f"unlit-key: {expected_key}",
        ]
    )
    assert comment.body.splitlines()[-1] == f"unlit-key: {expected_key}"
    assert TITLE not in comment.body
    assert DESCRIPTION not in comment.body
    assert "`" not in comment.body


def test_edited_while_running_never_quotes_the_card_text():
    title = "a `tick` and [[card-0000aaaa]]"
    description = "line one\nline two with `code`"
    comment = edited(title=title, description=description, fields=("title",))
    assert len(comment.body.splitlines()) == 4
    assert "`" not in comment.body
    assert "[[" not in comment.body
    assert "line one" not in comment.body
    assert "changed: title" in comment.body.splitlines()


def test_canceled_while_running_text_and_key():
    comment = compose_canceled_while_running(run_id=RUN, card_id=CARD, status="canceled", branch=BRANCH)
    expected_key = f"{RUN}/{CARD}/canceled-while-running"
    assert comment.card_id == CARD
    assert comment.key == expected_key
    assert comment.body == "\n".join(
        [
            "unlit: this card is canceled, but it was already being built, so it was finished",
            f"its work is kept on branch {BRANCH} and stays in its story's stack",
            "leave its blocked_by edges as they are: the cards after it still stand on it",
            "to drop the work, revert its commits in a later card",
            f"unlit-key: {expected_key}",
        ]
    )
    assert comment.body.splitlines()[-1] == f"unlit-key: {expected_key}"
    assert "`" not in comment.body
    assert "reset" not in comment.body
    assert "delete" not in comment.body
    assert "unlit " not in comment.body


def test_archived_is_named_as_archived():
    comment = compose_canceled_while_running(run_id=RUN, card_id=CARD, status="archived", branch=BRANCH)
    first = comment.body.splitlines()[0]
    assert first == "unlit: this card is archived, but it was already being built, so it was finished"
    assert "canceled" not in first


def test_story_canceled_while_running_text_and_key():
    comment = compose_story_canceled_while_running(run_id=RUN, card_id=CARD, story_id=STORY, branch=BRANCH)
    expected_key = f"{RUN}/{CARD}/story-canceled-while-running"
    assert comment.card_id == CARD
    assert comment.key == expected_key
    assert comment.body == "\n".join(
        [
            f"unlit: the story {STORY} of this card is out of play, but this card was finished on branch {BRANCH}",
            "no other card of the story starts, and the run does not merge the story's tip",
            "work another story already stands on stays in that story",
            f"unlit-key: {expected_key}",
        ]
    )
    assert comment.body.splitlines()[-1] == f"unlit-key: {expected_key}"
    assert "not integrated" not in comment.body
    assert "`" not in comment.body


def test_the_three_keys_differ():
    keys = {
        edited().key,
        compose_canceled_while_running(run_id=RUN, card_id=CARD, status="canceled", branch=BRANCH).key,
        compose_story_canceled_while_running(run_id=RUN, card_id=CARD, story_id=STORY, branch=BRANCH).key,
    }
    assert len(keys) == 3


@pytest.mark.parametrize(
    "title, description",
    [("Build another thing", DESCRIPTION), (TITLE, "another long text")],
    ids=["title", "description"],
)
def test_another_text_gives_another_review_key(title, description):
    assert edited(title=title, description=description).key != edited().key


def test_the_same_text_gives_the_same_review_key():
    assert edited().key == edited().key
    assert edited(description=None).key == edited(description="").key


def test_the_separator_keeps_title_and_description_apart():
    assert edited(title="ab", description="c").key != edited(title="a", description="bc").key


def test_non_ascii_text_hashes():
    comment = edited(title="Café ✨", description="naïve résumé")
    assert comment.key == f"{RUN}/{CARD}/edited:{digest('Café ✨', 'naïve résumé')}"


def test_edited_after_changed_fields_names_what_changed():
    before = a_card()
    after = a_card(description="another long text")
    comment = edited(description=after.description, fields=changed_fields(before, after))
    assert comment.body.splitlines()[1] == "changed: description"
