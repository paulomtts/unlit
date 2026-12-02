import contextlib
import signal
import sqlite3
import subprocess
import sys
import textwrap
import threading
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID, uuid4

import pytest

from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.runs_database import RunsDatabase

WAIT = 30.0
"""Seconds any wait on a thread or a child may take; it only bounds a broken test."""

RUN_ID = "run-2026-10-07-01"

_STAMP = "2026-10-07T09:00:00+00:00"

_STORY_EVENT = (
    "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source)"
    " SELECT 1, ?, COALESCE(MAX(run_seq), 0) + 1, ?, 'story_upsert', '{}', 'live' FROM events WHERE run_id = ?"
)

_HOLDER = textwrap.dedent(
    """
    import sqlite3, sys
    connection = sqlite3.connect(sys.argv[1], isolation_level=None, timeout=5.0)
    connection.execute("BEGIN IMMEDIATE")
    head = connection.execute("SELECT COALESCE(MAX(seq), 0) FROM events").fetchone()[0]
    print(f"held {head}", flush=True)
    sys.stdin.readline()
    connection.execute("ROLLBACK")
    connection.close()
    print("released", flush=True)
    """
)

_CRASH = textwrap.dedent(
    """
    import os, signal, sys, uuid
    from pathlib import Path
    from unlit.modules.runstore.adapters.runs_database import RunsDatabase

    class Ids:
        def new(self):
            return uuid.uuid4()

    connection = RunsDatabase(Path(sys.argv[1]), Ids()).open_db()
    connection.execute("BEGIN IMMEDIATE")
    connection.execute(
        "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source)"
        " VALUES (1, 'run-2026-10-07-01', 2, '2026-10-07T09:00:00+00:00', 'story_upsert', '{}', 'live')"
    )
    count = connection.execute("SELECT COUNT(*) FROM events WHERE kind = 'story_upsert'").fetchone()[0]
    print(f"inserted {count}", flush=True)
    os.kill(os.getpid(), signal.SIGKILL)
    connection.execute(
        "INSERT INTO stories (project_id, run_id, card_id, title, level, status, position)"
        " VALUES (1, 'run-2026-10-07-01', 'story-a', 'Story A', 0, 'started', 0)"
    )
    connection.commit()
    """
)


class _Ids:
    def new(self) -> UUID:
        return uuid4()


class AttemptLog:
    def __init__(self) -> None:
        self.calls: list[list[tuple[str, int]]] = []
        self._changed = threading.Condition()

    def wrap(self, job: Callable[[], int]) -> Callable[[], int]:
        entries: list[tuple[str, int]] = []
        with self._changed:
            self.calls.append(entries)

        def logged() -> int:
            n = sum(1 for kind, _ in entries if kind == "start") + 1
            self._add(entries, ("start", n))
            try:
                return job()
            except sqlite3.OperationalError as error:
                if error.sqlite_errorcode == sqlite3.SQLITE_BUSY:
                    self._add(entries, ("busy", n))
                raise

        return logged

    def wait_for(self, entry: tuple[str, int]) -> None:
        with self._changed:
            found = self._changed.wait_for(lambda: any(entry in entries for entries in self.calls), timeout=WAIT)
        if not found:
            pytest.fail(f"never logged {entry}: {self.calls}")

    def _add(self, entries: list[tuple[str, int]], entry: tuple[str, int]) -> None:
        with self._changed:
            entries.append(entry)
            self._changed.notify_all()


@dataclass
class _Contention:
    head: int
    first_log: list[tuple[str, int]]
    raised: tuple[str, str, int, int] | None
    held_reads: tuple[int, list[str]] | None
    story_seqs: list[int]
    counter: int


def _database(path: Path) -> RunsDatabase:
    return RunsDatabase(path, _Ids())


def _seeded(tmp_path: Path) -> Path:
    path = tmp_path / "runs.db"
    with closing(_database(path).open_db()) as connection:
        connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES ('/repo', ?)", (_STAMP,))
        connection.execute(
            "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source)"
            " VALUES (1, ?, 1, ?, 'run_upsert', '{}', 'live')",
            (RUN_ID, _STAMP),
        )
        connection.commit()
    return path


