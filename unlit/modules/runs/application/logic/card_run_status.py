from typing import Literal

from unlit.kernel.logic.canceled import CANCELED
from unlit.kernel.stop import StopSignal


def card_run_status(status: Literal["done", "escalated", "stopped"], stop: StopSignal) -> str:
    """The status a card run's run row ends with: `canceled` when `stop` carries a cancel request, whatever `status`
    is; otherwise `status`, unchanged, a pause and a triggered stop with no request included."""
    if stop.requested == "cancel":
        return CANCELED
    return status
