from datetime import datetime

from unlit.kernel.logic.short_id import short_id

RUN_ID_TIME_FORMAT = "%Y%m%dT%H%M%SZ"
"""Sortable, path-safe, second-resolution UTC: the time part of a run id."""


def mint_run_id(card_id: str, now: datetime) -> str:
    """`<now as RUN_ID_TIME_FORMAT>-<short card id>`, `now` used as given.

    A `card_id` that is not 32 hex digits once its dashes are dropped raises `ValueError("not a card id: ...")`.
    """
    return f"{now.strftime(RUN_ID_TIME_FORMAT)}-{short_id(card_id)}"
