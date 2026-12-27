import pytest

from tests.modules.runs.builders import a_card, a_card_node, an_id
from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
from unlit.modules.runs.domain.errors import CardShapeError, CensusOrderError
from unlit.modules.runs.domain.published import CardNode

MILESTONE_TITLE = "Milestone: card shape"


def a_milestone(*stories: CardNode, status: str = "todo", title: str = MILESTONE_TITLE) -> CardNode:
    return a_card_node(1, title, status=status, children=list(stories))


def a_story(n: int, *subtasks: CardNode, **extra: object) -> CardNode:
    return a_card_node(n, f"story {n}", children=list(subtasks), **extra)


def a_subtask(n: int, **extra: object) -> CardNode:
    return a_card_node(n, f"subtask {n}", **extra)


def a_deep_card(n: int, **extra: object) -> CardNode:
    return a_card_node(n, f"card {n}", **extra)


def no_subtask(story: int) -> str:
    return f'story "story {story}" ({an_id(story)}) has no subtask'


def sits_under(card: int, subtask: int) -> str:
    return f'card "card {card}" ({an_id(card)}) sits under subtask "subtask {subtask}" ({an_id(subtask)})'


def unchained(subtask: int, before: int, story: int) -> str:
    return (
        f'subtasks "subtask {before}" ({an_id(before)}) and "subtask {subtask}" ({an_id(subtask)}) '
        f'of story "story {story}" ({an_id(story)}) can run at the same time; block one of them by the other so the story is one chain'
    )


def refusal(*problems: str) -> str:
    return (
        f'card shape: milestone "{MILESTONE_TITLE}" ({an_id(1)}) has {len(problems)} problem(s) — '
        + "; ".join(problems)
        + " — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
    )


@pytest.mark.parametrize("milestone, only", [
    pytest.param(
        a_milestone(a_story(2, a_subtask(3, status="done"), a_subtask(4, blocked_by=[an_id(3)]), a_subtask(5, blocked_by=[an_id(4)]))),
        None,
        id="a well-shaped milestone raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3)), a_story(4, a_subtask(5), a_subtask(6, blocked_by=[an_id(5)]))),
        None,
        id="a milestone of well-shaped stories raises nothing",
    ),
    pytest.param(
        a_milestone(),
        None,
        id="a milestone with no story raises nothing",
    ),
    pytest.param(
        a_card("r"),
        None,
        id="a root with no children raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3)), a_story(4)),
        an_id(2),
        id="only the named story is judged, a misshapen sibling raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2)),
        an_id(9),
        id="an only that names no story raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2)),
        an_id(1),
        id="an only that names the milestone raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3), a_subtask(4))),
        an_id(4),
        id="an only that names a subtask raises nothing",
    ),
    pytest.param(
        a_milestone(
            a_story(2, status="canceled"),
            a_story(3, a_subtask(4, children=[a_deep_card(6)]), a_subtask(5), status="archived"),
        ),
        None,
        id="out-of-play stories are skipped",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3, status="done"), a_subtask(4, status="done"), status="done")),
        None,
        id="a finished story's unchained subtasks raise nothing",
    ),
    pytest.param(
        a_milestone(
            a_story(2, a_subtask(3), blocked_by=[an_id(4)]),
            a_story(4, a_subtask(5), blocked_by=[an_id(2)]),
        ),
        None,
        id="a cycle among the stories raises nothing here",
    ),
    pytest.param(
        a_milestone(
            a_story(2, a_subtask(3, blocked_by=[an_id(4)]), a_subtask(4, blocked_by=[an_id(3)]), status="canceled"),
        ),
        None,
        id="a cycle in an out-of-play story raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3)), status="done"),
        None,
        id="a finished milestone of well-shaped stories raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2)),
        "",
        id="an empty only names no story and raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2, status="Canceled"), a_story(3, a_subtask(4), a_subtask(5), status="ARCHIVED")),
        None,
        id="out-of-play stories are skipped whatever the case of their status",
    ),
    pytest.param(
        a_milestone(
            a_story(2, a_subtask(3)),
            a_story(4, a_subtask(5, blocked_by=[an_id(6)]), a_subtask(6, blocked_by=[an_id(5)])),
        ),
        an_id(2),
        id="a cycle in a story that only does not name raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3), a_subtask(4), status="canceled"), a_story(5, a_subtask(6))),
        an_id(2),
        id="an only that names an out-of-play story raises nothing",
    ),
])
def test_assert_card_shape_raises_nothing(milestone, only):
    assert assert_card_shape(milestone, only) is None


