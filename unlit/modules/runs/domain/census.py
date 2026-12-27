from dataclasses import dataclass

from unlit.modules.runs.domain.published import CardNode


@dataclass(frozen=True)
class StoryMatch:
    """A story card and the root card it sits under."""

    milestone: CardNode
    story: CardNode


@dataclass(frozen=True)
class SubtaskPlan:
    """One subtask of a story, as the census reports it.

    `branch` is the branch a run recorded for a built subtask; `None` means the branch follows from the title and id.
    """

    id: str
    title: str
    status: str
    branch: str | None = None


@dataclass(frozen=True)
class StoryPlan:
    """One story of the milestone, with its subtasks in execution order."""

    id: str
    title: str
    status: str
    blocked_by: list[str]
    subtasks: list[SubtaskPlan]


@dataclass(frozen=True)
class Census:
    """A milestone flattened: its title and its stories in execution order."""

    milestone_title: str
    stories: list[StoryPlan]
