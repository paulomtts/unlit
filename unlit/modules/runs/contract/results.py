from dataclasses import dataclass
from pathlib import Path

from unlit.modules.runs.domain.published import Launcher, RecordedSettings


@dataclass(frozen=True)
class RunReported:
    """The run ended and `report` is its report, whatever its end: a card run's payload, a story or milestone run's
    report, or a board run's payload, `ok` false included."""

    report: dict[str, object]


@dataclass(frozen=True)
class RunDetached:
    """The run was handed to a detached child, and `payload` says where: a card, story or milestone run's `run_id`,
    `pid`, `log` and `detached`; a board run's `board`, `detached`, `pid`, `log`, `report` and `levels`."""

    payload: dict[str, object]


@dataclass(frozen=True)
class RunPreviewed:
    """Nothing ran and nothing was written; `preview` is what a fresh run of the target would do: a milestone's or a
    story's `max_concurrent`, `levels`, `already_done` and `integrate` (`None` for a story), or the board's `board`,
    `max_concurrent` and `levels`, each level's milestones with their own plan."""

    preview: dict[str, object]


@dataclass(frozen=True)
class StoryNotFound:
    """No story card, or more than one, matches what was asked, or the card it names is not a story; nothing ran."""

    message: str


@dataclass(frozen=True)
class StoryBlocked:
    """The story `story_id` has direct blockers, the ids in `blockers`, that are still open or not `done` with their
    last subtask's branch not local; nothing ran."""

    story_id: str
    blockers: tuple[str, ...]
    message: str


@dataclass(frozen=True)
class MilestoneNotFound:
    """No root card, or more than one, matches the milestone asked for; nothing ran."""

    message: str


@dataclass(frozen=True)
class SiblingsUnordered:
    """Some sibling cards could not be ordered: their `blocked_by` edges form a cycle; nothing ran."""

    message: str


@dataclass(frozen=True)
class BlockerCycle:
    """The `blocked_by` edges among the stories, or among the milestones, form a cycle; nothing ran."""

    message: str


@dataclass(frozen=True)
class MilestoneBlockers:
    """A milestone would stack on two or more blockers at once; nothing ran."""

    message: str


@dataclass(frozen=True)
class RunRefused:
    """An input was refused before anything ran: a bad bound, a missing or relative input, a blank or shared prefix, an
    isolation this host cannot start, an existing board log, or a refused step input; `message` says which and why,
    and `kind` is the refusing error's class name."""

    message: str
    kind: str = "ValueError"


@dataclass(frozen=True)
class ParentlessCard:
    """The card asked for has no parent card, so it cannot be run alone; nothing ran."""

    message: str


@dataclass(frozen=True)
class Claimed:
    """A card or branch the run needs, the claim `key`, is held by the live run `run_id`; nothing ran."""

    key: str
    run_id: str
    message: str


@dataclass(frozen=True)
class RunIsLive:
    """The run `run_id` is still driven by another live process; nothing ran."""

    run_id: str
    message: str


@dataclass(frozen=True)
class BoardFailed:
    """A board operation failed; `error_type` names the board's kind of failure, or is `None`."""

    message: str
    error_type: str | None


@dataclass(frozen=True)
class RecordsRefused:
    """The run store refused a write or a read; `kind` is the refusal's name as the store reports it and `message` the
    store's text alone."""

    kind: str
    message: str


@dataclass(frozen=True)
class RepositoryBusy:
    """The repository's git lock was not obtained within its wait; `repo` is the repository as the lock was asked for
    it."""

    repo: str
    message: str


@dataclass(frozen=True)
class WorkflowStepFailed:
    """A workflow step failed: git failed or a verification command could not start."""

    message: str


@dataclass(frozen=True)
class WalkFailed:
    """The workflow refused a walk."""

    message: str


@dataclass(frozen=True)
class CheckpointMismatched:
    """A checkpoint to continue was saved under another digest of its workflow."""

    message: str


