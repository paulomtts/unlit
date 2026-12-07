import pytest

from unlit.modules.runs.application.logic.board_prefix_of import board_prefix_of
from unlit.modules.runs.domain.published import CardNode

MILESTONE_ID = "cbe34d00-1111-4000-8000-000000000000"


def a_milestone(status: str = "todo", card_id: str = MILESTONE_ID) -> CardNode:
    return CardNode(id=card_id, title="Milestone 14: run the board", status=status)


def test_without_a_prefix_it_is_the_milestones_own_stem():
    assert board_prefix_of(None)(a_milestone()) == "milestone-14-run-the-cbe34d00"


def test_a_given_prefix_is_joined_to_the_stem_and_never_used_verbatim():
    prefix = board_prefix_of("sprint9")(a_milestone())

    assert (prefix, prefix != "sprint9") == ("sprint9-milestone-14-run-the-cbe34d00", True)


@pytest.mark.parametrize("branch_prefix, expected", [
    pytest.param(None, "milestone-14-run-the-cbe34d00", id="derived"),
    pytest.param("sprint9", "sprint9-milestone-14-run-the-cbe34d00", id="given"),
])
@pytest.mark.parametrize("status", ["done", "merged", "canceled"])
def test_status_is_ignored_so_a_finished_milestone_keeps_its_prefix(status, branch_prefix, expected):
    assert board_prefix_of(branch_prefix)(a_milestone(status)) == expected


@pytest.mark.parametrize("branch_prefix", [pytest.param(None, id="derived"), pytest.param("sprint9", id="given")])
def test_an_id_task_stem_cannot_read_raises_its_value_error(branch_prefix):
    with pytest.raises(ValueError, match="not a card id: 'm1'"):
        board_prefix_of(branch_prefix)(a_milestone(card_id="m1"))
