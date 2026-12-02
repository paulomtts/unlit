from dataclasses import dataclass
from typing import Literal

MismatchKind = Literal["stale", "foreign"]
"""`stale` is a value the journal recorded for that node at some seq (or a node the projection lacks), which a rebuild
repairs; `foreign` is a value no journal line ever recorded for that node (or a node no line created), written outside
the store."""


@dataclass(frozen=True)
class Mismatch:
    """One place the projection disagrees with the replayed journal.

    `node` is keyed by the journal's own coordinates `story`, `card`, `phase`, `attempt`, all `None` for the run.
    `field` is `"status"` for a status mismatch and `None` for a shape mismatch, where `journal`/`projection` is the
    status on the side that has the node and `None` on the side that lacks it.
    """

    node: dict[str, str | int | None]
    field: Literal["status"] | None
    journal: str | None
    projection: str | None
    kind: MismatchKind