RunResult = (
    RunReported
    | RunDetached
    | RunPreviewed
    | StoryNotFound
    | StoryBlocked
    | MilestoneNotFound
    | SiblingsUnordered
    | BlockerCycle
    | MilestoneBlockers
    | RunRefused
    | ParentlessCard
    | Claimed
    | RunIsLive
    | BoardFailed
    | RecordsRefused
    | RepositoryBusy
    | WorkflowStepFailed
    | WalkFailed
    | CheckpointMismatched
)
"""What starting a run answers: `RunReported` with the run's report, `RunDetached` with a detached run's hand-off,
`RunPreviewed` with a dry run's preview, or the one variant naming why it stopped short."""


@dataclass(frozen=True)
class ControlRequested:
    """The request is recorded, or an earlier one already covers it: `data` is the answer, with `run_id`, `command`,
    `effective`, `requested_at`, `already_requested` and `message`."""

    data: dict[str, object]


@dataclass(frozen=True)
class ControlRefused:
    """The request was refused and nothing was recorded: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


PauseResult = ControlRequested | ControlRefused
"""What asking a run to pause answers."""

CancelResult = ControlRequested | ControlRefused
"""What asking a run to cancel answers."""


@dataclass(frozen=True)
class RunReset:
    """The run is canceled, or already was: `data` is the answer, with `run_id`, `previous_status`, `status`,
    `already_canceled`, `cards` (each `card_id`, `workflow` and `open_in`), `message`, and `took_over` when a dead
    holder's lease was taken over."""

    data: dict[str, object]


@dataclass(frozen=True)
class ResetRefused:
    """The reset was refused and nothing was written: `kind` is the envelope's error type, `message` its text."""

    kind: str
    message: str


ResetResult = RunReset | ResetRefused
"""What closing a run nobody is driving answers."""


@dataclass(frozen=True)
class RunResumed:
    """The run was picked back up: `data` is the report of the run driven to an end. A `task` run's has `run_id`,
    `card_id`, `story_id`, `branch`, `base_branch`, `worktree`, `status`, `failed_phase`, `detail`, `skipped`,
    `warnings`, `resumed_from`, `discarded_attempts`, and `took_over` when a dead holder's lease was taken over; a
    `milestone` run's is its run's report with `resumed: true`. A detached resume's is `run_id`, `pid`, `log` and
    `detached: true`. Any one's `warnings` ends with the isolation warning, then the replaced-suite warning, when there
    are."""

    data: dict[str, object]


@dataclass(frozen=True)
class ResumeRefused:
    """The resume was refused or stopped short: `kind` is the envelope's error type, `message` its text."""

    kind: str
    message: str


@dataclass(frozen=True)
class RunFlagRefused:
    """A flag was malformed or does not fit the run, and nothing was written: `option` is the hint the usage error
    names, `message` its text."""

    option: str
    message: str


ResumeResult = RunResumed | ResumeRefused | RunFlagRefused
"""What picking a run back up from its checkpoints answers: `RunFlagRefused` for a flag that is malformed or does not
fit the loaded run."""


@dataclass(frozen=True)
class RunSettled:
    """`run`'s flags are fine: `root` is the located repository, `settings` the settings a new run there starts with,
    and `base_branch` the existing branch it starts from. `launcher` is the mode the settled isolation gives on this
    host and `isolation_warning` why it is weaker than asked, or `None`; both are `None` for a dry run, which probes
    nothing."""

    root: Path
    settings: RecordedSettings
    base_branch: str
    launcher: Launcher | None = None
    isolation_warning: str | None = None


@dataclass(frozen=True)
class SettleRefused:
    """The repository or its profile refused, and nothing was written: `kind` is the envelope's error type, `message`
    its text."""

    kind: str
    message: str


SettleResult = RunSettled | RunFlagRefused | SettleRefused
"""What checking `run`'s flags and settling a new run's settings answers."""


@dataclass(frozen=True)
class ShapeChecked:
    """The board passed: `data` is the answer, with `milestones` (each `milestone_id` and `title`, in judged order;
    empty when no milestone is open)."""

    data: dict[str, object]


@dataclass(frozen=True)
class CheckRefused:
    """The check refused the board or could not read it, and nothing was written: `kind` is the envelope's error type,
    `message` its text."""

    kind: str
    message: str


CheckResult = ShapeChecked | CheckRefused
"""What checking a board's shape answers."""
