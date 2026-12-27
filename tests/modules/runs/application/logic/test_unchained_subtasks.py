import pytest

from tests.modules.runs.builders import a_card_node, an_id
from unlit.modules.runs.application.logic.unchained_subtasks import unchained_subtasks
from unlit.modules.runs.domain.errors import CensusOrderError
from unlit.modules.runs.domain.published import CardNode

STORY_TITLE = "Story: chain"
TITLES = {1: "read the rows", 2: "write the rows", 3: "quote the fields", 4: "document it"}


def a_story(*children: CardNode, status: str = "todo") -> CardNode:
    return a_card_node(9, STORY_TITLE, status=status, children=list(children))


def a_subtask(n: int, **extra: object) -> CardNode:
    return a_card_node(n, TITLES[n], **extra)


def unchained(n: int, before: int) -> str:
    return (
        f'subtasks "{TITLES[before]}" ({an_id(before)}) and "{TITLES[n]}" ({an_id(n)}) '
        f'of story "{STORY_TITLE}" ({an_id(9)}) can run at the same time; block one of them by the other so the story is one chain'
    )


@pytest.mark.parametrize("story, then", [
    pytest.param(
        a_story(a_subtask(1), a_subtask(2), status="canceled"),
        [],
        id="a canceled story is not judged",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2), status="archived"),
        [],
        id="an archived story is not judged",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2), status="done"),
        [],
        id="a finished story is not judged",
    ),
    pytest.param(
        a_story(a_subtask(1, status="done"), a_subtask(2, status="merged"), a_subtask(3, status="canceled")),
        [],
        id="a story whose live subtasks are all finished is not judged",
    ),
    pytest.param(
        a_story(),
        [],
        id="a story with no subtask answers nothing here",
    ),
    pytest.param(
        a_story(a_subtask(1, status="canceled"), a_subtask(2, status="canceled")),
        [],
        id="a story with only out-of-play subtasks answers nothing here",
    ),
    pytest.param(
        a_story(a_subtask(1)),
        [],
        id="one subtask alone passes",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, blocked_by=[an_id(1)]), a_subtask(3, blocked_by=[an_id(2)])),
        [],
        id="a chain passes",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, blocked_by=[an_id(1)]), a_subtask(3, blocked_by=[an_id(1), an_id(2)])),
        [],
        id="an extra edge is fine",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2)),
        [
            'subtasks "read the rows" (10000000-0000-4000-8000-000000000000) and "write the rows" '
            '(20000000-0000-4000-8000-000000000000) of story "Story: chain" '
            '(90000000-0000-4000-8000-000000000000) can run at the same time; block one of them by the other so the story is one chain',
        ],
        id="two unlinked subtasks name the later and the one before it",
    ),
    pytest.param(
        a_story(a_subtask(2), a_subtask(1)),
        [unchained(2, 1)],
        id="the order is order_siblings', not the list's",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2), a_subtask(3), a_subtask(4)),
        [unchained(2, 1), unchained(3, 2), unchained(4, 3)],
        id="four independent subtasks give three problems in order",
    ),
    pytest.param(
        a_story(a_subtask(1, status="done"), a_subtask(2)),
        [unchained(2, 1)],
        id="a done first subtask still takes part",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, blocked_by=[an_id(7)])),
        [unchained(2, 1)],
        id="a blocker outside the story is not a link",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, status="canceled"), a_subtask(3, blocked_by=[an_id(2)])),
        [unchained(3, 1)],
        id="a canceled sibling is not a link",
    ),
    pytest.param(
        a_story(a_subtask(1, blocked_by=[an_id(7)]), a_subtask(2, blocked_by=[an_id(1)])),
        [],
        id="a first subtask blocked from outside is fine",
    ),
    pytest.param(
        a_story(
            a_subtask(1),
            a_subtask(2, status="canceled", blocked_by=[an_id(1)]),
            a_subtask(3, blocked_by=[an_id(2)]),
        ),
        [unchained(3, 1)],
        id="canceling the middle of a chain unchains the card after it",
    ),
    pytest.param(
        a_story(
            a_subtask(1),
            a_subtask(2, status="canceled", blocked_by=[an_id(1)]),
            a_subtask(3, blocked_by=[an_id(2), an_id(1)]),
        ),
        [],
        id="the card after a canceled middle passes once it names the card before",
    ),
    pytest.param(
        a_story(a_subtask(1, blocked_by=[an_id(2)]), a_subtask(2, blocked_by=[an_id(1)]), status="done"),
        [],
        id="a cycle in a story that is not judged raises nothing",
    ),
    pytest.param(
        a_story(
            a_subtask(1, status="done", blocked_by=[an_id(2)]),
            a_subtask(2, status="merged", blocked_by=[an_id(1)]),
        ),
        [],
        id="a cycle among all-finished live subtasks raises nothing",
    ),
    pytest.param(
        a_story(
            a_subtask(1, blocked_by=[an_id(3)]),
            a_subtask(2, blocked_by=[an_id(1)]),
            a_subtask(3, status="canceled", blocked_by=[an_id(1)]),
        ),
        [],
        id="a cycle through a canceled sibling only raises nothing",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2), status="Done"),
        [],
        id="statuses are read in any case",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, blocked_by=[an_id(1)]), a_subtask(3, blocked_by=[an_id(1)])),
        [unchained(3, 2)],
        id="a subtask blocked by an earlier one but not the one just before is unchained",
    ),
    pytest.param(
        a_story(
            a_subtask(1),
            a_subtask(2, blocked_by=[an_id(1)]),
            a_subtask(3, blocked_by=[an_id(2)]),
            a_subtask(4, blocked_by=[an_id(1)]),
        ),
        [unchained(4, 3)],
        id="a subtask added last behind the first of a chain forks it and names the two that can run at once",
    ),
    pytest.param(
        a_story(a_subtask(1, status="someday"), a_subtask(2, status="someday"), status="in_review"),
        [unchained(2, 1)],
        id="an unknown status is open so the story is judged",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, created_at=None)),
        [unchained(1, 2)],
        id="a subtask with no created_at comes first in the chain",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, blocked_by=[an_id(1), an_id(1)])),
        [],
        id="a repeated blocker id is still a link",
    ),
    pytest.param(
        a_story(
            a_subtask(1, children=[a_card_node(5, "a grandchild"), a_card_node(6, "another grandchild")]),
            a_subtask(2, blocked_by=[an_id(1)]),
        ),
        [],
        id="grandchildren are not looked at",
    ),
])
def test_unchained_subtasks(story, then):
    assert unchained_subtasks(story) == then


def test_a_cycle_among_live_subtasks_raises_census_order_error():
    story = a_story(a_subtask(1, blocked_by=[an_id(2)]), a_subtask(2, blocked_by=[an_id(1)]))
    with pytest.raises(CensusOrderError, match="could not be ordered"):
        unchained_subtasks(story)


def test_a_self_blocked_subtask_raises_census_order_error():
    story = a_story(a_subtask(1, blocked_by=[an_id(1)]))
    with pytest.raises(CensusOrderError, match="could not be ordered"):
        unchained_subtasks(story)


def test_the_story_given_is_not_changed():
    story = a_story(a_subtask(3), a_subtask(1), a_subtask(2, blocked_by=[an_id(7)]))
    before = story.model_copy(deep=True)
    problems = unchained_subtasks(story)
    assert problems == [unchained(2, 1), unchained(3, 2)]
    assert story == before
    assert [child.id for child in story.children] == [an_id(3), an_id(1), an_id(2)]
