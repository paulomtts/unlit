import pytest

from unlit.modules.runs.application.logic.board_change_comment import board_change_comment
from unlit.modules.runs.application.logic.comments import CAP, ELLIPSIS

SET_ASIDE = "unlit: the board run set this milestone aside: "
"""The text before the detail of a `set_aside` comment."""

AGAIN = "\nIt is judged again at every pick."
"""The text after the detail of a `set_aside` comment."""


def a_change(change: str, detail: str = "") -> dict[str, str]:
    return {"change": change, "milestone_id": "m1", "detail": detail}


@pytest.mark.parametrize("change, expected", [
    pytest.param(a_change("joined"), "unlit: this milestone joined the running board run.", id="joined"),
    pytest.param(
        a_change("base", "p1-integrate -> main"), "unlit: the board run moved this milestone's base: p1-integrate -> main.",
        id="base",
    ),
    pytest.param(
        a_change("set_aside", "CardShapeError: card shape: bad"), f"{SET_ASIDE}CardShapeError: card shape: bad{AGAIN}",
        id="set_aside",
    ),
    pytest.param(a_change("dropped"), None, id="dropped_is_silent"),
    pytest.param(a_change("edges", "m0"), None, id="edges_is_silent"),
    pytest.param(a_change("frozen", "BoardError: board unreadable"), None, id="frozen_is_silent"),
    pytest.param(a_change("renamed", "m0"), None, id="unknown_change_is_silent"),
    pytest.param(
        a_change("set_aside", "x" * 2000), f"{SET_ASIDE}{'x' * 1418}{ELLIPSIS}{AGAIN}", id="long_detail_is_cut_to_the_cap",
    ),
])
def test_board_change_comment(change, expected):
    before = dict(change)

    body = board_change_comment(change)

    assert (body, change, body is None or len(body) <= CAP) == (expected, before, True)
