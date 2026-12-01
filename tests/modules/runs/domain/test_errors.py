import pytest

from unlit.modules.runs.domain.errors import StoryBlockedError, StoryNotFoundError


@pytest.mark.parametrize("blockers, message, ids", [
    pytest.param([("b1", "B")], 'story "S" (s1) is blocked by "B" (b1) — run them first, or run the milestone', ("b1",),
                 id="one blocker"),
    pytest.param([("b1", "B"), ("c1", "C")],
                 'story "S" (s1) is blocked by "B" (b1), "C" (c1) — run them first, or run the milestone', ("b1", "c1"),
                 id="two blockers in order"),
])
def test_a_blocked_story_names_each_blocker_and_keeps_their_ids(blockers, message, ids):
    error = StoryBlockedError("s1", "S", blockers)
    assert str(error) == message
    assert error.blockers == ids
    assert error.story_id == "s1"
    assert isinstance(error, ValueError)


def test_a_story_not_found_is_a_value_error_with_its_message():
    error = StoryNotFoundError("no story x")
    assert str(error) == "no story x"
    assert isinstance(error, ValueError)
