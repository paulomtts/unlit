from datetime import UTC, datetime, timedelta

import pytest

from unlit.modules.runs.application.logic.refusal_text import refusal_text
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import CardShapeError, ClaimedError

NOW = datetime(2026, 1, 1, tzinfo=UTC)
HELD = "ClaimedError: card c1 is being driven by run r9; wait for it, or `unlit pause r9`"


class ClaimedAgainError(ClaimedError):
    """A subclass of `ClaimedError`, only to show its own name leads the text."""


def a_shape_error():
    return refusal_text(CardShapeError("card shape: not one chain")), "CardShapeError: card shape: not one chain"


def a_held_card():
    holder = ClaimHolder("card:c1", "r9", 4242, "elsewhere", NOW - timedelta(seconds=12))
    return refusal_text(ClaimedError(holder, NOW)), HELD


def a_held_branch():
    holder = ClaimHolder("branch:lb3/a:b", "r9", 4242, "elsewhere", NOW)
    return (
        refusal_text(ClaimedError(holder, NOW)),
        "ClaimedError: branch lb3/a:b is being driven by run r9; wait for it, or `unlit pause r9`",
    )


def two_ages_of_one_holder_give_one_text():
    holder = ClaimHolder("card:c1", "r9", 4242, "elsewhere", NOW)
    young, old = ClaimedError(holder, NOW + timedelta(seconds=3)), ClaimedError(holder, NOW + timedelta(seconds=25))
    return (refusal_text(young) == refusal_text(old), str(young) != str(old)), (True, True)


def two_holders_of_one_run_give_one_text():
    here = ClaimHolder("card:c1", "r9", 4242, "elsewhere", NOW)
    there = ClaimHolder("card:c1", "r9", 7, "another-box", NOW - timedelta(seconds=20))
    return (refusal_text(ClaimedError(here, NOW)), refusal_text(ClaimedError(there, NOW))), (HELD, HELD)


def a_subclass_keeps_its_name():
    holder = ClaimHolder("card:c1", "r9", 4242, "elsewhere", NOW - timedelta(seconds=12))
    return (
        refusal_text(ClaimedAgainError(holder, NOW)),
        "ClaimedAgainError: card c1 is being driven by run r9; wait for it, or `unlit pause r9`",
    )


def never_the_pid_host_or_age():
    holder = ClaimHolder("card:c1", "r9", 4242, "elsewhere", NOW - timedelta(seconds=12))
    text = refusal_text(ClaimedError(holder, NOW))
    return ("4242" in text, "elsewhere" in text, "12s" in text, "heartbeat" in text), (False, False, False, False)


@pytest.mark.parametrize("case", [
    pytest.param(a_shape_error, id="a_shape_error"),
    pytest.param(a_held_card, id="a_held_card"),
    pytest.param(a_held_branch, id="a_held_branch"),
    pytest.param(two_ages_of_one_holder_give_one_text, id="two_ages_of_one_holder_give_one_text"),
    pytest.param(two_holders_of_one_run_give_one_text, id="two_holders_of_one_run_give_one_text"),
    pytest.param(a_subclass_keeps_its_name, id="a_subclass_keeps_its_name"),
    pytest.param(never_the_pid_host_or_age, id="never_the_pid_host_or_age"),
])
def test_refusal_text(case):
    observed, expected = case()

    assert observed == expected
