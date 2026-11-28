import pytest

from unlit.modules.board.domain.errors import StatusIsDerived, UnknownStatus
from unlit.modules.board.domain.status import STORED_STATUSES, StoredStatus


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
