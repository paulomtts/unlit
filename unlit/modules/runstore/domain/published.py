"""The values the module hands out as they are: the records a run's journal writes, the stored run tree and its config,
the answer to a control request, the cost of a step, and the error a bound store raises when its lease is lost."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Self

from unlit.kernel.stop import Command
from unlit.modules.runstore.domain.errors import LeaseLostError as LeaseLostError
from unlit.modules.runstore.domain.lease_row import ControlRow
from unlit.modules.runstore.domain.run_config import CheckConfig as CheckConfig
from unlit.modules.runstore.domain.run_config import HarnessAssignment as HarnessAssignment
from unlit.modules.runstore.domain.run_config import RunConfig as RunConfig
from unlit.modules.runstore.domain.run_tree import Attempt as Attempt
from unlit.modules.runstore.domain.run_tree import Dispatch as Dispatch
from unlit.modules.runstore.domain.run_tree import PhaseRun as PhaseRun
from unlit.modules.runstore.domain.run_tree import Run as Run
from unlit.modules.runstore.domain.run_tree import StoryRun as StoryRun
from unlit.modules.runstore.domain.run_tree import SubtaskRun as SubtaskRun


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


@dataclass(frozen=True)
class ControlRecord:
    """The answer to a pause or cancel request: `row` is the request reported (the one just recorded, or the earlier one
    of the lease's life that covers it), `already` whether an earlier one covered it (then nothing was recorded), and
    `effective` the strongest command now recorded for the lease's life, `cancel` over `pause`."""

    row: ControlRow
    already: bool
    effective: Command


@dataclass(frozen=True)
class HolderEntry:
    """The lease that holds a run: the run, the holder's pid and host, and its last heartbeat."""

    run_id: str
    pid: int
    host: str
    heartbeat_at: datetime


@dataclass(frozen=True)
class ClaimEntry:
    """A claim key and the live lease of the run that holds it."""

    key: str
    holder: HolderEntry


@dataclass(frozen=True)
class SavedEntry:
    """One saved checkpoint as the store holds it: its run, its card, its sequence number, and the checkpoint."""

    run_id: str
    card_id: str
    seq: int
    checkpoint: CheckpointEntry


@dataclass(frozen=True)
class QueuedEntry:
    """One queued board comment: the run that queued it, its card, its key, its body as queued, and how many posts of it
    failed."""

    run_id: str
    card_id: str
    key: str
    body: str
    failed_attempts: int


@dataclass(frozen=True)
class StepCostEntry:
    """What one step of class `kind` cost on this machine: its wall and CPU seconds and its peak resident memory in KiB,
    each above 0."""

    kind: str
    wall_seconds: float
    cpu_seconds: float
    peak_rss_kb: int

    @classmethod
    def from_payload(cls, kind: str, payload: Mapping[str, Any]) -> Self | None:
        """The entry of class `kind` a `step_cost` payload records, or `None` when it is not a cost: `wall_seconds` and
        `cpu_seconds` must each be an `int` or `float` (not a `bool`), finite and above 0, and `peak_rss_kb` an `int`
        (not a `bool`) above 0. Other keys are ignored."""
        wall, cpu, rss = payload.get("wall_seconds"), payload.get("cpu_seconds"), payload.get("peak_rss_kb")
        if not (_is_seconds(wall) and _is_seconds(cpu) and _is_kilobytes(rss)):
            return None
        return cls(kind, float(wall), float(cpu), int(rss))


def _is_seconds(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value) and value > 0


def _is_kilobytes(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0
