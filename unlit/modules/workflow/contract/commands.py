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
    """Walk one subtask through the `task`, the `integrate` or the `repair` workflow to an end.

    `story_id` is the story the subtask belongs to; `subtask` its facts; `repo_dir` the repository; `run` the run it
    records into, whose id names the agent `<run_id>:<card_id>`; `agents` how its agent phases run; `commands` the
    verification commands; `card` and `parent_story` the cards its phases read, or `None`; `extra_context` more binding
    keys, none of them a key the engine owns. `stop` is the walk's only stop, or `None`. `resume_from` continues from a
    saved checkpoint instead of the first phase, or is `None`. `check_commands` are the checker commands, run in order;
    `max_fixes` the most times its fixer runs; `protected` the paths relative to the repository that the fixer may not
    change, besides `unlit.toml`, which is always protected. With `check_commands`, `task` is the checked `task` for that
    cap and `repair` is walked for that cap; with none the walk has no checker, `max_fixes` and `protected` are not used,
    and `repair` needs one. None of the three is validated here. `task_edits` is the run's flow, or `None`: with it, `task` and `repair` are
    those the flow composes into, and the fixer may not change any of its prompt files either; `integrate` ignores it.
    Each command has its own `extra_context`.
    """

    workflow: Literal["task", "integrate", "repair"]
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
    check_commands: tuple[str, ...] = ()
    max_fixes: int = 2
    protected: tuple[str, ...] = ()
    task_edits: Mapping[str, object] | None = None


@dataclass(frozen=True)
class RunGit:
    """Run git once in the repository at `repo`, an absolute path, with `argv`: the arguments after `-C <repo>`, each one
    argument, with no shell and no lock."""

    repo: Path
    argv: tuple[str, ...]


@dataclass(frozen=True)
class CheckRef:
    """Ask whether `ref` resolves in the repository at `repo`, an absolute path, with no lock."""

    repo: Path
    ref: str


@dataclass(frozen=True)
class RefreshRepository:
    """Under the git lock of the repository at `repo`, an absolute path: fetch `origin` when it is one of its remotes,
    then prune its worktree records."""

    repo: Path


@dataclass(frozen=True)
class EnsureWorktree:
    """Make sure `branch` is checked out in a worktree at `worktree` of the repository at `repo_dir`, a missing branch cut
    from `base`; with `fast_forward`, local `base` is first fast-forwarded to `origin/<base>` when that loses nothing."""

    branch: str
    base: str
    worktree: Path
    repo_dir: Path
    fast_forward: bool = False


@dataclass(frozen=True)
class MergeTip:
    """Merge `tip` into `integration_branch`, checked out at `worktree` of the repository at `repo_dir` (made from
    `base_branch` when missing); a conflict is left in progress for a resolver."""

    repo_dir: Path
    worktree: Path
    integration_branch: str
    base_branch: str
    tip: str


@dataclass(frozen=True)
class MeasureMerge:
    """Read what git says about the merge in `worktree`, changing nothing."""

    worktree: Path


@dataclass(frozen=True)
class VerifySuite:
    """Judge the verification suite `commands` in `worktree`, an existing absolute folder: an empty suite is judged
    before anything runs and is skipped only when `allow_no_verification`; otherwise each command runs in order, stopping
    at the first that fails. `stop` is asked while the suite waits for a governor slot, or is `None`, never asked."""

    worktree: Path
    commands: tuple[str, ...]
    allow_no_verification: bool
    stop: StopSignal | None = None


@dataclass(frozen=True)
class CheckWorktree:
    """Run the checker `commands` once, in order, in `worktree`, an existing absolute folder, and fingerprint
    `unlit.toml` and `protected`, paths relative to the repository. Nothing is validated here."""

    worktree: Path
    commands: tuple[str, ...]
    protected: tuple[str, ...] = ()


@dataclass(frozen=True)
class SetCardStatus:
    """Write `status` on the card `card_id` of the board of the repository at `repo`, an absolute path, then roll it up
    the card's ancestors, under the board's write lock."""

    repo: Path
    card_id: str
    status: str


@dataclass(frozen=True)
class ReadCard:
    """Read the card `card_id` of the board of the repository at `repo`, an absolute path, with no lock."""

    repo: Path
    card_id: str


@dataclass(frozen=True)
class ReadCardTree:
    """Read the card `card_id` of the board of the repository at `repo`, an absolute path, with its descendants nested,
    with no lock."""

    repo: Path
    card_id: str


@dataclass(frozen=True)
class ReadBoardRoots:
    """Read every top-level card of the board of the repository at `repo`, an absolute path, each with its descendants
    nested, with no lock."""

    repo: Path


@dataclass(frozen=True)
class AddCardComment:
    """Add one comment with `body`, by `author`, to the card `card_id` of the board of the repository at `repo`, an
    absolute path, with no lock. Not safe to repeat: a second command with the same fields adds a second comment with a
    new id."""

    repo: Path
    card_id: str
    body: str
    author: str


@dataclass(frozen=True)
class ListCardComments:
    """List every comment of the card `card_id` of the board of the repository at `repo`, an absolute path, oldest
    first, with no lock; nothing is written."""

    repo: Path
    card_id: str


@dataclass(frozen=True)
class HoldBoardLock:
    """Hold the board's write lock for the repository at `repo`, an absolute path. The answer holds it already, and the
    caller must leave it on the thread that asked."""

    repo: Path


@dataclass(frozen=True)
class DescribeWorkflows:
    """Describe each declared workflow: its name, its current digest and the agent phases it dispatches. With no
    `max_fixes`, `task` then `integrate`; with a `max_fixes` of at least 1, the checked `task` for that cap, `integrate`,
    then `repair` for that cap. With `task_edits`, the run's flow, `task` and `repair` are those the flow composes into;
    `integrate` is the same either way."""

    max_fixes: int | None = None
    task_edits: Mapping[str, object] | None = None


@dataclass(frozen=True)
class ExplainTask:
    """Explain the run's `task` phase by phase: the checked `task` for `max_fixes` when it is given, composed from the
    flow `task_edits` when it is given, else the bundled one."""

    max_fixes: int | None = None
    task_edits: Mapping[str, object] | None = None


@dataclass(frozen=True)
class CheckFlows:
    """Judge every flow of a repository profile, `flows` by name in the profile's order, each composed as the run's
    `task` would be: checked for `max_fixes` when it is given."""

    flows: Mapping[str, Mapping[str, object]]
    max_fixes: int | None = None


@dataclass(frozen=True)
class ExplainFlow:
    """Explain the flow `name` of a repository profile phase by phase, `flows` holding the profile's flows by name: the
    checked flow for `max_fixes` when it is given. `task` is a flow even when `flows` does not hold it: the bundled
    `task`."""

    name: str
    flows: Mapping[str, Mapping[str, object]]
    max_fixes: int | None = None
