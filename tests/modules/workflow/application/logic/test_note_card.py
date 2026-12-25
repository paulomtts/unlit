from types import SimpleNamespace

import pytest

from unlit.modules.workflow.application.logic.note_card import note_path
from unlit.modules.workflow.domain.board import Card


@pytest.mark.parametrize("card_details, path", [
    pytest.param({"description": "Output: note notes/e1.md"}, "notes/e1.md", id="exact_line"),
    pytest.param({"description": "Goal: write it down.\n  Output: note docs/n.md  \r\nMore text."}, "docs/n.md",
                 id="among_other_lines"),
    pytest.param({"description": "See Output: note notes/e1.md for it"}, None, id="inside_a_sentence_is_not"),
    pytest.param({"description": "Output: note /tmp/n.md"}, None, id="absolute_is_not"),
    pytest.param({"description": "Output: note notes/../../n.md"}, None, id="parent_segment_is_not"),
    pytest.param({"description": "Output: note .git"}, None, id="the_git_file_is_not"),
    pytest.param({"description": "Output: note sub/.git/config"}, None, id="a_git_segment_is_not"),
    pytest.param({"description": "Output: note notes/.gitkeep"}, "notes/.gitkeep", id="a_name_starting_with_git_is"),
    pytest.param({"title": "t"}, None, id="no_description"),
    pytest.param({"description": "Output: note a.md\nOutput: note a.md"}, None, id="two_lines_are_not_one"),
    pytest.param({"description": "Output: note a..b/.n.md"}, "a..b/.n.md", id="dots_inside_a_name_are_allowed"),
    pytest.param({"description": "Output: note ./n.md"}, "./n.md", id="a_dot_slash_is_allowed"),
    pytest.param({"description": "Output: note n.md please"}, None, id="a_word_after_the_path_is_not"),
    pytest.param({"description": "output: note n.md"}, None, id="lower_case_is_not"),
    pytest.param({"description": "Output:note n.md"}, None, id="no_space_after_the_colon_is_not"),
    pytest.param({"description": "Output: note   n.md"}, "n.md", id="several_spaces_before_the_path"),
    pytest.param({"description": "Output: note"}, None, id="no_path_is_not"),
    pytest.param({"description": "intro\rOutput: note n.md"}, "n.md", id="a_lone_carriage_return_ends_a_line"),
    pytest.param({"description": None}, None, id="a_none_description"),
    pytest.param(SimpleNamespace(description="Output: note n.md"), "n.md", id="an_attribute_description_is_read"),
    pytest.param(Card(id="c79dda5b", title="t", status="todo", description="Output: note notes/e1.md"), "notes/e1.md",
                 id="a_board_card_description_is_read"),
    pytest.param(None, None, id="none_card_details"),
    pytest.param("Output: note n.md", None, id="text_card_details_have_no_description"),
])
def test_note_path(card_details, path):
    assert note_path(card_details) == path
