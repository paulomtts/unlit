import pytest

from unlit.modules.runs.application.logic.in_hand_comments import changed_fields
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