@pytest.mark.parametrize("milestone, only, message", [
    pytest.param(
        a_milestone(a_story(2)),
        None,
        'card shape: milestone "Milestone: card shape" (10000000-0000-4000-8000-000000000000) has 1 problem(s) — '
        'story "story 2" (20000000-0000-4000-8000-000000000000) has no subtask — a run drives the subtasks of a story, '
        "in the one order their blocked_by edges give; fix the board and run again",
        id="one problem gives the whole message with a count of 1",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3), a_subtask(4), a_subtask(5))),
        None,
        refusal(unchained(4, 3, 2), unchained(5, 4, 2)),
        id="two unchained subtasks are counted and joined",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3, children=[a_deep_card(5)]), a_subtask(4))),
        None,
        refusal(sits_under(5, 3), unchained(4, 3, 2)),
        id="a story's depth problems come before its chain problems",
    ),
    pytest.param(
        a_milestone(a_story(5), a_story(2, a_subtask(3), a_subtask(4), blocked_by=[an_id(5)])),
        None,
        refusal(no_subtask(5), unchained(4, 3, 2)),
        id="problems follow the stories' tree order",
    ),
    pytest.param(
        a_milestone(a_story(5, blocked_by=[an_id(2)]), a_story(2, a_subtask(3), a_subtask(4))),
        None,
        refusal(no_subtask(5), unchained(4, 3, 2)),
        id="the stories are not reordered by their blocked_by or creation",
    ),
    pytest.param(
        a_milestone(
            a_story(2),
            a_story(3, a_subtask(4)),
            a_story(5, a_subtask(6, children=[a_deep_card(8)]), a_subtask(7)),
        ),
        None,
        refusal(no_subtask(2), sits_under(8, 6), unchained(7, 6, 5)),
        id="every problem of the milestone is in the one message",
    ),
    pytest.param(
        a_milestone(a_story(2), a_story(3, a_subtask(4), a_subtask(5))),
        an_id(3),
        refusal(unchained(5, 4, 3)),
        id="only the named story's problems are reported",
    ),
    pytest.param(
        a_milestone(a_story(2), status="canceled"),
        None,
        refusal(no_subtask(2)),
        id="the milestone's own status is not read",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3), a_subtask(4), status="canceled"), a_story(5)),
        None,
        refusal(no_subtask(5)),
        id="an out-of-play story adds nothing to the count",
    ),
    pytest.param(
        a_milestone(a_story(2), title='CSV "export"'),
        None,
        'card shape: milestone "CSV "export"" (10000000-0000-4000-8000-000000000000) has 1 problem(s) — '
        'story "story 2" (20000000-0000-4000-8000-000000000000) has no subtask — a run drives the subtasks of a story, '
        "in the one order their blocked_by edges give; fix the board and run again",
        id="the milestone's title is quoted as given",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3, status="done", children=[a_deep_card(4)]), status="done")),
        None,
        refusal(sits_under(4, 3)),
        id="an open card under a finished story's subtask is still reported",
    ),
])
def test_assert_card_shape_refuses(milestone, only, message):
    with pytest.raises(CardShapeError) as refused:
        assert_card_shape(milestone, only)
    assert str(refused.value) == message


def test_a_cycle_among_a_storys_subtasks_raises_census_order_error():
    milestone = a_milestone(a_story(2, a_subtask(3, blocked_by=[an_id(4)]), a_subtask(4, blocked_by=[an_id(3)])))
    with pytest.raises(CensusOrderError) as refused:
        assert_card_shape(milestone)
    assert refused.type is CensusOrderError


def test_a_cycle_wins_over_the_problems_of_an_earlier_story():
    milestone = a_milestone(
        a_story(2),
        a_story(3, a_subtask(4, blocked_by=[an_id(5)]), a_subtask(5, blocked_by=[an_id(4)])),
    )
    with pytest.raises(CensusOrderError) as refused:
        assert_card_shape(milestone)
    assert refused.type is CensusOrderError


def test_the_milestone_given_is_not_changed():
    milestone = a_milestone(
        a_story(5, a_subtask(6, children=[a_deep_card(8)]), a_subtask(7)),
        a_story(2),
    )
    before = milestone.model_copy(deep=True)
    with pytest.raises(CardShapeError):
        assert_card_shape(milestone)
    assert milestone == before
    assert [story.id for story in milestone.children] == [an_id(5), an_id(2)]
