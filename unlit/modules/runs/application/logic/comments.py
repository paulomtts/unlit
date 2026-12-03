from collections.abc import Mapping
from typing import Any

CAP = 1500
"""No body a composer returns is longer than this many characters, unless its first and last lines alone are."""


ELLIPSIS = "…"
"""The one character that opens a truncation marker."""


_REASON_FIELDS = {
    "validate_spec": "reason",
    "validate_plan": "reason",
    "implement": "blocked_reason",
    "review": "unresolved_blockers",
}


def key(run_id: str, card_id: str, event: str) -> str:
    """The idempotency key `<run_id>/<card_id>/<event>`."""
    return f"{run_id}/{card_id}/{event}"


def _field(value: Any, name: str) -> Any:
    """`name` read by key off a mapping, else by attribute; `None` when absent. Never raises."""
    if isinstance(value, Mapping):
        return value.get(name)
    return getattr(value, name, None)


def agent_reason(results: Mapping[str, Any], failed_phase: str) -> str | None:
    """The agent's own explanation of `failed_phase`'s failure, or `None`.

    One field per phase: `reason` for `validate_spec` and `validate_plan`, `blocked_reason` for `implement`,
    `unresolved_blockers` for `review` (its non-empty items joined with `"; "`). Another phase, a missing entry, an
    unreadable value, or a blank string gives `None`; any other string is returned as it is.
    """
    name = _REASON_FIELDS.get(failed_phase)
    if name is None:
        return None
    value = _field(results.get(failed_phase), name)
    if isinstance(value, (list, tuple)):
        value = "; ".join(str(item) for item in value if item)
    if not isinstance(value, str) or not value.strip():
        return None
    return value
