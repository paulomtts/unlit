from datetime import datetime, timedelta, timezone

import pytest

from unlit.kernel.logic.iso import iso


@pytest.mark.parametrize("value, encoded", [
    pytest.param(None, None, id="no timestamp stays None"),
    pytest.param(
        datetime(2026, 10, 7, 12, 30, tzinfo=timezone.utc),
        "2026-10-07T12:30:00+00:00",
        id="a UTC timestamp is ISO-8601 text with its offset",
    ),
    pytest.param(
        datetime(2026, 10, 7, 12, 30, 0, 123456, tzinfo=timezone(timedelta(hours=-3))),
        "2026-10-07T12:30:00.123456-03:00",
        id="microseconds and a non-UTC offset are kept as given",
    ),
])
def test_iso_is_the_column_encoding_of_a_timestamp(value: datetime | None, encoded: str | None):
    assert iso(value) == encoded
