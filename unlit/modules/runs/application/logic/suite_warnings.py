from collections.abc import Mapping, Sequence
from typing import Any


def kept_suite_warnings(commands: Sequence[str], kept: list[str] | None) -> list[str]:
    """`[f"verification: kept from checkpoint: {kept!r}"]` when `commands` is not empty, `kept` is not `None` and
    `list(commands)` differs from `kept`; else `[]`."""
    if commands and kept is not None and list(commands) != kept:
        return [f"verification: kept from checkpoint: {kept!r}"]
    return []


def replaced_suite_warning(commands: Sequence[str], recorded: Sequence[str]) -> str | None:
    """`f"verification: replaced in run record: {list(recorded)!r}"` when `commands` is not empty and differs from
    `recorded`, compared as lists; else `None`."""
    if commands and list(commands) != list(recorded):
        return f"verification: replaced in run record: {list(recorded)!r}"
    return None


def with_trailing_warnings(payload: Mapping[str, Any], *warnings: str | None) -> dict[str, Any]:
    """A copy of `payload`. When any of `warnings` is not `None`, the copy's `warnings` is a new list: `payload`'s own
    (none when it has no `warnings` key), then each of `warnings` that is not `None`, in order; a missing key is added
    last. Every other key is kept in place, and `payload` is not changed."""
    added = [each for each in warnings if each is not None]
    if not added:
        return dict(payload)
    return {**payload, "warnings": [*payload.get("warnings", []), *added]}
