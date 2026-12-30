from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.models import Attempt, PhaseRun, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.supervisor_plan import PlannedStory


@dataclass(frozen=True)
class MilestonePreflight:
    """What stage 1 of a milestone run read and decided: everything the recorded stage and the engine read afterwards.

    `resumed` is the recorded run as it was loaded, unchanged, and `None` on a fresh run; on a resume `base_branch`,
    `branch_prefix` and `max_concurrent` are the recorded run's. `plan` is the run's census, `levels` its pending waves,
    `tips` its stories' tip branches and `keys` the claim keys the run holds. `run_record` is the run row the recorded
    stage writes, and `run_id` its id. `warnings` holds what the preflight let pass but warns of, in order, each card
    left out of its stack for a lost branch, then, when the preflight was given the tree of the run's start, texts that
    start with `on the board since the run started: `. `rebuilt` maps each card built a second time under cards of other
    stories to the text that says so; it is empty but for a milestone run read with its rows. Equal by value.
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
    warnings: tuple[str, ...] = ()
    rebuilt: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class RecordedMilestoneRun:
    """A milestone run past its recorded stage: its lease held, its run row and its plan rows written.

    `run_id` is the run, `token` the lease token its hold yielded, `rows` the plan rows recorded, keyed by story id and,
    within a story, by subtask id. `checkpoints` are what a resume continues, keyed by card id, and `None` on a fresh
    run. `took_over` is the lease of this run that the hold displaced on a resume, `None` when it displaced none and
    always on a fresh run. `repair_from` is the checkpoint a resume continues the repair walk of the integrated
    branch's check from, `None` when there is none to continue and always on a fresh run. `warnings` is what the
    recorded stage warned of, in order. Equal by value.
    """

    run_id: str
    token: str
    rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]
    checkpoints: dict[str, RunCheckpoint] | None
    took_over: LeaseHolder | None = None
    repair_from: RunCheckpoint | None = None
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class RecordedTaskResume:
    """A resumed `task` run past its recorded stage: its lease held and its `started` rows written.

    `run` is the record the resume runs with, `token` the lease token its hold yielded. `story` and `subtask` are the
    rows as they were loaded and `resumed` the subtask row written; `card` and `parent` the card and its story as the
    board showed them. The walk goes on from `checkpoint`; `ungated` says whether that keeps neither suite nor opt-out.
    `discarded` are the attempts closed as `harness_error`, each with its phase, `took_over` the lease the hold displaced
    (`None` when none), and `warnings` what the recorded stage warned of, in order. Equal by value.
    """

    root: Path
    run: Run
    token: str
    story: StoryRun
    subtask: SubtaskRun
    resumed: SubtaskRun
    card: Card
    parent: Card
    checkpoint: RunCheckpoint
    ungated: bool
    discarded: list[tuple[PhaseRun, Attempt]]
    took_over: LeaseHolder | None
    warnings: tuple[str, ...]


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


@dataclass(frozen=True)
class BoardPreflight:
    """What stage 1 of a board run read and decided: everything the engine reads afterwards, so it never reads the board
    again.

    `levels` are the open milestones' dependency levels and `milestones` is `levels` flattened in level order. `prefixes`
    holds each open milestone's branch prefix, then each of its direct blocker roots'; `bases` the branch each open
    milestone stacks on. `levels_payload` is the run's `levels` value, one `{"level": i, "milestones": [ids]}` per level.
    `adopted` maps each open milestone whose own milestone run was live when the claims were checked, in level order, to
    the id of that run: the engine waits for that run instead of starting one; empty by default. In the plan of a re-read it
    also maps each milestone the board run waited for that is no longer open. `finished` holds the milestones whose run ended `done` in this
    board run, empty at launch. A board run has no run id. Equal by value.
    """

    root: Path
    base_branch: str
    max_concurrent: int
    levels: list[list[CardNode]]
    milestones: list[CardNode]
    prefixes: dict[str, str]
    bases: dict[str, str]
    levels_payload: list[dict[str, Any]]
    adopted: dict[str, str] = field(default_factory=dict)
    finished: frozenset[str] = frozenset()


@dataclass(frozen=True)
class BoardReread:
    """What a re-read of a running board decided.

    `plan` is the new board plan, as `BoardPreflight` holds one; a milestone the board run has started keeps in it the
    prefix and base it started with. `set_aside` maps each open milestone the board run has not started and that is
    not in `plan.milestones` to `"<error type name>: <message>"`, the refusal that left it out of this round. `again`
    maps each milestone of the given plan's `finished` that has a live run of its own to that run's id.
    `warnings` maps each milestone of the plan the board run has not started to what is to be told of a blocker it is built
    on. Equal by value.
    """

    plan: BoardPreflight
    set_aside: dict[str, str]
    again: dict[str, str] = field(default_factory=dict)
    warnings: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class PlanRefused:
    """The board could not be planned: `detail` is why, the text `<error type name>: <message>` of the last refused
    read. Equal by value."""

    detail: str
