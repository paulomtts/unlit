from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict

from unlit.kernel.logic.canceled import canonical_status

RunStatus = Annotated[
    Literal["pending", "started", "done", "failed", "escalated", "stopped", "canceled"],
    BeforeValidator(canonical_status),
]
"""The status of a run as a summary reads it: the seven values of the run records' status, in their order. The legacy
spelling `cancelled` is read as `canceled`; any other value outside the seven fails validation."""


class RunLease(BaseModel):
    """The `lease` of one `unlit runs` entry: `unlit status`'s lease without `acquired_at`.

    `pid`, `host` and `heartbeat_at` are nullable; `heartbeat_at` is the stored ISO text. `RunQueries.list_runs` never
    fills it.
    """

    model_config = ConfigDict(extra="forbid")

    live: bool
    pid: int | None
    host: str | None
    heartbeat_at: str | None
    accepting: bool


class ProgressCount(BaseModel):
    """`done` of `total` rows at one level of a run's tree (`stories` or `subtasks`). Only status `done` counts toward
    `done`; every other status, `failed`, `escalated`, `stopped` and `cancelled` included, counts toward `total`
    alone."""

    model_config = ConfigDict(extra="forbid")

    done: int
    total: int


class ProgressCurrent(BaseModel):
    """The step a run is in, read from rows only: the `started` phase's subtask `card`, its `phase` name, and the highest
    `attempt` number recorded for that phase, or `None` before its first attempt row."""

    model_config = ConfigDict(extra="forbid")

    card: str
    phase: str
    attempt: int | None


class RunProgress(BaseModel):
    """The `progress` of one `unlit runs` entry, counted from the run's `stories`, `subtasks`, `phases` and `attempts`
    rows.

    `current` is required: `None` says no phase is `started`.
    """

    model_config = ConfigDict(extra="forbid")

    stories: ProgressCount
    subtasks: ProgressCount
    current: ProgressCurrent | None


class RunProject(BaseModel):
    """The `project` of one `unlit runs` entry: the run's project id and that project's `repo_dir`, the path the project
    is keyed by. It may be spelled differently from the run's own `repo_dir`, the path the run recorded; neither is
    rewritten."""

    model_config = ConfigDict(extra="forbid")

    id: int
    repo_dir: Path


class RunSummary(BaseModel):
    """One run's row, without the tree hanging off it, validated so a projection that drifted fails loudly.

    `milestone_id` is the milestone card id the run recorded, `None` on a `unlit run --card` run. `card_id` is the single
    subtask card a `task` (`unlit run --card`) run records, `None` for any other workflow or before that subtask row is
    written. `story_id` is the run's `config.story_id`: the story card a `unlit run --story` run drives, `None` on any
    other run. `lease` is the run's lease, `None` when it has none; `RunQueries.list_runs` never fills it. `progress` is
    how far the run has got; `RunQueries.list_runs` always fills it, and it is `None` only on a summary built by hand.
    `project` is the run's project; `RunQueries.list_runs` always fills it, and leaves it `None` only when the run names
    no `projects` row. The field order is the order a `unlit runs` entry prints.
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    workflow: str
    repo_dir: Path
    base_branch: str
    branch_prefix: str
    status: RunStatus
    started_at: datetime | None = None
    milestone_id: str | None = None
    card_id: str | None = None
    story_id: str | None = None
    lease: RunLease | None = None
    progress: RunProgress | None = None
    project: RunProject | None = None
