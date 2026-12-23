import dataclasses

import pytest

from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.domain.proposal import CardDraft


@pytest.mark.parametrize("given, key, level", [
    pytest.param(proposal(milestone("m")), "m", "milestone", id="milestone"),
    pytest.param(proposal(milestone(), story("s")), "s", "story", id="story"),
    pytest.param(proposal(milestone(), story("s"), subtask("t", "s")), "t", "subtask", id="subtask"),
    pytest.param(proposal(milestone(), story("s"), subtask("t", "s"), subtask("u", "t")), "u", None,
                 id="under-a-subtask"),
    pytest.param(proposal(milestone(), story("s", parent="nobody")), "s", None, id="parent-names-no-card"),
    pytest.param(proposal(milestone(), story("s", parent="s")), "s", None, id="its-own-parent"),
    pytest.param(proposal(milestone(), story("a", parent="b"), story("b", parent="a")), "a", None,
                 id="a-loop-of-parents"),
])
def test_a_level_follows_from_the_parent(given, key, level):
    assert given.level(given.card(key)) == level


def test_children_come_in_file_order():
    given = proposal(milestone(), story("s1"), story("s2"), subtask("t2", "s1"), subtask("x", "s2"), subtask("t1", "s1"))
    twice = proposal(milestone(), story("s"), story("s", blocked_by=("m",)))

    assert given.children("s1") == (given.cards[3], given.cards[5])
    assert given.children("t1") == ()
    assert given.stories == (given.cards[1], given.cards[2])
    assert given.subtasks == (given.cards[3], given.cards[4], given.cards[5])
    assert given.card("nobody") is None
    assert twice.card("s") == twice.cards[1]
    assert twice.children("m") == (twice.cards[1], twice.cards[2])
    assert twice.level(twice.cards[2]) == "story"


def test_the_path_of_a_card_names_its_place():
    given = proposal(milestone(), story("s"), subtask("t", "s", index=7))

    assert tuple(each.path for each in given.cards) == ("cards[0]", "cards[1]", "cards[2]")
    assert CardDraft(12, "k", "A card", "Text.", None, ()).path == "cards[12]"
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(given.cards[0], "index", 5)
