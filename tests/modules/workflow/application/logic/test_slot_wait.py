from unlit.modules.workflow.application.logic.slot_wait import SLOT_INTERRUPTED_DETAIL, SLOT_POLL, slot_waiting_detail
from unlit.modules.workflow.domain.slots import SlotAnswer


def test_the_poll_is_five_seconds():
    assert SLOT_POLL == 5.0


def test_the_interrupted_detail_is_fixed():
    assert SLOT_INTERRUPTED_DETAIL == "slot wait interrupted by a stop request"


def test_the_waiting_detail_names_class_running_limit_and_reason():
    full = SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="limit")
    uncounted = SlotAnswer(hold=None, changes=(), limit=2, running=-1, reason="busy")

    assert slot_waiting_detail("gate", full) == "waiting for a gate slot: 1 running, limit 1 (limit)"
    assert slot_waiting_detail("agent", uncounted) == "waiting for a agent slot: -1 running, limit 2 (busy)"
