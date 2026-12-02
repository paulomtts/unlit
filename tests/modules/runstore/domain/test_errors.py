from pathlib import Path

from unlit.modules.runstore.domain.errors import (
    CorruptJournalError,
    JournalError,
    MissingJournalError,
    StoreBusyError,
    StoreSchemaError,
)


def test_the_schema_error_names_the_file_both_versions_and_unlit():
    error = StoreSchemaError(Path("/d/runs.db"), 2, 1)
    assert (str(error), error.path, error.found, isinstance(error, RuntimeError)) == (
        "/d/runs.db has schema version 2, but this unlit only knows schema version 1: this unlit is older than the"
        " database. Upgrade unlit; nothing has been changed",
        Path("/d/runs.db"),
        2,
        True,
    )


def test_the_busy_error_names_the_operation_and_the_budget():
    error = StoreBusyError("insert", 5, 10.24)
    assert (str(error), error.operation, error.attempts, error.elapsed, isinstance(error, RuntimeError)) == (
        "insert: the database stayed busy or locked through 5 attempt(s) over 10.2 s"
        " (retry budget: 5 attempts within 10 s)",
        "insert",
        5,
        10.24,
        True,
    )


def test_the_busy_error_names_the_budget_it_was_given():
    error = StoreBusyError("beat", 2, 0.1, budget_attempts=2, budget_seconds=10.0)
    assert str(error).endswith("(retry budget: 2 attempts within 10 s)")


def test_the_journal_errors_are_runtime_errors():
    assert (issubclass(JournalError, RuntimeError), issubclass(MissingJournalError, JournalError),
            issubclass(CorruptJournalError, JournalError)) == (True, True, True)
