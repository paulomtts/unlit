from pathlib import Path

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
