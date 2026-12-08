from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Literal

from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.mismatch import Mismatch

RETRY_ATTEMPTS = 5
"""The most times a busy write is tried before `StoreBusyError`."""

RETRY_DEADLINE_SECONDS = 10.0
"""No retry of a busy write starts once this many seconds have passed since its first attempt began."""


class StoreSchemaError(RuntimeError):
    """The run database's `PRAGMA user_version` is `found`, above the `known` version this build can open.

    Raised before anything is written: the file was written by a newer `unlit`. Never retried. `path` is the file.
    """

    def __init__(self, path: Path, found: int, known: int) -> None:
        super().__init__(
            f"{path} has schema version {found}, but this unlit only knows schema version {known}: this unlit is older"
            " than the database. Upgrade unlit; nothing has been changed"
        )
        self.path = path
        self.found = found


class StoreColumnsError(RuntimeError):
    """The run database file `path` has a table that lacks columns of the current schema, named `missing` as
    `table.column` in sorted order.

    Raised before anything is written; the file is not stamped and not repaired. Never retried.
    """

    def __init__(self, path: Path, missing: list[str]) -> None:
        super().__init__(
            f"{path} lacks columns this unlit needs: {', '.join(missing)}. The file was not written by this unlit;"
            " nothing has been changed"
        )
        self.path = path
        self.missing = missing


class StoreBusyError(RuntimeError):
    """A write stayed busy or locked through the whole retry budget: `budget_attempts` tries within `budget_seconds`
    (by default `RETRY_ATTEMPTS` within `RETRY_DEADLINE_SECONDS`), both named in the message.

    `operation` names the write, `attempts` the tries made, `elapsed` the seconds since the first one began. Never
    retried itself.
    """

    def __init__(
        self,
        operation: str,
        attempts: int,
        elapsed: float,
        *,
        budget_attempts: int = RETRY_ATTEMPTS,
        budget_seconds: float = RETRY_DEADLINE_SECONDS,
    ) -> None:
        super().__init__(
            f"{operation}: the database stayed busy or locked through {attempts} attempt(s) over {elapsed:.1f} s"
            f" (retry budget: {budget_attempts} attempts within {budget_seconds:g} s)"
        )
        self.operation = operation
        self.attempts = attempts
        self.elapsed = elapsed


class StoreReadError(RuntimeError):
    """The database refused a read for a reason that is neither a busy lock nor a schema mismatch; the message is the
    database's own text. Never retried."""


class JournalError(RuntimeError):
    """The journal could not be read as an append-only log of this run."""


class MissingJournalError(JournalError):
    """There is no journal file for this run: a missing run, not an empty one."""


class CorruptJournalError(JournalError):
    """A journal line is not JSON. Names the file and the 1-based line number."""


class LeaseHeldError(RuntimeError):
    """Another process holds this run's lease and it is live. `holder` is that lease row."""

    def __init__(self, holder: LeaseRow) -> None:
        super().__init__(f"run {holder.run_id!r} is held by a live lease (pid {holder.pid} on {holder.host})")
        self.holder = holder


class ClaimHeldError(RuntimeError):
    """The claim key `key` belongs to another run whose lease is live. `holder` is that run's lease row."""

    def __init__(self, key: str, holder: LeaseRow) -> None:
        super().__init__(
            f"{key!r} is claimed by run {holder.run_id!r}, whose lease is live (pid {holder.pid} on {holder.host})"
        )
        self.key = key
        self.holder = holder


class LeaseLostError(BaseException):
    """A bound store's lease was taken over or deleted: it must write nothing.

    A `BaseException`, not an `Exception`, so no `except Exception` can swallow it and carry on writing a run this
    process no longer owns. `holder` is the lease row now in place, or `None` if there is none.
    """

    def __init__(self, run_id: str, holder: LeaseRow | None) -> None:
        who = "no process holds it now" if holder is None else f"pid {holder.pid} on {holder.host} holds it now"
        super().__init__(f"this process lost the lease of run {run_id!r}: {who}")
        self.run_id = run_id
        self.holder = holder


class ProjectionDivergedError(RuntimeError):
    """The projection holds values no event of the run recorded; raised before anything is deleted.

    Not a `JournalError`: the events are fine. `run_id` is the run; `mismatches` holds only the foreign ones, in
    tree-walk order.
    """

    def __init__(self, run_id: str, mismatches: list[Mismatch]) -> None:
        details = "; ".join(
            f"{self._describe_node(mismatch.node)} {mismatch.field or 'shape'}:"
            f" journal {mismatch.journal!r}, projection {mismatch.projection!r}"
            for mismatch in mismatches
        )
        super().__init__(
            f"projection of run {run_id!r} holds values its events never recorded: {details}. Nothing was changed;"
            " rebuild_from_events(..., force=True) overwrites them."
        )
        self.run_id = run_id
        self.mismatches = mismatches

    @staticmethod
    def _describe_node(node: dict[str, str | int | None]) -> str:
        """`"run"` for the run, else its non-`None` coordinates as `key=value`, joined by one space."""
        parts = [f"{key}={value}" for key, value in node.items() if value is not None]
        return " ".join(parts) if parts else "run"


