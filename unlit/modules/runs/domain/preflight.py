from dataclasses import dataclass
from pathlib import Path

from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.models import Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.runs.domain.supervisor_plan import PlannedStory


@dataclass(frozen=True)
class MilestonePreflight:
    """What stage 1 of a milestone run read and decided: everything the recorded stage and the engine read afterwards.

    `resumed` is the recorded run as it was loaded, unchanged, and `None` on a fresh run; on a resume `base_branch`,
    `branch_prefix` and `max_concurrent` are the recorded run's. `plan` is the run's census, `levels` its pending waves,
    `tips` its stories' tip branches and `keys` the claim keys the run holds. `run_record` is the run row the recorded
    stage writes, and `run_id` its id. Equal by value.
    """

    root: Path
    resumed: Run | None
    milestone_card: CardNode
    plan: Census
    levels: list[list[PlannedStory]]
    tips: list[dict[str, str]]
    keys: list[str]
    base_branch: str
    branch_prefix: str
    max_concurrent: int
    run_id: str
    run_record: Run


@dataclass(frozen=True)
class CardPreflight:
    """What stage 1 of a card run read and decided: everything the recorded stage and the engine read afterwards.

    `card` is the card the run drives and `parent` the card it sits under, both as the board showed them. `branch` is
    the card's task branch, `worktree` the folder it is checked out in, `base_branch` the branch it starts from and
    `claims` the claim keys the run holds. `run_record`, `story` and `subtask` are the `started` rows the recorded stage
    writes, and `run_id` the run's id. Equal by value.
    """

    root: Path
    card: Card
    parent: Card
    branch: str
    worktree: Path
    base_branch: str
    claims: list[str]
    run_id: str
    run_record: Run
    story: StoryRun
    subtask: SubtaskRun
