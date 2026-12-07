from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class TipMerge:
    """What merging one tip did: whether git stopped on a conflict, left in progress, whether the tip was already
    merged, and the unmerged `files` in git's order."""

    conflict: bool
    already_merged: bool
    files: tuple[str, ...]


@dataclass(frozen=True)
class SuiteVerdict:
    """A verification suite's verdict: `verified` (passed, or empty and allowed to be skipped), `missing` (empty and not
    allowed; nothing ran) or `failed` (a command failed). `detail` says why for the last two, `""` otherwise."""

    kind: Literal["verified", "missing", "failed"]
    detail: str = ""


@dataclass(frozen=True)
class WalkEnd:
    """How a walk of one subtask ended: `done`, `escalated` or `stopped`; `failed_phase` the phase it ended at and
    `detail` why, each `None` when there is none."""

    status: Literal["done", "escalated", "stopped"]
    failed_phase: str | None = None
    detail: str | None = None
