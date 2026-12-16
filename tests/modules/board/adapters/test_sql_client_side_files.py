"""The `-wal` and `-shm` files of a shared SQLite database stay under the connections that use them."""

import logging
import os
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.infra.process_fork import fork_session
from unlit.infra.sql.client import Migration, SqliteClient, close_every_connection

MIGRATIONS = (Migration(1, ("CREATE TABLE marks (n INTEGER)",)),)
OTHER_PROCESS = (
    "import sys\n"
    "from pathlib import Path\n"
    "from unlit.infra.sql.client import Migration, SqliteClient\n"
    "client = SqliteClient(Path(sys.argv[1]), (Migration(1, ('CREATE TABLE marks (n INTEGER)',)),))\n"
    "with client.connect() as connection:\n"
    "    connection.execute('INSERT INTO marks VALUES (?)', (int(sys.argv[2]),))\n"
    "    connection.commit()\n"
    "    print(connection.execute('SELECT count(*) FROM marks').fetchone()[0])\n"
)


def side_files(db: Path) -> tuple[tuple[int, int] | None, ...]:
    found = []
    for suffix in ("-wal", "-shm"):
        path = Path(f"{db}{suffix}")
        found.append((path.stat().st_dev, path.stat().st_ino) if path.exists() else None)
    return tuple(found)


def another_process_writes(db: Path, mark: int) -> int:
    done = subprocess.run(
        [sys.executable, "-c", OTHER_PROCESS, str(db), str(mark)], capture_output=True, text=True, check=True
    )
    return int(done.stdout)


def count(client: SqliteClient) -> int:
    with client.connect() as connection:
        return connection.execute("SELECT count(*) FROM marks").fetchone()[0]


def test_a_forked_controller_keeps_its_side_files_when_the_launcher_and_another_process_close_the_database(tmp_path):
    db = tmp_path / "unlit.db"
    log = tmp_path / "controller.log"
    log.touch()
    ready_read, ready_write = os.pipe()
    release_read, release_write = os.pipe()
    client = SqliteClient(db, MIGRATIONS)
    with client.connect() as connection:
        connection.execute("INSERT INTO marks VALUES (0)")
        connection.commit()

    def controller() -> None:
        with client.connect() as connection:
            connection.execute("INSERT INTO marks VALUES (1)")
            connection.commit()
            os.write(ready_write, b"r")
            os.read(release_read, 1)
            connection.execute("INSERT INTO marks VALUES (2)")
            connection.commit()

    pid, go, _ = fork_session(controller, log)
    os.close(ready_write)
    os.close(release_read)
    go()
    try:
        assert os.read(ready_read, 1) == b"r", log.read_text()
        held = side_files(db)
        client.close()
        assert (another_process_writes(db, 3), side_files(db)) == (3, held)
    finally:
        os.write(release_write, b"x")
        _, status = os.waitpid(pid, 0)

    assert (os.waitstatus_to_exitcode(status), another_process_writes(db, 4)) == (0, 5)


def test_a_connection_whose_side_files_were_removed_reopens_and_sees_what_other_processes_wrote(tmp_path, caplog):
    db = tmp_path / "unlit.db"
    client = SqliteClient(db, MIGRATIONS)
    assert count(client) == 0
    for suffix in ("-wal", "-shm"):
        Path(f"{db}{suffix}").unlink()
    assert another_process_writes(db, 1) == 1

    with caplog.at_level(logging.WARNING, logger="unlit.infra.sql.client"):
        assert count(client) == 1

    assert any("removed or replaced" in record.message for record in caplog.records)


def test_a_connection_whose_side_files_are_unchanged_is_kept_and_nothing_is_logged(tmp_path, caplog):
    client = SqliteClient(tmp_path / "unlit.db", MIGRATIONS)
    with client.connect() as first:
        pass
    assert another_process_writes(tmp_path / "unlit.db", 1) == 1

    with caplog.at_level(logging.WARNING, logger="unlit.infra.sql.client"), client.connect() as second:
        pass

    assert (second is first, caplog.records) == (True, [])


def test_closing_every_connection_closes_the_connection_of_each_thread_and_the_next_use_opens_a_fresh_one(tmp_path):
    client = SqliteClient(tmp_path / "unlit.db", MIGRATIONS)
    held: list[object] = []
    opened = threading.Event()
    release = threading.Event()

    def other_thread() -> None:
        with client.connect() as connection:
            held.append(connection)
        opened.set()
        release.wait()

    thread = threading.Thread(target=other_thread)
    thread.start()
    opened.wait()
    with client.connect() as mine:
        pass

    close_every_connection()

    release.set()
    thread.join()
    outcomes: list[Callable[[], object]] = [lambda c=c: c.execute("SELECT 1") for c in (*held, mine)]
    for outcome in outcomes:
        with pytest.raises(Exception, match="closed"):
            outcome()
    assert count(client) == 0


def test_a_thread_that_ended_gives_up_its_connection_when_another_thread_opens_one(tmp_path):
    client = SqliteClient(tmp_path / "unlit.db", MIGRATIONS)
    held: list[object] = []

    def short_lived() -> None:
        with client.connect() as connection:
            held.append(connection)

    thread = threading.Thread(target=short_lived)
    thread.start()
    thread.join()

    assert count(client) == 0
    with pytest.raises(Exception, match="closed"):
        held[0].execute("SELECT 1")
