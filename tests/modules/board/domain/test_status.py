import pytest

from unlit.modules.board.domain.errors import StatusIsDerived, UnknownCloseReason, UnknownIssueStatus, UnknownStatus
from unlit.modules.board.domain.status import CLOSE_REASONS, ISSUE_STATUSES, STORED_STATUSES, CloseReason, IssueStatus, StoredStatus


def test_the_stored_statuses_are_brds_six_in_its_order():
    assert STORED_STATUSES == ("todo", "in_progress", "done", "merged", "canceled", "archived")


@pytest.mark.parametrize("value", STORED_STATUSES)
def test_each_stored_status_builds_a_value_holding_it(value):
    assert StoredStatus(value).value == value


def test_blocked_is_derived_and_cannot_be_stored():
    with pytest.raises(StatusIsDerived):
        StoredStatus("blocked")


@pytest.mark.parametrize("value", [
    pytest.param("cancelled", id="a misspelling (brd test_core.py:681)"),
    pytest.param("", id="an empty status"),
    pytest.param("TODO", id="a stored status in capitals"),
    pytest.param("open", id="an issue's status"),
])
def test_any_other_value_is_unknown_and_names_itself(value):
    with pytest.raises(UnknownStatus) as raised:
        StoredStatus(value)
    assert raised.value.status == value


def test_the_issue_statuses_are_open_and_closed():
    assert ISSUE_STATUSES == ("open", "closed")


@pytest.mark.parametrize("value", ISSUE_STATUSES)
def test_each_issue_status_builds_a_value_holding_it(value):
    assert IssueStatus(value).value == value


@pytest.mark.parametrize("value", [
    pytest.param("opne", id="a misspelling (brd test_issues.py:118)"),
    pytest.param("", id="an empty status"),
    pytest.param("Open", id="case matters"),
    pytest.param("blocked", id="a card's derived status"),
    pytest.param("todo", id="a card's stored status"),
])
def test_any_other_issue_status_is_unknown_and_names_itself(value):
    with pytest.raises(UnknownIssueStatus) as raised:
        IssueStatus(value)
    assert raised.value.status == value


def test_the_close_reasons_are_brds_three_in_its_order():
    assert CLOSE_REASONS == ("resolved", "wontfix", "duplicate")


@pytest.mark.parametrize("value", CLOSE_REASONS)
def test_each_close_reason_builds_a_value_holding_it(value):
    assert CloseReason(value).value == value


@pytest.mark.parametrize("value", [
    pytest.param("", id="an empty reason"),
    pytest.param("meh", id="an unknown reason (brd test_issues.py:32)"),
    pytest.param("Resolved", id="case matters"),
    pytest.param(" resolved", id="a leading space"),
    pytest.param("open", id="an issue's status"),
    pytest.param("closed", id="the closed status"),
])
def test_any_other_close_reason_is_unknown_and_names_itself(value):
    with pytest.raises(UnknownCloseReason) as raised:
        CloseReason(value)
    assert raised.value.reason == value
