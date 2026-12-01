import pytest

from unlit.kernel.logic.canceled import CANCELED, CANCELED_STATUSES, LEGACY_CANCELED, canonical_status, is_canceled


def test_canceled_constants():
    assert CANCELED == "canceled"
    assert LEGACY_CANCELED == "cancelled"
    assert type(CANCELED) is str
    assert type(LEGACY_CANCELED) is str
    assert CANCELED_STATUSES == frozenset({"canceled", "cancelled"})
    assert type(CANCELED_STATUSES) is frozenset


@pytest.mark.parametrize("status, expected", [
    pytest.param("canceled", True, id="the canonical spelling is canceled"),
    pytest.param("cancelled", True, id="the legacy spelling is canceled"),
    pytest.param(None, False, id="none is not canceled"),
    pytest.param("", False, id="an empty status is not canceled"),
    pytest.param("pending", False, id="pending is not canceled"),
    pytest.param("started", False, id="started is not canceled"),
    pytest.param("done", False, id="done is not canceled"),
    pytest.param("failed", False, id="failed is not canceled"),
    pytest.param("escalated", False, id="escalated is not canceled"),
    pytest.param("stopped", False, id="stopped is not canceled"),
    pytest.param("Canceled", False, id="a title-case spelling is not canceled"),
    pytest.param("CANCELLED", False, id="an upper-case spelling is not canceled"),
    pytest.param(" canceled", False, id="a leading space is not stripped"),
    pytest.param("canceled ", False, id="a trailing space is not stripped"),
])
def test_is_canceled(status, expected):
    assert is_canceled(status) is expected


def test_canonical_status_maps_the_legacy_spelling():
    assert canonical_status("cancelled") == "canceled"


@pytest.mark.parametrize("value", [
    pytest.param("canceled", id="the canonical spelling comes back itself"),
    pytest.param("started", id="another status comes back itself"),
    pytest.param("Cancelled", id="a title-case legacy spelling comes back itself"),
    pytest.param(None, id="none comes back itself"),
    pytest.param(1, id="an int comes back itself"),
    pytest.param(["cancelled"], id="an unhashable list comes back itself"),
    pytest.param({"status": "cancelled"}, id="an unhashable dict comes back itself"),
])
def test_canonical_status_returns_any_other_value_itself(value):
    assert canonical_status(value) is value