class UnknownRunError(RuntimeError):
    """A run the projection does not hold was asked for.

    `run_id` `None` means the most recent run of `root`'s project was asked for and it has none. `root` is the resolved
    repository folder the lookup was scoped to, or `None` for a lookup by id across every project. With `cursor`,
    `run_id` is a `--before` value that is neither a run id nor an ISO 8601 timestamp, whatever `root` is. With
    `control`, a pause or cancel was asked of a run the requesting repository's project does not hold, and the message
    names `unlit runs`. With `gone` and a `root`, the run was found earlier and is not found any more. The message says
    which.
    """

    def __init__(
        self, run_id: str | None, root: Path | None, *, cursor: bool = False, gone: bool = False, control: bool = False
    ) -> None:
        if cursor:
            message = (
                f"--before {run_id!r} is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous"
                " page)"
            )
        elif run_id is None:
            message = (
                f"no run has been recorded for {root}, so there is no most recent run to report on; pass a run id or start"
                " one with `run --card`"
            )
        elif control:
            message = f"run {run_id!r} is not in the projection (`unlit runs` lists the ones that are)"
        elif root is None:
            message = f"run {run_id!r} is not in the projection (`unlit runs --all-projects` lists the ones that are)"
        elif gone:
            message = f"run {run_id!r} is not in the projection for {root} any more"
        else:
            message = f"run {run_id!r} is not in the projection for {root} (`unlit runs` lists the ones that are)"
        super().__init__(message)
        self.run_id = run_id
        self.root = root


class RepoDirError(RuntimeError):
    """`--repo-dir` names no folder: `given` as typed, `resolved` what it resolved to."""

    def __init__(self, given: Path, resolved: Path) -> None:
        super().__init__(f"--repo-dir {str(given)!r} is not a directory (resolved to {resolved})")
        self.given = given
        self.resolved = resolved


class RefusedValueError(ValueError):
    """A value the module refuses: a request's argument, or a stored record that does not read back.

    `kind` is the class name a refusal reports, that of the error first raised; the text is that error's.
    """

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind

    @classmethod
    @contextmanager
    def raising(cls) -> Iterator[None]:
        """Every `ValueError` raised in the block leaves it as a `RefusedValueError` with that error as `__cause__`;
        one that already is, unchanged."""
        try:
            yield
        except RefusedValueError:
            raise
        except ValueError as error:
            raise cls(type(error).__name__, str(error)) from error


class CliError(RuntimeError):
    """A command was refused because of what the caller asked: an argument, or a run, card, phase or attempt it names
    that is not in the state the command needs. The message says what was refused; nothing was changed."""


class UnknownCardError(CliError):
    """The run holds no subtask with that card id. The message names the card and the run."""


class UnknownPhaseError(CliError):
    """The card has no phase of that name. The message names the phases it has."""


class UnknownAttemptError(CliError):
    """The selected phase has no such attempt, or none at all. The message says which."""


BackupRefusal = Literal["no_database", "target_exists", "no_target_dir"]
"""Which check refused a backup."""


class NotRunningError(CliError):
    """A pause or cancel (`command`) was asked of the run `run_id`, whose recorded `status` is not `started`.

    The message names the run, its status, `command`, `unlit status` and `unlit resume`. `run_id` and `status` are kept.
    """

    def __init__(self, run_id: str, status: str, command: str) -> None:
        super().__init__(
            f"run {run_id} is {status}, not started, so there is nothing to {command}; `unlit status {run_id}` shows it,"
            f" and `unlit resume {run_id}` continues a stopped or escalated run"
        )
        self.run_id = run_id
        self.status = status


class DeadRunError(CliError):
    """A pause or cancel was asked of the run `run_id`, recorded `started`, that no live process holds.

    `lease` `None`: no process holds its lease. Otherwise `lease` is the dead lease, and the message names its pid, its
    host and its heartbeat's age at `now` in whole seconds, truncated toward zero. The message points at `unlit resume`
    and `unlit reset`. `run_id` and `lease` are kept.
    """

    def __init__(self, run_id: str, lease: LeaseRow | None, now: datetime) -> None:
        if lease is None:
            message = (
                f"run {run_id} is recorded started but no process holds its lease; it is not running, so"
                f" `unlit resume {run_id}` picks it up, or `unlit reset {run_id}` closes it"
            )
        else:
            age = int((now - lease.heartbeat_at).total_seconds())
            message = (
                f"run {run_id} is not running: its lease is held by pid {lease.pid} on {lease.host}, last heartbeat"
                f" {age}s ago; `unlit resume {run_id}` picks it up, or `unlit reset {run_id}` closes it"
            )
        super().__init__(message)
        self.run_id = run_id
        self.lease = lease


class NotAcceptingError(CliError):
    """A pause or cancel was asked of the run `run_id`, whose lease is live but no longer accepts requests: it is
    finishing. The message names `unlit status`. `run_id` is kept."""

    def __init__(self, run_id: str) -> None:
        super().__init__(
            f"run {run_id} is finishing and no longer accepts pause or cancel; `unlit status {run_id}` shows how it ends"
        )
        self.run_id = run_id


class BackupRefusedError(RuntimeError):
    """A backup will not write the copy; nothing has been written.

    `reason` names the check that refused, `path` the file it is about: the `runs.db` path for `no_database`, the target
    otherwise.
    """

    def __init__(self, reason: BackupRefusal, path: Path) -> None:
        super().__init__(f"unlit backup refused ({reason}): {path}; nothing has been written")
        self.reason = reason
        self.path = path


class NoRunOpenError(RuntimeError):
    """This process holds no run to record into; the text says so, and that a run's records are written by the process
    that runs it."""

    def __init__(self) -> None:
        super().__init__("this process holds no run to record into: a run's records are written by the process that runs it")
