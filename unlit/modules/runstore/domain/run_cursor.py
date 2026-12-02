from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True)
class AllProjects:
    """The type of `ALL_PROJECTS`: passed as `project_id`, it lists every project's runs. A type of its own, so "no
    filter" is never `None`, which means "this repository has no project row". Any two values are equal."""


ALL_PROJECTS: Final = AllProjects()
"""The one `AllProjects` value callers pass."""


@dataclass(frozen=True)
class RunCursor:
    """Where a listing page starts: the rows strictly after this run in listing order. `started_at` is the run's stored
    column text, not a parsed value, so the keyset compares exactly as the listing sorts."""

    started_at: str | None
    id: str
