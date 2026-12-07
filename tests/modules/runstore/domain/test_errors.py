import dataclasses
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.modules.runstore.domain.errors import (
    BackupRefusedError,
    ClaimHeldError,
    CliError,
    CorruptJournalError,
    DeadRunError,
    JournalError,
    LeaseHeldError,
    LeaseLostError,
    MissingJournalError,
    NotAcceptingError,
    NotRunningError,
    ProjectionDivergedError,
    RepoDirError,
    StoreBusyError,
    StoreColumnsError,
    StoreSchemaError,
    UnknownAttemptError,
    UnknownCardError,
    UnknownPhaseError,
    UnknownRunError,
)
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.mismatch import Mismatch

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

_HOLDER = LeaseRow(run_id="run-a", token="t0", pid=7, host="h2", acquired_at=NOW, heartbeat_at=NOW, accepting=True)


def test_the_columns_error_names_the_file_and_every_missing_column():
    error = StoreColumnsError(Path("/d/runs.db"), ["phases.detail", "runs.milestone_id"])
    assert (str(error), error.path, error.missing, isinstance(error, RuntimeError)) == (
        "/d/runs.db lacks columns this unlit needs: phases.detail, runs.milestone_id. The file was not written by this"
        " unlit; nothing has been changed",
        Path("/d/runs.db"),
        ["phases.detail", "runs.milestone_id"],
        True,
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


def _swallowing(error: BaseException) -> None:
    try:
        raise error
    except Exception:
        return


def test_the_lease_held_error_names_the_run_and_its_holder():
    error = LeaseHeldError(_HOLDER)
    assert (str(error), error.holder, isinstance(error, RuntimeError)) == (
        "run 'run-a' is held by a live lease (pid 7 on h2)",
        _HOLDER,
        True,
    )


def test_the_claim_held_error_names_the_key_the_run_and_its_holder():
    error = ClaimHeldError("card:k", _HOLDER)
    assert (str(error), error.key, error.holder, isinstance(error, RuntimeError)) == (
        "'card:k' is claimed by run 'run-a', whose lease is live (pid 7 on h2)",
        "card:k",
        _HOLDER,
        True,
    )


@pytest.mark.parametrize("holder, who", [
    pytest.param(None, "no process holds it now", id="no-holder"),
    pytest.param(dataclasses.replace(_HOLDER, pid=9, host="h9"), "pid 9 on h9 holds it now", id="a-holder"),
])
def test_the_lease_lost_error_names_who_holds_the_run_now(holder: LeaseRow | None, who: str):
    error = LeaseLostError("run-a", holder)
    assert (str(error), error.run_id, error.holder) == (f"this process lost the lease of run 'run-a': {who}", "run-a", holder)


def test_the_lease_lost_error_is_no_exception():
    error = LeaseLostError("run-a", None)
    with pytest.raises(LeaseLostError) as caught:
        _swallowing(error)
    assert (issubclass(LeaseLostError, BaseException), issubclass(LeaseLostError, Exception), caught.value is error) == (
        True,
        False,
        True,
    )


def _node(story=None, card=None, phase=None, attempt=None) -> dict[str, str | int | None]:
    return {"story": story, "card": card, "phase": phase, "attempt": attempt}


@pytest.mark.parametrize("mismatches, details", [
    pytest.param(
        [Mismatch(_node(), "status", "done", "failed", "foreign")],
        "run status: journal 'done', projection 'failed'",
        id="run-status",
    ),
    pytest.param(
        [
            Mismatch(_node(story="s1", card="c9"), None, None, "done", "foreign"),
            Mismatch(_node(story="s1", card="c1", phase="spec", attempt=2), "status", "ok", "gate_failed", "foreign"),
        ],
        "story=s1 card=c9 shape: journal None, projection 'done'; story=s1 card=c1 phase=spec attempt=2 status: journal"
        " 'ok', projection 'gate_failed'",
        id="shape-and-status",
    ),
    pytest.param([], "", id="none"),
])
def test_the_projection_diverged_error_names_each_foreign_value(mismatches: list[Mismatch], details: str):
    assert str(ProjectionDivergedError("run-a", mismatches)) == (
        f"projection of run 'run-a' holds values its events never recorded: {details}. Nothing was changed;"
        " rebuild_from_events(..., force=True) overwrites them."
    )


def test_the_projection_diverged_error_keeps_its_run_and_mismatches_and_is_no_journal_error():
    mismatches = [Mismatch(_node(), "status", "done", "failed", "foreign")]
    error = ProjectionDivergedError("run-a", mismatches)
    assert (error.run_id, error.mismatches is mismatches, isinstance(error, RuntimeError), isinstance(error, JournalError)) == (
        "run-a",
        True,
        True,
        False,
    )


@pytest.mark.parametrize("error, message", [
    pytest.param(
        UnknownRunError(None, Path("/w/repo")),
        "no run has been recorded for /w/repo, so there is no most recent run to report on; pass a run id or start one"
        " with `run --card`",
        id="no-latest",
    ),
    pytest.param(
        UnknownRunError("run-a", Path("/w/repo")),
        "run 'run-a' is not in the projection for /w/repo (`unlit runs` lists the ones that are)",
        id="scoped",
    ),
    pytest.param(
        UnknownRunError("run-a", None),
        "run 'run-a' is not in the projection (`unlit runs --all-projects` lists the ones that are)",
        id="machine-wide",
    ),
    pytest.param(
        RepoDirError(Path("~/x"), Path("/home/u/x")),
        "--repo-dir '~/x' is not a directory (resolved to /home/u/x)",
        id="repo-dir",
    ),
])
def test_unknown_run_and_repo_dir_messages(error, message):
    assert (str(error), isinstance(error, RuntimeError)) == (message, True)


@pytest.mark.parametrize("before, root", [
    pytest.param("no-such-thing", None, id="a-word"),
    pytest.param("no-such-thing", Path("/w/repo"), id="a-word-with-a-root"),
    pytest.param("", None, id="empty"),
    pytest.param("", Path("/w/repo"), id="empty-with-a-root"),
])
def test_cli_error_and_the_cursor_message(before, root):
    refused = CliError("--before requires --limit")
    error = UnknownRunError(before, root, cursor=True)
    assert (type(refused).__name__, str(refused), isinstance(refused, RuntimeError)) == (
        "CliError", "--before requires --limit", True
    )
    assert (str(error), error.run_id, error.root) == (
        f"--before {before!r} is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous page)",
        before,
        root,
    )


@pytest.mark.parametrize("error, kind, base, message", [
    pytest.param(UnknownCardError("card 'c' is not in run 'r'"), "UnknownCardError", CliError, "card 'c' is not in run 'r'", id="card"),
    pytest.param(UnknownPhaseError("card 'c' has no phase 'p'"), "UnknownPhaseError", CliError, "card 'c' has no phase 'p'", id="phase"),
    pytest.param(
        UnknownAttemptError("phase 'p' of card 'c' has no attempt 7"), "UnknownAttemptError", CliError,
        "phase 'p' of card 'c' has no attempt 7", id="attempt",
    ),
    pytest.param(
        UnknownRunError("run-a", Path("/w/repo"), gone=True), "UnknownRunError", RuntimeError,
        "run 'run-a' is not in the projection for /w/repo any more", id="run-gone",
    ),
    pytest.param(
        UnknownRunError("run-a", None, gone=True), "UnknownRunError", RuntimeError,
        "run 'run-a' is not in the projection (`unlit runs --all-projects` lists the ones that are)", id="gone-without-a-root",
    ),
])
def test_the_logs_errors(error, kind, base, message):
    assert (type(error).__name__, str(error), isinstance(error, base)) == (kind, message, True)


@pytest.mark.parametrize("reason, path", [
    pytest.param("no_database", Path("/d/unlit/runs.db"), id="no-database"),
    pytest.param("target_exists", Path("/w/copy.db"), id="target-exists"),
    pytest.param("no_target_dir", Path("/w/missing/copy.db"), id="no-target-dir"),
])
def test_backup_refused_names_its_reason_and_path(reason, path):
    error = BackupRefusedError(reason, path)
    assert (str(error), error.reason, error.path, isinstance(error, RuntimeError)) == (
        f"unlit backup refused ({reason}): {path}; nothing has been written", reason, path, True
    )


_STALE = dataclasses.replace(_HOLDER, heartbeat_at=NOW - timedelta(seconds=31))

_STALE_FRACTION = dataclasses.replace(_HOLDER, heartbeat_at=NOW - timedelta(seconds=31.9))

_DEAD = (
    "run run-a is not running: its lease is held by pid 7 on h2, last heartbeat 31s ago; `unlit resume run-a` picks it"
    " up, or `unlit reset run-a` closes it"
)


@pytest.mark.parametrize("error, kind, base, message", [
    pytest.param(
        NotRunningError("run-a", "stopped", "pause"), "NotRunningError", CliError,
        "run run-a is stopped, not started, so there is nothing to pause; `unlit status run-a` shows it, and"
        " `unlit resume run-a` continues a stopped or escalated run",
        id="not-running",
    ),
    pytest.param(
        DeadRunError("run-a", None, NOW), "DeadRunError", CliError,
        "run run-a is recorded started but no process holds its lease; it is not running, so `unlit resume run-a` picks"
        " it up, or `unlit reset run-a` closes it",
        id="dead-no-lease",
    ),
    pytest.param(DeadRunError("run-a", _STALE, NOW), "DeadRunError", CliError, _DEAD, id="dead-lease"),
    pytest.param(DeadRunError("run-a", _STALE_FRACTION, NOW), "DeadRunError", CliError, _DEAD, id="stale-heartbeat-age-truncates"),
    pytest.param(
        NotAcceptingError("run-a"), "NotAcceptingError", CliError,
        "run run-a is finishing and no longer accepts pause or cancel; `unlit status run-a` shows how it ends",
        id="not-accepting",
    ),
    pytest.param(
        UnknownRunError("run-a", None, control=True), "UnknownRunError", RuntimeError,
        "run 'run-a' is not in the projection (`unlit runs` lists the ones that are)",
        id="unknown-run-control",
    ),
])
def test_a_control_refusal_names_the_run_and_what_to_run_instead(error, kind, base, message):
    assert (type(error).__name__, str(error), isinstance(error, base), error.run_id) == (kind, message, True, "run-a")
