import sqlite3
import subprocess
import sys
import textwrap
from contextlib import closing
from pathlib import Path

import pytest

WAIT = 60.0
"""Seconds any wait on a child may take; it only bounds a broken test."""

RUN_ID = "run-2026-10-07-01"

_TAKER = textwrap.dedent(
    """
    import sys
    from pathlib import Path

    from unlit.infra.clock import SystemClock
    from unlit.infra.files import LocalFiles
    from unlit.infra.ids import RandomIds
    from unlit.infra.sql.client import Migration, SqliteClient
    from unlit.modules.runstore.adapters.busy_retry import BusyRetry
    from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
    from unlit.modules.runstore.adapters.db_events import DbEvents
    from unlit.modules.runstore.adapters.db_leases import DbLeases
    from unlit.modules.runstore.adapters.db_outbox import DbOutbox
    from unlit.modules.runstore.adapters.db_projects import DbProjects
    from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
    from unlit.modules.runstore.adapters.db_run_store import DbRunStore
    from unlit.modules.runstore.adapters.run_queries import RunQueries
    from unlit.modules.runstore.adapters.run_replay import RunReplay
    from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
    from unlit.modules.runstore.domain.errors import LeaseHeldError

    path, repo, run_id, token, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
    client = SqliteClient(path, (Migration(SCHEMA_VERSION, SCHEMA),))
    clock = SystemClock()
    store = DbRunStore.open(
        client, RunsDatabase(path, RandomIds()), DbProjects(client, LocalFiles()), DbLeases(client), DbEvents(client),
        DbRunRows(client), DbCheckpoints(client), DbOutbox(client), RunQueries(client), RunReplay(), clock, BusyRetry(), repo, run_id,
        clock.now(),
    )
    try:
        if mode == "plant":
            store.take_lease(token=token, pid=0, host="h", now=clock.now(), is_live=lambda row: False)
            print("planted", flush=True)
        else:
            print("ready", flush=True)
            if sys.stdin.readline().strip() != "go":
                raise SystemExit("no go")
            try:
                store.take_lease(token=token, pid=0, host="h", now=clock.now(), is_live=lambda row: row.token != "t0")
            except LeaseHeldError as error:
                print(type(error).__name__, flush=True)
            else:
                print("took", flush=True)
    finally:
        store.close()
    """
)
"""A real second process over `runs.db`: `plant` leaves a lease under its token and exits without releasing it; any
other mode takes the run's lease once told `go` on stdin, counting only a lease under `t0` as dead."""


def _child(path: Path, repo: Path, token: str, mode: str) -> "subprocess.Popen[str]":
    return subprocess.Popen(
        [sys.executable, "-c", _TAKER, str(path), str(repo), RUN_ID, token, mode],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )


@pytest.mark.parametrize("attempt", [pytest.param(n, id=f"attempt-{n}") for n in range(20)])
def test_two_processes_taking_one_dead_lease_leave_exactly_one_owner(tmp_path, attempt):
    path, repo = tmp_path / "data" / "runs.db", tmp_path / "repo"
    repo.mkdir()
    planter = _child(path, repo, "t0", "plant")
    assert planter.communicate(timeout=WAIT)[0].strip() == "planted"
    tokens = ("ta", "tb")
    children = [_child(path, repo, token, "race") for token in tokens]
    try:
        for child in children:
            assert child.stdout is not None and child.stdout.readline().strip() == "ready"
        for child in children:
            assert child.stdin is not None
            child.stdin.write("go\n")
            child.stdin.flush()
        outcomes = {token: child.communicate(timeout=WAIT)[0].strip() for token, child in zip(tokens, children, strict=True)}
    finally:
        for child in children:
            if child.poll() is None:
                child.kill()
                child.wait()

    with closing(sqlite3.connect(path)) as connection:
        holder = connection.execute("SELECT token FROM run_leases WHERE run_id = ?", (RUN_ID,)).fetchone()[0]
    assert sorted(outcomes.values()) == ["LeaseHeldError", "took"]
    assert [child.returncode for child in children] == [0, 0]
    assert holder == next(token for token, outcome in outcomes.items() if outcome == "took")
