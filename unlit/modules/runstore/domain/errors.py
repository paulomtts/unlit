from pathlib import Path

from unlit.modules.runstore.domain.lease_row import LeaseRow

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
