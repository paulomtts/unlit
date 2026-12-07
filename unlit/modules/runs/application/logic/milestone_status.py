from collections.abc import Mapping
from typing import Any

from unlit.kernel.logic.canceled import CANCELED, CANCELED_STATUSES
from unlit.modules.runs.domain.models import BoardStatus


def milestone_status(payload: Mapping[str, Any]) -> BoardStatus:
    """A milestone run's payload read as a board status.

    `done` is `True`: `done`. Else either cancel key (`canceled`, `cancelled`) is `True`: `canceled`, never the legacy
    spelling. Else `escalated` is `True`, a paused escalation included: `escalated`. Else `paused` is `True`: `stopped`.
    Any other shape, a truthy value that is not `True` included, is not clean, so it is `escalated`.
    """
    if payload.get("done") is True:
        return "done"
    if any(payload.get(name) is True for name in CANCELED_STATUSES):
        return CANCELED
    if payload.get("escalated") is True:
        return "escalated"
    if payload.get("paused") is True:
        return "stopped"
    return "escalated"
