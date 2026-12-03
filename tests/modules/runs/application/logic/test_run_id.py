import re
from datetime import datetime, timezone

import pytest

from unlit.modules.runs.application.logic.run_id import RUN_ID_TIME_FORMAT, mint_run_id

NOW = datetime(2026, 9, 30, 12, 34, 56, tzinfo=timezone.utc)


def test_run_id_time_format_keeps_its_value():
    assert RUN_ID_TIME_FORMAT == "%Y%m%dT%H%M%SZ"


@pytest.mark.parametrize("card_id, run_id", [
    pytest.param("46244d0e-1111-2222-3333-444455556666", "20260930T123456Z-46244d0e", id="lowercase-id"),
    pytest.param("46244D0E-1111-2222-3333-444455556666", "20260930T123456Z-46244d0e", id="uppercase-id"),
])
def test_mint_run_id_is_the_utc_timestamp_dash_the_short_id(card_id, run_id):
    assert mint_run_id(card_id, NOW) == run_id


@pytest.mark.parametrize("card_id, message", [
    pytest.param("not-a-card", "not a card id: 'not-a-card'", id="not-a-card"),
    pytest.param("", "not a card id: ''", id="empty"),
])
def test_mint_run_id_refuses_what_is_not_a_card_id(card_id, message):
    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        mint_run_id(card_id, NOW)
    assert str(raised.value) == message
