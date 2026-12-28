from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from unlit.modules.runs.domain.published import CheckConfig, IsolationRequest, Launcher


@dataclass(frozen=True)
class RunCard:
    """Run the one card `card_id`, a subtask of a story, on a task branch under `branch_prefix`."""

    card_id: str
    branch_prefix: str


@dataclass(frozen=True)
class RunStory:
    """Run every remaining subtask of the one story `story` names (an id, a title or a part of one), on branches under
    `branch_prefix`, one lane at a time and with no Integrate."""

    story: str
    branch_prefix: str


@dataclass(frozen=True)
class RunMilestone:
    """Run every remaining subtask of the one milestone `milestone` names (an id, a title or a part of one), on
    branches under `branch_prefix`, at most `max_concurrent` stories at once, then integrate it."""

    milestone: str
    branch_prefix: str
    max_concurrent: int = 1


@dataclass(frozen=True)
class RunBoard:
    """Run every open milestone on the board, each on the branch prefix `<stem>`, or `<branch_prefix>-<stem>` when
    `branch_prefix` is given, `<stem>` the milestone card's own, all of them sharing at most `max_concurrent` lanes at
    once."""

    branch_prefix: str | None = None
    max_concurrent: int = 1


@dataclass(frozen=True)
class StartRun:
    """Start one fresh run of the target's kind in the repository at `root`, an absolute path, from `base_branch`.

    Every value is already resolved: nothing is read from a profile and no default is derived. `commands` is the
    verification suite and `allow_no_verification` lets an empty suite pass; `launcher` contains each agent (`direct`
    when `None`), `isolation_warning` says why it is weaker than asked, or is `None`; `harness_timeout` is the default
    attempt timeout in seconds, or `None`, and `harness_timeouts` its overrides per phase name;
    `max_limit_wait_hours` is the longest wait for a usage-limit reset, in hours, that the run records, and 0 never
    waits; `checks` is the checker the run records, or `None` for none; `task_edits` is the task edits the run
    records, or `None` for none. With `detach`, a fresh run's engine runs in a detached child and the start answers
    at once. With `dry_run`, nothing runs and nothing is written: the answer is a preview of the target's run, and
    every run-only value (`commands`, `allow_no_verification`, `launcher`, `isolation_warning`, `harness_timeout`,
    `harness_timeouts`, `max_limit_wait_hours`, `checks`, `task_edits`) is not read.
    """

    target: RunCard | RunStory | RunMilestone | RunBoard
    root: Path
    base_branch: str
    commands: tuple[str, ...] = ()
    allow_no_verification: bool = False
    launcher: Launcher | None = None
    isolation_warning: str | None = None
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] = field(default_factory=dict)
    detach: bool = False
    dry_run: bool = False
    max_limit_wait_hours: float = 0.0
    checks: CheckConfig | None = None
    task_edits: Mapping[str, object] | None = None


@dataclass(frozen=True)
class SettleRun:
    """Check `run`'s flags and settle the settings a new run of that target in the repository `repo_dir` (as typed)
    starts with. `None` and empty mean "not given": a setting not given is the profile's, else the built-in default.

    `harness_timeouts` are the `--harness-timeout` values as typed (each `SECONDS` or `PHASE=SECONDS`); with
    `verify_from_env` the suite is the JSON list `verify_json` holds and `verify` must be empty. `verify_json` is not in
    the command's `repr`. `workflow` is the flow `--workflow` named; `None` is the flow `task`.
    """

    repo_dir: Path
    card: str | None = None
    milestone: str | None = None
    story: str | None = None
    board: bool = False
    branch_prefix: str | None = None
    dry_run: bool = False
    detach: bool = False
    max_concurrent: int | None = None
    base_branch: str | None = None
    isolation: IsolationRequest | None = None
    verify: tuple[str, ...] = ()
    verify_from_env: bool = False
    verify_json: str | None = field(default=None, repr=False)
    harness_timeouts: tuple[str, ...] = ()
    max_limit_wait_hours: float | None = None
    workflow: str | None = None


@dataclass(frozen=True)
class PauseRun:
    """Ask the process that holds the run `run_id` to park it at its next phase boundary, as the repository `repo_dir`
    (as typed) asks."""

    run_id: str
    repo_dir: Path


@dataclass(frozen=True)
class CancelRun:
    """Ask the process that holds the run `run_id` to stop it at its next phase boundary and close it for good, as the
    repository `repo_dir` (as typed) asks."""

    run_id: str
    repo_dir: Path


@dataclass(frozen=True)
class ResetRun:
    """Close the run `run_id` nobody is driving, as the repository `repo_dir` (as typed) recorded it."""

    run_id: str
    repo_dir: Path


@dataclass(frozen=True)
class ResumeRun:
    """Continue the run `run_id` of the repository `repo_dir` (as typed) from its checkpoints, with its recorded
    settings: a non-empty `verify` replaces the recorded suite; `allow_no_verification` adds the opt-out;
    `isolation="none"` runs the rest direct. `harness_timeouts` are the `--harness-timeout` values as typed (each
    `SECONDS` or `PHASE=SECONDS`); when any is given they replace both recorded timeouts. With `verify_from_env` the
    suite is the JSON list `verify_json` holds and `verify` must be empty. `verify_json` is not in the command's
    `repr`. `max_concurrent` replaces the recorded concurrency, for a milestone run only; `max_limit_wait_hours`
    replaces the recorded limit wait; `None` for either means not given. With `detach` the run is checked, recorded and
    leased here and driven in a background process."""

    run_id: str
    repo_dir: Path
    verify: tuple[str, ...] = ()
    allow_no_verification: bool = False
    isolation: Literal["none"] | None = None
    harness_timeouts: tuple[str, ...] = ()
    verify_from_env: bool = False
    verify_json: str | None = field(default=None, repr=False)
    max_concurrent: int | None = None
    max_limit_wait_hours: float | None = None
    detach: bool = False


@dataclass(frozen=True)
class CheckShape:
    """Check that the board of the repository `repo_dir` (as typed) has the shape a run accepts, for the milestone
    `milestone` names (an id or a title substring) or, when `None`, for every open milestone; plan nothing."""

    repo_dir: Path
    milestone: str | None = None
