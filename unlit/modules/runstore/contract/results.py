from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from unlit.modules.runstore.domain.published import ClaimEntry, ControlRecord, HolderEntry, QueuedEntry, SavedEntry, StepCostEntry


@dataclass(frozen=True)
class StatusShown:
    """The run's status payload: `run`, `stories`, `rows`, `control`, `warnings`, `integrity`, `as_of_seq`,
    `store_id`, its values keeping their `Path` and `datetime` objects."""

    data: dict[str, object]


@dataclass(frozen=True)
class StatusRefused:
    """`status` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


StatusResult = StatusShown | StatusRefused


@dataclass(frozen=True)
class RunsShown:
    """The `runs` payload: `runs` (one entry per run, newest first), `as_of_seq` and `store_id`, its values keeping their
    `Path` and `datetime` objects."""

    data: dict[str, object]


@dataclass(frozen=True)
class RunsRefused:
    """`runs` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


RunsResult = RunsShown | RunsRefused


@dataclass(frozen=True)
class EventsShown:
    """The `events` payload: `events` (one line per event, ascending by `gseq`) and `head`, the machine-wide head."""

    data: dict[str, object]


@dataclass(frozen=True)
class EventsRefused:
    """`events` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


EventsResult = EventsShown | EventsRefused


@dataclass(frozen=True)
class LogsShown:
    """The `logs` payload: `run_id`, `story_id`, `card`, `phase`, `attempt`, `status`, `exit_code` and `artifacts` (each
    of `prompt`, `result`, `stdout`, `stderr` as `{path, present, text}`), paths kept as `Path` objects."""

    data: dict[str, object]


@dataclass(frozen=True)
class LogsRefused:
    """`logs` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


@dataclass(frozen=True)
class LogsBroken:
    """A refusal that ended a `logs --follow` stream after its hello: `kind` is the refusing error's class name,
    `message` its text. Always the stream's last item."""

    kind: str
    message: str


@dataclass(frozen=True)
class LogsFollowing:
    """`logs --follow` accepted: `hello` is the first line; `lines` the rest, produced as they are iterated: chunks as
    `{offset, text}`, then `{event: end, status}` once the attempt is over, or a `LogsBroken` last when a refusal ends
    the stream. Ctrl-C and a closed pipe propagate out of the iteration unchanged."""

    hello: dict[str, object]
    lines: Iterator[dict[str, object] | LogsBroken]


LogsResult = LogsShown | LogsFollowing | LogsRefused


@dataclass(frozen=True)
class WatchShown:
    """The one-shot `watch` payload: `events`, one line per event (its journal line plus `gseq`), ascending by `gseq`;
    nothing else."""

    data: dict[str, object]


@dataclass(frozen=True)
class WatchRefused:
    """`watch` refused, before any stream line: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


@dataclass(frozen=True)
class WatchBroken:
    """A refusal that ended a `watch --follow` stream after its hello: `kind` is the refusing error's class name,
    `message` its text. Always the stream's last item."""

    kind: str
    message: str


@dataclass(frozen=True)
class WatchFollowing:
    """`watch --follow` accepted: `hello` is the first line; `lines` the rest, produced as they are iterated: each event
    as its journal line plus `gseq`, the backlog first unless `--from-now`, or a `WatchBroken` last when a refusal ends
    the stream. Ctrl-C and a closed pipe propagate out of the iteration unchanged."""

    hello: dict[str, object]
    lines: Iterator[dict[str, object] | WatchBroken]


WatchResult = WatchShown | WatchFollowing | WatchRefused


@dataclass(frozen=True)
class BackupTaken:
    """The `backup` payload: `path`, the copy's absolute path as text, and `size_bytes`, its size; nothing else."""

    data: dict[str, object]


@dataclass(frozen=True)
class BackupRefused:
    """`backup` refused and wrote nothing: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


BackupResult = BackupTaken | BackupRefused


@dataclass(frozen=True)
class FolderOpened:
    """The folder exists at `path`, its content kept."""

    path: Path


@dataclass(frozen=True)
class FolderRefused:
    """The folder could not be made: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


OpenRunFolderResult = FolderOpened | FolderRefused

OpenBoardsFolderResult = FolderOpened | FolderRefused


@dataclass(frozen=True)
class Recorded:
    """The write happened."""


@dataclass(frozen=True)
class RecordRefused:
    """The write did not happen: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


RecordPhaseResult = Recorded | RecordRefused

RecordSubtaskResult = Recorded | RecordRefused

SaveCheckpointResult = Recorded | RecordRefused


@dataclass(frozen=True)
class ControlRecorded:
    """The request is recorded, or an earlier one of the lease's life already covers it: `record` says which, with the
    request reported and the command now in effect."""

    record: ControlRecord


@dataclass(frozen=True)
class ControlRequestRefused:
    """The request was refused and nothing was written: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


