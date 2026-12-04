from datetime import UTC, datetime

import pytest

from tests.modules.runs.builders import a_checkpoint
from unlit.modules.runs.application.logic.reset_payload import reset_payload
from unlit.modules.runs.domain.claims import LeaseHolder

CANCELED_MESSAGE = (
    "run r1 is canceled; `unlit resume r1` refuses it, and a relaunch starts its cards from their first phase"
)

ALREADY_MESSAGE = "run r1 was already canceled; nothing was written"

TOOK = LeaseHolder(run_id="r1", pid=7, host="old", heartbeat_at=datetime(2026, 10, 7, 11, 50, tzinfo=UTC))

OWN = a_checkpoint("card-1", 3, "turn", run_id="r1")

OTHER = a_checkpoint("card-1", 4, "turn", run_id="r0")


def card(card_id: str, workflow: str, open_in: str | None) -> dict[str, object]:
    return {"card_id": card_id, "workflow": workflow, "open_in": open_in}


@pytest.mark.parametrize("given, expected", [
    pytest.param(
        {"previous_status": "stopped", "already": False, "cards": [("card-1", "task", None)], "took_over": None},
        {"run_id": "r1", "previous_status": "stopped", "status": "canceled", "already_canceled": False,
         "cards": [card("card-1", "task", None)], "message": CANCELED_MESSAGE},
        id="new-reset",
    ),
    pytest.param(
        {"previous_status": "canceled", "already": True, "cards": [], "took_over": None},
        {"run_id": "r1", "previous_status": "canceled", "status": "canceled", "already_canceled": True,
         "cards": [], "message": ALREADY_MESSAGE},
        id="already",
    ),
    pytest.param(
        {"previous_status": "stopped", "already": False, "cards": [("card-1", "task", OWN)], "took_over": None},
        {"run_id": "r1", "previous_status": "stopped", "status": "canceled", "already_canceled": False,
         "cards": [card("card-1", "task", None)], "message": CANCELED_MESSAGE},
        id="own-row-is-open",
    ),
    pytest.param(
        {"previous_status": "stopped", "already": False, "cards": [("card-1", "task", OTHER)], "took_over": None},
        {"run_id": "r1", "previous_status": "stopped", "status": "canceled", "already_canceled": False,
         "cards": [card("card-1", "task", "r0")], "message": CANCELED_MESSAGE},
        id="another-run-keeps-it-open",
    ),
    pytest.param(
        {"previous_status": "escalated", "already": False, "took_over": None,
         "cards": [("card-2", "task", None), ("card-1", "integrate", OTHER), ("card-1", "task", None)]},
        {"run_id": "r1", "previous_status": "escalated", "status": "canceled", "already_canceled": False,
         "cards": [card("card-2", "task", None), card("card-1", "integrate", "r0"), card("card-1", "task", None)],
         "message": CANCELED_MESSAGE},
        id="cards-in-order",
    ),
    pytest.param(
        {"previous_status": "stopped", "already": False, "cards": [], "took_over": TOOK},
        {"run_id": "r1", "previous_status": "stopped", "status": "canceled", "already_canceled": False,
         "cards": [], "message": CANCELED_MESSAGE,
         "took_over": {"pid": 7, "host": "old", "heartbeat_at": "2026-10-07T11:50:00+00:00"}},
        id="took-over",
    ),
])
def test_the_payload_reports_the_reset_and_what_a_relaunch_continues(given, expected):
    found = reset_payload("r1", **given)

    assert (list(found), found) == (list(expected), expected)
