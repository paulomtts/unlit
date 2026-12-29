from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry


@dataclass(frozen=True)
class ShowStatus:
    """Show one run: `run_id`, or the most recent run of `repo_dir`. `repo_dir` as typed; `None` with a `run_id` looks
    the run up across every project, and with no `run_id` means the current folder."""

    run_id: str | None
    repo_dir: Path | None


@dataclass(frozen=True)
class ListRuns:
    """List `repo_dir`'s runs, or every project's with `all_projects` (then `repo_dir` is ignored), newest first.
    `repo_dir` as typed. `limit` keeps at most that many; `before` (which needs `limit`) starts the page after a run id,
    or before an ISO 8601 timestamp."""

    repo_dir: Path
    all_projects: bool
    limit: int | None
    before: str | None


@dataclass(frozen=True)
class ShowEvents:
    """List `run_id`'s events in one window, or with `escalations` every run's escalation events (`project`'s only when
    given, as typed), with the machine-wide head. `None` means "not given": `after_seq` pages forward from a `gseq`,
    `limit` keeps at most that many, `tail` keeps the run's last ones, `before_seq` pages backwards."""

    run_id: str | None
    escalations: bool
    project: Path | None
    after_seq: int | None
    limit: int | None
    tail: int | None
    before_seq: int | None


@dataclass(frozen=True)
class ShowLogs:
    """Show one attempt of `card` in run `run_id`, as the repository `repo_dir` (as typed) recorded it. `phase` and
    `attempt` `None` mean the defaults: the last phase with attempts, the highest attempt. With `follow`, stream the
    attempt's stdout from `since_offset` bytes; `since_offset` `None` means not given, which streams from 0."""

    run_id: str
    card: str
    phase: str | None
    attempt: int | None
    follow: bool
    since_offset: int | None
    repo_dir: Path


@dataclass(frozen=True)
class WatchEvents:
    """Read the events of `run_id`, of every run of every project with `all_runs` (`--all` or `--all-projects`), or of
    the repository `project` (as typed), in `gseq` order. `None` means "not given": `since` keeps the rows whose per-run
    seq is above it, `since_seq` those whose `gseq` is above it. With `follow`, stream them, the backlog first unless
    `from_now`."""

    run_id: str | None
    all_runs: bool
    project: Path | None
    since: int | None
    follow: bool
    since_seq: int | None
    from_now: bool


@dataclass(frozen=True)
class TakeBackup:
    """Copy the run database to the new file `out`, as typed; `None` means "not given": the default backup file."""

    out: Path | None


@dataclass(frozen=True)
class OpenRunFolder:
    """Make the folder of the run `run_id` in the run tree, with its missing parents; what is inside is kept."""

    run_id: str


@dataclass(frozen=True)
class OpenBoardsFolder:
    """Make the boards folder, `boards` in the data folder, with its missing parents; what is inside is kept."""


@dataclass(frozen=True)
class RecordPhase:
    """Record `phase` of the card `card_id` in the story `story_id` of the run this process holds, replacing the phase
    of that name."""

    story_id: str
    card_id: str
    phase: PhaseEntry


@dataclass(frozen=True)
class RecordSubtask:
    """Record `subtask` of the story `story_id` of the run this process holds, without its phases, replacing the
    subtask of that card."""

    story_id: str
    subtask: SubtaskEntry


@dataclass(frozen=True)
class SaveCheckpoint:
    """Save `checkpoint` as the next checkpoint of the card `card_id` in the run this process holds."""

    card_id: str
    checkpoint: CheckpointEntry


@dataclass(frozen=True)
class RequestControl:
    """Ask the process that holds the run `run_id` to `pause` or `cancel` it at its next phase boundary, as the
    repository `repo_dir` (as typed) asks."""

    run_id: str
    command: Command
    repo_dir: Path


@dataclass(frozen=True)
class HoldRun:
    """Take the lease of the run `run_id` of the repository `repo_dir` (as typed) with every key of `claims`, and open
    the run's records for writing until `ReleaseRun`."""

    repo_dir: Path
    run_id: str
    claims: tuple[str, ...] = ()


@dataclass(frozen=True)
class SwapClaims:
    """Make the claims of the open hold `token` exactly the keys of `claims`, under the same token and lease."""

    token: str
    claims: tuple[str, ...]


@dataclass(frozen=True)
class AdoptRun:
    """Take over the handed-off lease `token` of the run `run_id` of the repository `repo_dir` (as typed), with no
    claim, and open the run's records for writing until `ReleaseRun`."""

    repo_dir: Path
    run_id: str
    token: str


@dataclass(frozen=True)
class ReleaseRun:
    """End the hold `token`: release its claims, then its lease, then close its records; a handed-off hold only closes
    its records. `failed` says the work done under the hold raised."""

    token: str
    failed: bool = False


@dataclass(frozen=True)
class HandOffRun:
    """Stop the heartbeat of the open hold `token` and keep its lease and claims for an adopter."""

    token: str


@dataclass(frozen=True)
class ShowTakeover:
    """Name the lease the open hold `token` displaced when it was taken."""

    token: str


