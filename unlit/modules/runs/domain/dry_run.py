from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DryRunPlan:
    """`levels` is one row per dispatch level and `integrate` the integrate plan, each in the key order `--dry-run`
    prints."""

    levels: list[dict[str, Any]]
    integrate: dict[str, Any]
