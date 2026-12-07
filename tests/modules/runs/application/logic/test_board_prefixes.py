import pytest

from tests.modules.runs.builders import a_board_milestone, a_board_prefix, a_plan_id
from unlit.modules.runs.application.logic.board_prefixes import board_prefixes, prefix_cards
from unlit.modules.runs.application.logic.milestone_is_open import milestone_is_open
from unlit.modules.runs.domain.published import CardNode


def derive(milestones, prefix_of, *, roots=()):
    return board_prefixes([(card.id, prefix_of(card)) for card in prefix_cards(milestones, roots)])


def recording(calls: list[str], prefix_of=a_board_prefix):
    def prefix(card: CardNode) -> str:
        calls.append(card.id)
        return prefix_of(card)

    return prefix


def test_each_milestone_maps_to_its_callers_prefix_in_order():
    one, two = a_board_milestone(1), a_board_milestone(2)

    prefixes = derive([one, two], a_board_prefix)

    assert list(prefixes.items()) == [(one.id, "p00000001"), (two.id, "p00000002")]


@pytest.mark.parametrize("prefix", [
    pytest.param("", id="empty"),
    pytest.param("   ", id="blank"),
    pytest.param(None, id="none"),
])
def test_a_blank_prefix_is_refused(prefix):
    milestone = a_board_milestone(1)

    with pytest.raises(ValueError, match="has no branch prefix") as caught:
        derive([milestone], lambda card: prefix)

    assert str(caught.value) == f"milestone {milestone.id} has no branch prefix (got {prefix!r})"


def test_two_milestones_on_one_prefix_are_refused():
    one, two = a_board_milestone(1), a_board_milestone(2)

    with pytest.raises(ValueError, match="share the branch prefix") as caught:
        derive([one, two], lambda card: "m14")

    assert str(caught.value) == f"milestones {one.id} and {two.id} share the branch prefix 'm14'"


def test_a_done_blocker_root_is_keyed_after_the_given_milestones():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))

    prefixes = derive([blocked], a_board_prefix, roots=[blocker, blocked])

    assert list(prefixes.items()) == [(blocked.id, "p00000002"), (blocker.id, "p00000001")]


@pytest.mark.parametrize("status, done_children", [
    pytest.param("done", True, id="done"),
    pytest.param("merged", True, id="merged"),
    pytest.param("canceled", False, id="canceled with open work"),
    pytest.param("archived", False, id="archived with open work"),
    pytest.param("todo", True, id="todo with every child done"),
])
def test_a_blocker_root_of_any_non_open_status_is_keyed(status, done_children):
    blocker = a_board_milestone(1, status=status, done_children=done_children)
    blocked = a_board_milestone(2, blocked_by=(1,))
    assert not milestone_is_open(blocker)

    prefixes = derive([blocked], a_board_prefix, roots=[blocker, blocked])

    assert prefixes[blocker.id] == "p00000001"


def test_a_root_nobody_blocks_on_is_never_derived():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    unrelated = a_board_milestone(3, status="done", done_children=True)
    calls: list[str] = []

    def prefix_of(card: CardNode) -> str:
        calls.append(card.id)
        if card.id == unrelated.id:
            raise ValueError(f"not a card id: {card.id!r}")
        return a_board_prefix(card)

    prefixes = derive([blocked], prefix_of, roots=[blocker, blocked, unrelated])

    assert (list(prefixes), unrelated.id in calls) == ([blocked.id, blocker.id], False)


def test_only_direct_blockers_are_keyed():
    a = a_board_milestone(1, status="done", done_children=True)
    b = a_board_milestone(2, blocked_by=(1,), status="done", done_children=True)
    c = a_board_milestone(3, blocked_by=(2,))

    prefixes = derive([c], a_board_prefix, roots=[a, b, c])

    assert list(prefixes) == [c.id, b.id]


def test_a_blocker_id_that_is_not_a_root_is_ignored():
    blocked = CardNode(id=a_plan_id(2), title="milestone 2", status="todo", blocked_by=[a_plan_id(99)])

    prefixes = derive([blocked], a_board_prefix, roots=[blocked])

    assert prefixes == {blocked.id: "p00000002"}


def test_a_blocker_named_twice_is_keyed_once():
    blocker = a_board_milestone(1, status="done", done_children=True)
    two = a_board_milestone(2, blocked_by=(1, 1))
    three = a_board_milestone(3, blocked_by=(1,))
    calls: list[str] = []

    prefixes = derive([two, three], recording(calls), roots=[blocker, two, three, blocker])

    assert (list(prefixes.items()), calls.count(blocker.id)) == (
        [(two.id, "p00000002"), (three.id, "p00000003"), (blocker.id, "p00000001")], 1,
    )


@pytest.mark.parametrize("prefix", [
    pytest.param("", id="empty"),
    pytest.param("   ", id="blank"),
    pytest.param(None, id="none"),
])
def test_a_blank_prefix_for_a_blocker_root_is_refused(prefix):
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))

    def prefix_of(card: CardNode) -> str:
        return prefix if card.id == blocker.id else a_board_prefix(card)

    with pytest.raises(ValueError, match="has no branch prefix") as caught:
        derive([blocked], prefix_of, roots=[blocker, blocked])

    assert str(caught.value) == f"milestone {blocker.id} has no branch prefix (got {prefix!r})"


def test_a_blocker_root_sharing_an_open_milestones_prefix_is_refused():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))

    with pytest.raises(ValueError, match="share the branch prefix") as caught:
        derive([blocked], lambda card: "m14", roots=[blocker, blocked])

    assert str(caught.value) == f"milestones {blocked.id} and {blocker.id} share the branch prefix 'm14'"


@pytest.mark.parametrize("milestones", [
    pytest.param([a_board_milestone(1), a_board_milestone(2)], id="independent"),
    pytest.param([a_board_milestone(1), a_board_milestone(2, blocked_by=(1,))], id="open blocker"),
])
def test_roots_without_a_non_open_blocker_change_nothing(milestones):
    calls: list[str] = []

    without_roots = derive(milestones, a_board_prefix)
    with_roots = derive(milestones, recording(calls), roots=milestones)

    assert (list(with_roots.items()), list(without_roots.items()), calls) == (
        list(without_roots.items()),
        [(milestones[0].id, "p00000001"), (milestones[1].id, "p00000002")],
        [milestones[0].id, milestones[1].id],
    )


def test_prefix_cards_lists_the_milestones_then_their_direct_blocker_roots_each_once():
    a = a_board_milestone(1, status="done", done_children=True)
    b = a_board_milestone(2, blocked_by=(1,), status="done", done_children=True)
    c = a_board_milestone(3, blocked_by=(2, 2, 99))
    unrelated = a_board_milestone(4, status="done", done_children=True)
    roots = [a, b, c, unrelated, b]
    before = [card.model_copy(deep=True) for card in roots]

    cards = prefix_cards([c], roots)

    assert ([card.id for card in cards], prefix_cards([c]), roots) == ([c.id, b.id], [c], before)


def test_the_first_bad_pair_in_order_is_refused():
    with pytest.raises(ValueError, match="share the branch prefix") as caught:
        board_prefixes([("x", "p1"), ("y", "p1"), ("z", "")])

    assert str(caught.value) == "milestones x and y share the branch prefix 'p1'"
