from collections.abc import Mapping
from dataclasses import dataclass, field

from unlit.modules.runs.domain.published import CardNode


@dataclass(frozen=True)
class StoryMatch:
    """A story card and the root card it sits under."""

    milestone: CardNode
    story: CardNode


@dataclass(frozen=True)
class SubtaskPlan:
    """One subtask of a story, as the census reports it.

    `branch` is the branch a run recorded for a subtask it built or began; `None` means the branch follows from the title
    and id.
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


@dataclass(frozen=True)
class RecordedWork:
    """What a run built and began, read from its rows.

    `branches` maps every subtask whose row is `done` to the branch that row records, and `begun` every other subtask the
    run worked on to its row's. `kept` holds the ids among the keys of `branches` that stay links of their story's stack
    when they are canceled or archived. `stories` holds the id of every story the run has a row for, whatever its status.
    `unmarked` holds the ids among the keys of `branches` whose card reads not started only because the run's marks did
    not reach the board. `completed` holds the ids among the keys of `begun` whose work the run had finished.
    """

    branches: Mapping[str, str]
    kept: frozenset[str]
    stories: frozenset[str]
    begun: Mapping[str, str] = field(default_factory=dict)
    unmarked: frozenset[str] = frozenset()
    completed: frozenset[str] = frozenset()


@dataclass(frozen=True)
class StackLink:
    """A finished subtask a run did not build, whose branch a new plan must look up.

    `card` is the census's subtask. `before` holds the subtasks before it in its story, nearest first, `()` for the first
    subtask of a story. `needed` is True when a missing branch for `card` refuses the plan, False when it is left to
    Integrate.
    """

    card: SubtaskPlan
    before: tuple[SubtaskPlan, ...]
    needed: bool


@dataclass(frozen=True)
class ForeignCut:
    """A card a run built that a new plan would build again on a base that does not hold the one its branch was cut from.

    `card_id` is the card's full id, `branch` its row's branch, `recorded` its row's base branch and `planned` the base
    the plan gives it.
    """

    card_id: str
    branch: str
    recorded: str
    planned: str
