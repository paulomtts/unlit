from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.domain.published import Card, HarnessAssignment, RunPlace, SavedCheckpoint, SubtaskFacts


@dataclass(frozen=True)
class AgentSettings:
    """How a walk's agent phases are run: the run's launcher mode; a harness and model per role name; the run's default
    attempt timeout in seconds, `None` when it has none, and its overrides per phase name; and the longest wait for a
    usage-limit reset, in hours, 0 never waiting. Each settings value has its own mappings."""

    launcher_mode: str
    harness_map: Mapping[str, HarnessAssignment] = field(default_factory=dict)
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] = field(default_factory=dict)
    max_limit_wait_hours: float = 0.0


@dataclass(frozen=True)
class WalkSubtask:
    """Walk one subtask through the `task` or the `integrate` workflow to an end.

    `story_id` is the story the subtask belongs to; `subtask` its facts; `repo_dir` the repository; `run` the run it
    records into, whose id names the agent `<run_id>:<card_id>`; `agents` how its agent phases run; `commands` the
    verification commands; `card` and `parent_story` the cards its phases read, or `None`; `extra_context` more binding
    keys, none of them a key the engine owns. `stop` is the walk's only stop, or `None`. `resume_from` continues from a
    saved checkpoint instead of the first phase, or is `None`. Each command has its own `extra_context`.
    """

    workflow: Literal["task", "integrate"]
    story_id: str
    subtask: SubtaskFacts
    repo_dir: Path
    run: RunPlace
    agents: AgentSettings
    commands: tuple[str, ...] = ()
    card: Card | None = None
    parent_story: Card | None = None
    extra_context: Mapping[str, object] = field(default_factory=dict)
    stop: StopSignal | None = None
    resume_from: SavedCheckpoint | None = None
