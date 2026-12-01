from dataclasses import dataclass
from datetime import datetime
from typing import Literal

LimitKind = Literal["session", "weekly", "other"]


@dataclass(frozen=True)
class LimitHit:
    """A usage-limit hit.

    `resets_at` is timezone-aware, or `None` when the adapter could not tell when the limit resets.
    `raw` is the adapter's own text for the hit.
    """

    kind: LimitKind
    resets_at: datetime | None
    raw: str
