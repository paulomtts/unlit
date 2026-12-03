"""The records a run's journal writes, as the module hands them out."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class PhaseEntry:
    """One phase of a subtask as written: `kind` is `agent` or `deterministic`; `status` a run status (`pending`,
    `started`, `done`, `failed`, `escalated`, `stopped`, `canceled`); `ended_at` is `None` while the phase runs;
    `detail` is the phase's note, `None` when it has none."""

    name: str
    kind: str
    status: str
    started_at: datetime | None
    ended_at: datetime | None
    detail: str | None


@dataclass(frozen=True)
class SubtaskEntry:
    """One subtask as written, without its phases: its card, its branch and the branch it is based on, a run status,
    and its worktree, `None` before there is one."""

    card_id: str
    branch: str
    base_branch: str
    status: str
    worktree_path: Path | None