@dataclass(frozen=True)
class SetLeaseHolder:
    """Record the process `pid` on this host as the holder of the lease `token` of the run `run_id` of the repository
    `repo_dir` (as typed)."""

    repo_dir: Path
    run_id: str
    token: str
    pid: int


@dataclass(frozen=True)
class ReleaseHandedOff:
    """Release the claims, then the lease `token` of the run `run_id` of the repository `repo_dir` (as typed)."""

    repo_dir: Path
    run_id: str
    token: str


@dataclass(frozen=True)
class ApplyControls:
    """Run `work` and answer its value, applying each control request addressed to the open hold `token` to `stop`."""

    token: str
    work: Callable[[], object]
    stop: StopSignal


@dataclass(frozen=True)
class ApplyControlsAsync:
    """Await `work` and answer its value, applying each control request addressed to the open hold `token` to `stop`;
    a control never cancels `work`."""

    token: str
    work: Awaitable[object]
    stop: StopSignal


@dataclass(frozen=True)
class RecordRun:
    """Insert or update the row of `run`, a run as `Run.model_dump(mode="json")` gives it, in the run this process
    holds."""

    run: Mapping[str, object]


@dataclass(frozen=True)
class RecordStory:
    """Insert or update the row of `story`, as `StoryRun.model_dump(mode="json")` gives it, in the run this process
    holds."""

    story: Mapping[str, object]


@dataclass(frozen=True)
class RecordSubtaskRow:
    """Insert or update the row of `subtask` under the story `story_id`, as `SubtaskRun.model_dump(mode="json")` gives
    it, in the run this process holds."""

    story_id: str
    subtask: Mapping[str, object]


@dataclass(frozen=True)
class RecordAttempt:
    """Insert or update the row of `attempt`, keyed by its `n`, under the phase `phase_name` of the card `card_id` of
    the story `story_id`, as `Attempt.model_dump(mode="json")` gives it, in the run this process holds."""

    story_id: str
    card_id: str
    phase_name: str
    attempt: Mapping[str, object]


@dataclass(frozen=True)
class RecordNotice:
    """Record one notice event of `kind` with `payload` and the given coordinates in the run this process holds;
    `kind` is one of `warning`, `governor_limit`, `step_cost`."""

    kind: str
    payload: Mapping[str, object]
    story_id: str | None = None
    card_id: str | None = None
    phase: str | None = None
    attempt: int | None = None


@dataclass(frozen=True)
class ShowCheckpoint:
    """Show the highest-`seq` checkpoint of the card `card_id` in the run this process holds; of reason `turn` only
    with `turn_only`."""

    card_id: str
    turn_only: bool = False


@dataclass(frozen=True)
class ShowRunCheckpoint:
    """Show the highest-`seq` checkpoint of the card `card_id` in the run `run_id`, any reason, or of reason `turn`
    only with `turn_only`. Needs no hold and reads no other run."""

    run_id: str
    card_id: str
    turn_only: bool = False


@dataclass(frozen=True)
class LocateRepo:
    """Locate the repository `repo_dir` (as typed): `~` expanded, made absolute, symlinks followed."""

    repo_dir: Path


@dataclass(frozen=True)
class LoadRun:
    """Read the run `run_id` of the project of the repository `repo_dir` (as typed) as its projection holds it."""

    repo_dir: Path
    run_id: str


@dataclass(frozen=True)
class ReadRecordedRun:
    """Read the run `run_id` as its events last recorded it, never a projection."""

    run_id: str


@dataclass(frozen=True)
class ShowOpenCheckpoint:
    """Show the newest open checkpoint of the card `card_id` saved under `workflow`, across every run."""

    card_id: str
    workflow: str


@dataclass(frozen=True)
class ListCheckpointCards:
    """List each `(card_id, workflow)` the run `run_id` saved a checkpoint under."""

    run_id: str


@dataclass(frozen=True)
class FindLiveClaim:
    """Find the first key of `keys` another run of the project of `repo_dir` (as typed) holds under a live lease; the
    rows of the run `excluding` are never a conflict."""

    repo_dir: Path
    keys: tuple[str, ...]
    excluding: str | None


@dataclass(frozen=True)
class ShowLiveLease:
    """Show the lease of the run `run_id` while it is live, as the repository `repo_dir` (as typed) asks."""

    repo_dir: Path
    run_id: str


@dataclass(frozen=True)
class EnqueueComment:
    """Queue `body` for the card `card_id` of the run `run_id` under `key`, once, in the run this process holds."""

    run_id: str
    key: str
    card_id: str
    now: datetime
    body: str


@dataclass(frozen=True)
class MarkCommentPosted:
    """Record that the comment `key` is on the board as `comment_id`, posted at `now`."""

    key: str
    comment_id: str
    now: datetime


@dataclass(frozen=True)
class RecordCommentFailure:
    """Count one failed post of the comment `key`."""

    key: str


@dataclass(frozen=True)
class PendingComments:
    """List every pending comment, oldest first; `run_id` and `card_ids` narrow, `None` meaning not given."""

    run_id: str | None
    card_ids: tuple[str, ...] | None


@dataclass(frozen=True)
class ShowStepCosts:
    """Show the newest step costs of class `kind` on this machine, of every run and project, at most `limit` of them
    read; `limit` is 1 to 500."""

    kind: str
    limit: int = 50
