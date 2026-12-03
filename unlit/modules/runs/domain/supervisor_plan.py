from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.stack import RootPlan


@dataclass(frozen=True)
class PlannedStory:
    """One pending story with its dispatch level and its stack geometry.

    `bases` maps every subtask of the story's full ordered list, finished ones included, to the branch it stacks on, so
    a finished first subtask still anchors the second. `tip` is the branch the story's stack ends on.
    """

    story: StoryPlan
    level: int
    bases: dict[str, str]
    tip: str


@dataclass(frozen=True)
class SupervisorPlan:
    """What the supervisor schedules.

    `stories` is every census story, finished ones included, in census order; `roots` and `tips` cover all of them,
    keyed by story id. `levels` are the pending stories' waves, and `rows` their recorded story and subtask rows.
    `checkpoints`, keyed by card id, are what a resume continues (empty by default, a new mapping per plan); `resuming`
    marks a resumed run.
    """

    stories: tuple[StoryPlan, ...]
    levels: tuple[tuple[PlannedStory, ...], ...]
    roots: dict[str, RootPlan]
    tips: dict[str, str]
    rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]
    checkpoints: Mapping[str, Any] = field(default_factory=dict)
    resuming: bool = False

    @property
    def planned(self) -> dict[str, PlannedStory]:
        """The pending stories by id, in wave order and, within a wave, in the wave's order."""
        return {planned.story.id: planned for level in self.levels for planned in level}
