import pytest

from tests.modules.runs.builders import a_card_node, a_milestone_tree, an_id
from unlit.modules.runs.application.logic.find_story import find_story
from unlit.modules.runs.domain.census import StoryMatch
from unlit.modules.runs.domain.errors import StoryNotFoundError
from unlit.modules.runs.domain.published import CardNode

TREE_STORIES = "Story: CSV writer, Story: Document it"


def second_milestone() -> CardNode:
    return a_card_node(7, "Milestone 13: CSV import", children=[a_card_node(8, "Story: CSV reader")])


def refusal(roots: list[CardNode] | None, needle: str | int) -> str:
    with pytest.raises(StoryNotFoundError) as caught:
        find_story(roots, needle)
    return str(caught.value)


def test_find_story_by_exact_id_returns_the_story_and_its_milestone():
    tree = a_milestone_tree()
    found = find_story([tree], an_id(2))
    assert isinstance(found, StoryMatch)
    assert found.story.id == an_id(2)
    assert found.milestone.id == an_id(1)
    assert found.story is tree.children[0]
    assert found.milestone is tree


def test_find_story_strips_the_id():
    assert find_story([a_milestone_tree()], f"  {an_id(3)} ").story.id == an_id(3)


def test_find_story_by_unique_title_piece():
    assert find_story([a_milestone_tree()], "writer").story.id == an_id(2)


def test_find_story_matches_pieces_and_exact_titles_case_insensitively():
    assert find_story([a_milestone_tree()], "DOCUMENT").story.id == an_id(3)
    assert find_story([a_milestone_tree()], "story: csv writer").story.id == an_id(2)


def test_find_story_under_the_second_root_returns_that_root():
    found = find_story([a_milestone_tree(), second_milestone()], "reader")
    assert found.story.id == an_id(8)
    assert found.milestone.id == an_id(7)


def test_find_story_ambiguous_piece_lists_the_matches():
    assert refusal([a_milestone_tree()], "story") == (
        'ambiguous story "story" — matches: Story: CSV writer, Story: Document it'
    )


def test_find_story_ambiguity_spans_milestones_in_board_order():
    assert refusal([a_milestone_tree(), second_milestone()], "csv") == (
        'ambiguous story "csv" — matches: Story: CSV writer, Story: CSV reader'
    )


def test_find_story_exact_title_wins_over_a_longer_title_containing_it():
    roots = [
        a_card_node(
            1,
            "Milestone 1: docs",
            children=[a_card_node(2, "Docs, revisited"), a_card_node(3, "Docs")],
        )
    ]
    assert find_story(roots, "docs").story.id == an_id(3)


def test_find_story_duplicate_exact_titles_are_ambiguous():
    roots = [
        a_card_node(1, "Milestone 1: a", children=[a_card_node(2, "Docs")]),
        a_card_node(3, "Milestone 2: b", children=[a_card_node(4, "Docs")]),
    ]
    assert refusal(roots, "Docs") == 'ambiguous story "Docs" — matches: Docs, Docs'


def test_find_story_no_match_lists_every_story():
    assert refusal([a_milestone_tree()], "nonexistent") == (
        f'no story card matching "nonexistent" — stories are: {TREE_STORIES}'
    )


def test_find_story_piece_matching_only_a_milestone_title_is_no_match():
    assert refusal([a_milestone_tree()], "Milestone 12") == (
        f'no story card matching "Milestone 12" — stories are: {TREE_STORIES}'
    )


def test_find_story_piece_matching_only_a_subtask_title_is_no_match():
    assert refusal([a_milestone_tree()], "quoting") == (
        f'no story card matching "quoting" — stories are: {TREE_STORIES}'
    )


def test_find_story_refuses_a_milestone_id():
    assert refusal([a_milestone_tree()], an_id(1)) == (
        f'card "{an_id(1)}" is a milestone, not a story — stories are: {TREE_STORIES}'
    )


def test_find_story_refuses_a_subtask_id():
    assert refusal([a_milestone_tree()], an_id(5)) == (
        f'card "{an_id(5)}" is a subtask, not a story — stories are: {TREE_STORIES}'
    )


@pytest.mark.parametrize("roots", [
    pytest.param([], id="an empty board lists no stories"),
    pytest.param(None, id="no board at all lists no stories"),
])
def test_find_story_with_no_roots_lists_none(roots):
    assert refusal(roots, "x") == 'no story card matching "x" — stories are: (none)'


def test_find_story_milestone_without_stories_lists_none():
    assert refusal([a_card_node(9, "Milestone 9: empty")], an_id(9)) == (
        f'card "{an_id(9)}" is a milestone, not a story — stories are: (none)'
    )


def test_find_story_numeric_needle_does_not_resolve_via_a_longer_digit_run():
    both = [a_card_node(1, "M", children=[a_card_node(2, "Story 12: rows"), a_card_node(3, "Story 2: cols")])]
    assert find_story(both, "2").story.id == an_id(3)
    only_twelve = [a_card_node(1, "M", children=[a_card_node(2, "Story 12: rows")])]
    assert refusal(only_twelve, "2") == 'no story card matching "2" — stories are: Story 12: rows'


def test_find_story_int_needle_behaves_as_its_string():
    both = [a_card_node(1, "M", children=[a_card_node(2, "Story 12: rows"), a_card_node(3, "Story 2: cols")])]
    assert find_story(both, 2).story.id == an_id(3)
    only_twelve = [a_card_node(1, "M", children=[a_card_node(2, "Story 12: rows")])]
    assert refusal(only_twelve, 2) == 'no story card matching "2" — stories are: Story 12: rows'


def test_find_story_blank_needle_resolves_one_story_and_is_ambiguous_for_two():
    single = [a_card_node(1, "M", children=[a_card_node(2, "Only story")])]
    assert find_story(single, "   ").story.id == an_id(2)
    assert refusal([a_milestone_tree()], "") == f'ambiguous story "" — matches: {TREE_STORIES}'


def test_find_story_refuses_a_subtask_id_at_any_depth():
    roots = [
        a_card_node(
            1,
            "M",
            children=[
                a_card_node(2, "S", children=[a_card_node(3, "T", children=[a_card_node(4, "deep")])])
            ],
        )
    ]
    assert refusal(roots, an_id(4)) == f'card "{an_id(4)}" is a subtask, not a story — stories are: S'


def test_find_story_ignores_card_status():
    roots = [
        a_card_node(
            1,
            "M",
            children=[
                a_card_node(2, "Story: dropped", status="canceled"),
                a_card_node(3, "Story: shipped", status="done"),
            ],
        )
    ]
    assert find_story(roots, "dropped").story.id == an_id(2)
    assert find_story(roots, an_id(3)).story.id == an_id(3)
    assert refusal(roots, "nope") == (
        'no story card matching "nope" — stories are: Story: dropped, Story: shipped'
    )


def test_find_story_does_not_resolve_an_id_prefix():
    prefix = an_id(2)[:8]
    assert refusal([a_milestone_tree()], prefix) == (
        f'no story card matching "{prefix}" — stories are: {TREE_STORIES}'
    )


def test_find_story_resolves_a_story_even_when_the_needle_is_a_milestone_title():
    roots = [a_card_node(1, "Docs", children=[a_card_node(2, "Docs update")])]
    found = find_story(roots, "Docs")
    assert found.story.id == an_id(2)
    assert found.milestone.id == an_id(1)
