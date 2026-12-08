import pytest

from tests.modules.runs.builders import a_card, a_card_node, an_id
from unlit.modules.runs.application.logic.misplaced_cards import misplaced_cards
from unlit.modules.runs.domain.published import CardNode


@pytest.mark.parametrize("story, problems", [
    pytest.param(
        a_card("s", "canceled"),
        [],
        id="a canceled story with no subtask answers nothing",
    ),
    pytest.param(
        a_card("s", "canceled", [a_card("s1", "todo", [a_card("x", "todo")])]),
        [],
        id="a canceled story answers nothing whatever is under it",
    ),
    pytest.param(
        a_card("s", "archived", [a_card("s1", "todo", [a_card("x", "todo")])]),
        [],
        id="an archived story answers nothing whatever is under it",
    ),
    pytest.param(
        a_card("s", "todo"),
        ['story "card s" (s) has no subtask'],
        id="an open story with no child has no subtask",
    ),
    pytest.param(
        a_card("s", "in_progress", [a_card("s1", "canceled"), a_card("s2", "archived")]),
        ['story "card s" (s) has no subtask'],
        id="an open story whose children are all out of play has no subtask",
    ),
    pytest.param(
        a_card("s", "blocked"),
        ['story "card s" (s) has no subtask'],
        id="a blocked story is open and with no child has no subtask",
    ),
    pytest.param(
        a_card("s", "done"),
        [],
        id="a done story with no subtask answers nothing",
    ),
    pytest.param(
        a_card("s", "merged", [a_card("s1", "canceled")]),
        [],
        id="a merged story whose children are all out of play answers nothing",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "todo")])]),
        ['card "card x" (x) sits under subtask "card s1" (s1)'],
        id="an open card under an open subtask of an open story sits under it",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "done", [a_card("x", "todo")])]),
        ['card "card x" (x) sits under subtask "card s1" (s1)'],
        id="an open card under a finished subtask sits under it",
    ),
    pytest.param(
        a_card("s", "done", [a_card("s1", "done", [a_card("x", "in_progress")])]),
        ['card "card x" (x) sits under subtask "card s1" (s1)'],
        id="an open card under a finished story's finished subtask sits under it",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "done")])]),
        [],
        id="a finished card under a subtask is ignored",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "merged", [a_card("y", "todo")])])]),
        ['card "card y" (y) sits under subtask "card x" (x)'],
        id="an open card under a finished deep card sits under its own parent",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "todo", [a_card("y", "todo")])])]),
        [
            'card "card x" (x) sits under subtask "card s1" (s1)',
            'card "card y" (y) sits under subtask "card x" (x)',
        ],
        id="an open card under an open deep card is reported after its parent, naming it",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "canceled", [a_card("y", "todo")])])]),
        [],
        id="an out-of-play card under a subtask hides what is under it",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "archived", [a_card("y", "todo")])])]),
        [],
        id="an archived card under a subtask hides what is under it",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo"), a_card("s2", "canceled", [a_card("x", "todo")])]),
        [],
        id="an out-of-play subtask hides what is under it",
    ),
    pytest.param(
        a_card("s", "todo", [
            a_card("s1", "todo", [a_card("b", "todo")]),
            a_card("s2", "todo", [a_card("a", "todo")]),
        ]),
        [
            'card "card b" (b) sits under subtask "card s1" (s1)',
            'card "card a" (a) sits under subtask "card s2" (s2)',
        ],
        id="two deep cards answer in tree order, not sorted",
    ),
    pytest.param(
        a_card("s", "todo", [
            a_card("s1", "todo", [a_card("x", "todo", [a_card("y", "todo")]), a_card("z", "todo")]),
        ]),
        [
            'card "card x" (x) sits under subtask "card s1" (s1)',
            'card "card y" (y) sits under subtask "card x" (x)',
            'card "card z" (z) sits under subtask "card s1" (s1)',
        ],
        id="a deep card's subtree answers before its later sibling",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "DONE", [a_card("x", "Canceled", [a_card("y", "todo")])])]),
        [],
        id="statuses are read in any case",
    ),
    pytest.param(
        a_card_node(1, "story", children=[
            a_card_node(2, "subtask two", blocked_by=[an_id(4)]),
            a_card_node(3, "subtask three", status="done", blocked_by=[an_id(2)]),
            a_card_node(4, "subtask four", blocked_by=[]),
        ]),
        [],
        id="a story of well-placed subtasks answers nothing whatever their blocked_by",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo"), a_card("s2", "done")]),
        [],
        id="a story whose subtasks have no children answers nothing",
    ),
    pytest.param(
        a_card("s", "done", [a_card("s1", "todo", [a_card("x", "todo")])]),
        ['card "card x" (x) sits under subtask "card s1" (s1)'],
        id="an open card under a finished story's open subtask sits under it",
    ),
    pytest.param(
        a_card("s", "review"),
        ['story "card s" (s) has no subtask'],
        id="a story of a status the board does not list is open and with no child has no subtask",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "review")])]),
        ['card "card x" (x) sits under subtask "card s1" (s1)'],
        id="a card of a status the board does not list is open and sits under its subtask",
    ),
    pytest.param(
        CardNode(id="s", title='say "hi"', status="todo", children=[
            CardNode(id="s1", title='the "real" work', status="todo", children=[
                CardNode(id="x", title='a "deep" card', status="todo"),
            ]),
        ]),
        ['card "a "deep" card" (x) sits under subtask "the "real" work" (s1)'],
        id="titles holding double quotes are printed unescaped",
    ),
    pytest.param(
        a_card("s", "todo", [
            a_card("s1", "done", [a_card("x", "done", [a_card("y", "merged", [a_card("w", "todo")])])]),
        ]),
        ['card "card w" (w) sits under subtask "card y" (y)'],
        id="a card three levels below a subtask names its own parent and still says subtask",
    ),
    pytest.param(
        a_card("s", "todo", [
            a_card("s1", "todo", [a_card("x", "done", [a_card("y", "archived", [a_card("w", "todo")])])]),
        ]),
        [],
        id="an out-of-play card below a finished deep card hides what is under it",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "canceled"), a_card("s2", "todo", [a_card("x", "todo")])]),
        ['card "card x" (x) sits under subtask "card s2" (s2)'],
        id="an open story with one live child among out-of-play ones has a subtask",
    ),
])
def test_misplaced_cards(story, problems):
    assert misplaced_cards(story) == problems


def test_misplaced_cards_leaves_the_story_unchanged():
    story = a_card("s", "todo", [
        a_card("s1", "todo", [a_card("x", "todo", [a_card("y", "todo")]), a_card("f", "done")]),
        a_card("s2", "canceled", [a_card("z", "todo")]),
    ])
    before = story.model_copy(deep=True)
    misplaced_cards(story)
    assert story == before
