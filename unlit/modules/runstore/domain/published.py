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


@dataclass(frozen=True)
class FloorEntry:
    """The agent-phase turn a checkpoint names, `phase` on loop `loop`, and the run `source_run` and attempt count
    `floor` its floor came from."""

    phase: str
    loop: int
    source_run: str
    floor: int


@dataclass(frozen=True)
class CheckpointEntry:
    """One checkpoint of a subtask's agent as written: the workflow's name and digest, `reason` (`turn`, `parked`,
    `done` or `escalated`), the agent's state, when it was saved, and its floor, `None` when it names none."""

    workflow: str
    digest: str
    reason: str
    agent: dict
    saved_at: datetime
    floor: FloorEntry | None
