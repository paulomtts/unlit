from typing import Any

CANCELED = "canceled"
"""The run-cancel status."""

LEGACY_CANCELED = "cancelled"
"""The legacy spelling of `CANCELED`, still accepted wherever a status is read."""

CANCELED_STATUSES: frozenset[str] = frozenset({CANCELED, LEGACY_CANCELED})
"""Every spelling of the run-cancel status."""


def is_canceled(status: str | None) -> bool:
    """Whether `status` is a run-cancel status, in either spelling.

    Exact match only: no case folding or stripping. `None` is not canceled.
    """
    return status in CANCELED_STATUSES


def canonical_status(status: Any) -> Any:
    """`CANCELED` for exactly `LEGACY_CANCELED`; any other value, of any type, is returned unchanged."""
    return CANCELED if status == LEGACY_CANCELED else status
