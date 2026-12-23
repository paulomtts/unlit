"""What a deterministic step runs in, and its verdict."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from unlit.modules.workflow.domain.subtask import SubtaskFacts

LOG_DIR_PARAMETER = "log_dir"
"""The parameter a step declares to be handed its attempt folder."""

RUN_ID_PARAMETER = "run_id"
"""The parameter a step declares to be handed the run's id."""

NICE_PARAMETER = "nice"
"""The parameter a step declares to be handed the niceness its verification commands run at."""


@dataclass(frozen=True)
class RunPlace:
    """The run a step runs in, and the run's folder. `run_id` is never empty: a walk with no run has no `RunPlace`."""

    run_id: str
    folder: Path

    def __post_init__(self) -> None:
        if not self.run_id:
            raise ValueError("a run id is never empty: a walk with no run has no RunPlace")


@dataclass(frozen=True)
class StepSettings:
    """What a step runner is bound to: the story, the subtask, the run, `None` when the walk has no run (then a step
    gets neither an attempt folder nor a run id), `gates_max`, the most `gate` slots the step runner's process may
    hold at once, `None` leaving the limit to the machine's governor, and `gate_nice`, the repository's niceness for a
    step's verification commands, `None` leaving it to the machine's."""

    story_id: str
    subtask: SubtaskFacts
    run: RunPlace | None
    gates_max: int | None = None
    gate_nice: int | None = None


@dataclass(frozen=True)
class StepOutcome:
    """One deterministic phase's verdict, already recorded.

    `result` and `skip_to` are set only when `ok`; `detail` only when not `ok`. `warnings` are the gate warnings of
    this run of the phase, kept on failure too; each outcome has its own list. `gate_failed` is `True` only when the
    outcome is not `ok` because a gate returned a failing verdict.
    """

    ok: bool
    result: Any = None
    detail: str | None = None
    warnings: list[str] = field(default_factory=list)
    skip_to: str | None = None
    gate_failed: bool = False