RequestControlResult = ControlRecorded | ControlRequestRefused


@dataclass(frozen=True)
class RunHeld:
    """The lease is taken under `token` and the run's records are open for writing."""

    token: str


@dataclass(frozen=True)
class LeaseHeld:
    """Another live process holds the run's lease, `holder`; nothing was taken or written."""

    holder: HolderEntry


@dataclass(frozen=True)
class ClaimHeld:
    """Another run's live lease holds `claim`, a key the hold asked for; nothing was taken or written, and a hold
    already open keeps its claims as they were."""

    claim: ClaimEntry


@dataclass(frozen=True)
class HoldRefused:
    """The store refused the hold or its swap; nothing was taken and an open hold's claims are as they were: `kind` is
    the refusing error's class name, `message` its text."""

    kind: str
    message: str


HoldRunResult = RunHeld | LeaseHeld | ClaimHeld | HoldRefused


@dataclass(frozen=True)
class ClaimsSwapped:
    """The hold's claims are now exactly the keys asked for, under the same token."""


SwapClaimsResult = ClaimsSwapped | ClaimHeld | HoldRefused


@dataclass(frozen=True)
class RunAdopted:
    """The lease is taken over and the run's records are open for writing."""


@dataclass(frozen=True)
class LeaseNotHeld:
    """The lease is no longer under the token given; nothing was opened: `kind` is the error's class name, `message`
    its text."""

    kind: str
    message: str


AdoptRunResult = RunAdopted | LeaseNotHeld | HoldRefused


@dataclass(frozen=True)
class Applied:
    """The change happened."""


@dataclass(frozen=True)
class TakeoverShown:
    """The lease the hold displaced, `None` when the lease was free."""

    holder: HolderEntry | None


@dataclass(frozen=True)
class ControlsApplied:
    """The work's value."""

    value: object


@dataclass(frozen=True)
class CheckpointShown:
    """The checkpoint asked for, `None` when there is none."""

    saved: SavedEntry | None


ShowCheckpointResult = CheckpointShown | RecordRefused

RecordRowResult = Recorded | RecordRefused


@dataclass(frozen=True)
class ReadRefused:
    """The read was refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


@dataclass(frozen=True)
class RepoLocated:
    """The repository folder, absolute and real."""

    root: Path


@dataclass(frozen=True)
class RunLoaded:
    """The run as `Run.model_dump(mode="json")` gives it, `None` when the project holds no such run."""

    run: Mapping[str, object] | None


@dataclass(frozen=True)
class RunRecorded:
    """The run as its events last recorded it, as `Run.model_dump(mode="json")` gives it."""

    run: Mapping[str, object]


@dataclass(frozen=True)
class RecordedUnreadable:
    """The run's records cannot be read, a run with no events included: `reason` is `"<class>: <text>"`."""

    reason: str


@dataclass(frozen=True)
class CheckpointCardsShown:
    """Each `(card_id, workflow)` pair, once, ordered by card then workflow."""

    pairs: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class ClaimFound:
    """The first key held by another run's live lease, with its holder, or `None`."""

    claim: ClaimEntry | None


@dataclass(frozen=True)
class LeaseShown:
    """The run's live lease, or `None`."""

    holder: HolderEntry | None


LocateRepoResult = RepoLocated | ReadRefused

LoadRunResult = RunLoaded | ReadRefused

ReadRecordedRunResult = RunRecorded | RecordedUnreadable

ShowOpenCheckpointResult = CheckpointShown | ReadRefused

ListCheckpointCardsResult = CheckpointCardsShown | ReadRefused

ShowRunCheckpointResult = CheckpointShown | ReadRefused

FindLiveClaimResult = ClaimFound | ReadRefused

ShowLiveLeaseResult = LeaseShown | ReadRefused


@dataclass(frozen=True)
class FailureCounted:
    """The comment's failed posts, `attempts`, and the store's `limit`; at the limit it is never posted again."""

    attempts: int
    limit: int


@dataclass(frozen=True)
class CommentsPending:
    """The pending comments, oldest first."""

    comments: tuple[QueuedEntry, ...]


RecordCommentFailureResult = FailureCounted | RecordRefused

PendingCommentsResult = CommentsPending | ReadRefused


@dataclass(frozen=True)
class StepCostsShown:
    """The newest step costs of the class asked for, newest first; `()` when none is recorded."""

    costs: tuple[StepCostEntry, ...]


@dataclass(frozen=True)
class StepCostsRefused:
    """`show_step_costs` refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


ShowStepCostsResult = StepCostsShown | StepCostsRefused