def _writer(path: Path, busy_timeout_ms: int) -> sqlite3.Connection:
    writer = _database(path).open_db()
    writer.execute(f"PRAGMA busy_timeout = {busy_timeout_ms}")
    return writer


def _write_story(connection: sqlite3.Connection) -> int:
    connection.execute("BEGIN IMMEDIATE")
    try:
        seq = connection.execute(_STORY_EVENT, (RUN_ID, _STAMP, RUN_ID)).lastrowid
    except BaseException:
        connection.rollback()
        raise
    connection.commit()
    return seq


def _reap(child: subprocess.Popen[str]) -> None:
    if child.poll() is None:
        child.kill()
    child.wait()
    for stream in (child.stdin, child.stdout):
        if stream is not None and not stream.closed:
            with contextlib.suppress(OSError):
                stream.close()


def _hold(path: Path, script: str = _HOLDER) -> tuple[subprocess.Popen[str], int]:
    child = subprocess.Popen(
        [sys.executable, "-c", script, str(path)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    )
    line = child.stdout.readline().strip()
    word, _, head = line.partition(" ")
    if word != "held" or not head.isdigit():
        _reap(child)
        pytest.fail(f"the holder child did not report 'held <head>' (got {line!r})")
    return child, int(head)


@contextmanager
def _held(path: Path) -> Iterator[tuple[subprocess.Popen[str], int]]:
    child, head = _hold(path)
    try:
        yield child, head
    finally:
        _reap(child)


def _release(child: subprocess.Popen[str]) -> None:
    child.stdin.write("release\n")
    child.stdin.flush()
    assert child.stdout.readline().strip() == "released"
    child.stdin.close()
    assert child.wait(timeout=WAIT) == 0


def _refusal_code(connection: sqlite3.Connection) -> int | None:
    try:
        connection.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as error:
        return error.sqlite_errorcode
    connection.execute("ROLLBACK")
    return None


def _kinds(connection: sqlite3.Connection) -> list[str]:
    return [row[0] for row in connection.execute("SELECT kind FROM events ORDER BY seq")]


def _head(connection: sqlite3.Connection) -> int:
    return connection.execute("SELECT COALESCE(MAX(seq), 0) FROM events").fetchone()[0]


def _counter(connection: sqlite3.Connection) -> int:
    return connection.execute("SELECT seq FROM sqlite_sequence WHERE name = 'events'").fetchone()[0]


def _story_seqs(connection: sqlite3.Connection) -> list[int]:
    return [row[0] for row in connection.execute("SELECT seq FROM events WHERE kind = 'story_upsert' ORDER BY seq")]


def _held_reads(path: Path) -> tuple[int, list[str]]:
    with closing(_database(path).open_reader()) as reader:
        return _head(reader), _kinds(reader)


def _summary(error: BaseException | None) -> tuple[str, str, int, int] | None:
    if error is None:
        return None
    if not hasattr(error, "operation"):
        raise error
    return type(error).__name__, error.operation, error.attempts, error.__cause__.sqlite_errorcode


def _first_write(
    writer: sqlite3.Connection,
    retry: BusyRetry,
    log: AttemptLog,
    holder: subprocess.Popen[str],
    release_on: tuple[str, int] | None,
) -> BaseException | None:
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(retry.run, log.wrap(lambda: _write_story(writer)), operation="record_story")
        if release_on is not None:
            log.wait_for(release_on)
            _release(holder)
        return pending.exception(timeout=WAIT)


def _contend(path: Path, busy_timeout_ms: int, retry: BusyRetry, release_on: tuple[str, int] | None) -> _Contention:
    log = AttemptLog()
    writer = _writer(path, busy_timeout_ms)
    try:
        with _held(path) as (holder, head):
            error = _first_write(writer, retry, log, holder, release_on)
            held_reads = None
            if error is not None:
                held_reads = _held_reads(path)
                _release(holder)
                retry.run(log.wrap(lambda: _write_story(writer)), operation="record_story")
        return _Contention(head, log.calls[0], _summary(error), held_reads, _story_seqs(writer), _counter(writer))
    finally:
        writer.close()


def _fits(log: list[tuple[str, int]], expected: list[object]) -> bool:
    if expected[-1] is not Ellipsis:
        return log == expected
    prefix = expected[:-1]
    last_kind, k = log[-1]
    return log[: len(prefix)] == prefix and (last_kind, k >= 2, ("busy", k) in log) == ("start", True, False)


def _ledger(path: Path) -> tuple[list[str], int, int, int]:
    with closing(_database(path).open_db()) as connection:
        stories = connection.execute("SELECT COUNT(*) FROM stories").fetchone()[0]
        return _kinds(connection), stories, _counter(connection), _head(connection)


def _write_in_one_attempt(path: Path) -> int:
    with closing(_writer(path, 500)) as writer:
        return BusyRetry(attempts=1).run(lambda: _write_story(writer), operation="record_story")


def test_the_foreign_holder_reports_head_and_releases_on_request(tmp_path: Path):
    path = _seeded(tmp_path)
    with closing(sqlite3.connect(path, isolation_level=None, timeout=0)) as probe, _held(path) as (holder, head):
        during = _refusal_code(probe)
        _release(holder)
        after = _refusal_code(probe)
    assert (head, during, after, holder.returncode) == (1, sqlite3.SQLITE_BUSY, None, 0)


def test_hold_fails_the_test_when_the_child_never_reports_held(tmp_path: Path):
    with pytest.raises(pytest.fail.Exception, match="did not report 'held <head>'") as caught:
        _hold(_seeded(tmp_path), script="print('not held', flush=True)")
    assert "'not held'" in str(caught.value)


@pytest.mark.parametrize("busy_timeout_ms, budget, release_on, log, raised, held_reads", [
    pytest.param(30000, {}, ("start", 1), [("start", 1)], None, None, id="waited-out-in-one-attempt"),
    pytest.param(
        200,
        {"attempts": 50, "deadline_seconds": 30.0, "first_pause": 0.05, "pause_cap": 0.2},
        ("busy", 1),
        [("start", 1), ("busy", 1), ...],
        None,
        None,
        id="won-by-a-retry",
    ),
    pytest.param(
        100,
        {"attempts": 3, "deadline_seconds": 30.0, "first_pause": 0.01, "pause_cap": 0.05},
        None,
        [("start", 1), ("busy", 1), ("start", 2), ("busy", 2), ("start", 3), ("busy", 3)],
        ("StoreBusyError", "record_story", 3, sqlite3.SQLITE_BUSY),
        (1, ["run_upsert"]),
        id="past-the-budget",
    ),
])
def test_a_foreign_hold_ends_in_exactly_one_write(
    tmp_path: Path,
    busy_timeout_ms: int,
    budget: dict[str, float],
    release_on: tuple[str, int] | None,
    log: list[object],
    raised: tuple[str, str, int, int] | None,
    held_reads: tuple[int, list[str]] | None,
):
    outcome = _contend(_seeded(tmp_path), busy_timeout_ms, BusyRetry(**budget), release_on)
    assert (_fits(outcome.first_log, log), outcome.raised, outcome.held_reads, outcome.story_seqs, outcome.counter) == (
        True,
        raised,
        held_reads,
        [outcome.head + 1],
        outcome.head + 1,
    ), outcome.first_log


def test_a_writer_killed_between_event_insert_and_row_write_leaves_no_partial_write(tmp_path: Path):
    path = _seeded(tmp_path)
    child = subprocess.run([sys.executable, "-c", _CRASH, str(path)], capture_output=True, text=True, timeout=WAIT)
    after_crash = _ledger(path)
    seq = _write_in_one_attempt(path)
    assert (child.stdout.split("\n"), child.returncode, after_crash, seq) == (
        ["inserted 1", ""],
        -signal.SIGKILL,
        (["run_upsert"], 0, 1, 1),
        2,
    ), child.stderr
