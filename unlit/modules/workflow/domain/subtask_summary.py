"""What the walk did to one subtask."""

from dataclasses import dataclass, field
from typing import Any, Literal

SubtaskStatus = Literal["done", "escalated", "stopped"]
"""How the walk left a subtask."""


@dataclass
class SubtaskSummary:
    """What the walk did to one subtask, filled in place as it goes.

    It is returned, not raised, so a caller can tell a clean `done` from a `done` carrying warnings. Each summary has
    its own `results`, `skipped` and `warnings`; two summaries are equal when every field is.
    """

    status: SubtaskStatus = "done"
    results: dict[str, Any] = field(default_factory=dict)
    skipped: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    failed_phase: str | None = None
    detail: str | None = None
    before_phase: str | None = None
    """The phase a `stopped` subtask would have run next; `None` for any other status."""
    resumed_at: str | None = None
    """The phase a resumed walk continued at; `None` for a fresh walk, or for a resume that started over."""
