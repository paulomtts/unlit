from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal

WalkStatus = Literal["done", "escalated", "stopped"]
"""How a walk of one subtask ended."""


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
    allowed; nothing ran), `failed` (a command failed) or `stopped` (a stop was requested while it waited for a slot;
    nothing ran). `detail` says why for the last three, `""` otherwise."""

    kind: Literal["verified", "missing", "failed", "stopped"]
    detail: str = ""


@dataclass(frozen=True)
class CheckVerdict:
    """What checking a worktree found: `clean` (every checker command ran and found nothing), `findings` (every command
    ran and at least one finding was reported) or `broken` (a command could not run). `report` is the check's report
    (`clean`, `count`, `findings`, `detail`, `protected`) for `clean` and `findings`, `None` for `broken`; `detail` is
    the message naming the command and why for `broken`, `""` otherwise. Equal by value."""

    kind: Literal["clean", "findings", "broken"]
    report: Mapping[str, object] | None = None
    detail: str = ""


@dataclass(frozen=True)
class WalkEnd:
    """How a walk of one subtask ended: `done`, `escalated` or `stopped`; `failed_phase` the phase it ended at and
    `detail` why, each `None` when there is none."""

    status: WalkStatus
    failed_phase: str | None = None
    detail: str | None = None


@dataclass(frozen=True)
class SubtaskDrive:
    """What one subtask's drive did. Equal by value.

    `status` is how its walk ended. `failed_phase` and `detail` are the phase an escalation ended at and why;
    `before_phase` the phase a stop parked before; `resumed_at` the phase the walk continued from a checkpoint at, `None`
    for a fresh walk or a declined checkpoint. `results` holds each phase's result by phase name, as the walk left them,
    a new empty mapping per drive when none is given. `warnings` are every warning the drive raised, in order, and
    `skipped` the phases the walk skipped, in order.
    """

    status: WalkStatus
    failed_phase: str | None = None
    detail: str | None = None
    before_phase: str | None = None
    resumed_at: str | None = None
    results: Mapping[str, object] = field(default_factory=dict)
    warnings: tuple[str, ...] = ()
    skipped: tuple[str, ...] = ()
