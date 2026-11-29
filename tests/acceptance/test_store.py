import sqlite3
import threading

import pytest

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings

INSERT = "INSERT INTO projects (id, name, root_path, created_at) VALUES ('{0}', '{0}', '/r/{0}', 'now')"


def _names(store) -> list[str]:
    with store.connect() as connection:
        return [row["name"] for row in connection.execute("SELECT name FROM projects ORDER BY name")]


def _version(store) -> int:
    with store.connect() as connection:
        return connection.execute("PRAGMA user_version").fetchone()[0]


def _use(store) -> None:
    with store.connect():
        pass


def _add(store, name: str, commit: bool) -> None:
    with store.connect() as connection:
        connection.execute(INSERT.format(name))
        if commit:
            connection.commit()


def _fail_inside_a_write(store) -> None:
    with store.connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(INSERT.format("lost"))
        raise RuntimeError("boom")


def test_the_same_thread_gets_the_same_connection_on_every_connect(settings: Settings):
    store = build_app(settings).store
    with store.connect() as first:
        pass
    with store.connect() as second:
        pass
    assert first is second


def test_another_thread_gets_its_own_connection(settings: Settings):
    store = build_app(settings).store
    seen = []

    def work():
        with store.connect() as connection:
            seen.append(connection)
            connection.execute("SELECT 1")

    with store.connect() as here:
        thread = threading.Thread(target=work)
        thread.start()
        thread.join()
    assert (len(seen), seen[0] is here) == (1, False)


def test_the_connection_is_set_up_with_wal_foreign_keys_and_named_columns(settings: Settings):
    with build_app(settings).store.connect() as connection:
        assert (connection.execute("PRAGMA journal_mode").fetchone()[0], connection.execute("PRAGMA foreign_keys").fetchone()[0],
                connection.row_factory) == ("wal", 1, sqlite3.Row)


def test_the_store_is_opened_and_migrated_once_however_many_times_it_is_used(settings: Settings, monkeypatch):
    opened = []
    real_connect = sqlite3.connect

    def tracking_connect(*args, **kwargs):
        opened.append(args)
        return real_connect(*args, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", tracking_connect)
    store = build_app(settings).store
    for _ in range(3):
        _names(store)
    versions = [_version(store) for _ in range(2)]
    assert (len(opened), versions[0] > 0, versions[0] == versions[1]) == (1, True, True)


def test_an_uncommitted_write_is_rolled_back_when_the_block_exits(settings: Settings):
    store = build_app(settings).store
    _add(store, "lost", commit=False)
    with store.connect() as connection:
        assert (connection.in_transaction, _names(store)) == (False, [])


def test_an_uncommitted_write_is_rolled_back_when_the_block_raises(settings: Settings):
    store = build_app(settings).store
    with pytest.raises(RuntimeError):
        _fail_inside_a_write(store)
    with store.connect() as connection:
        assert (connection.in_transaction, _names(store)) == (False, [])


def test_a_committed_write_survives_the_block_exit(settings: Settings):
    store = build_app(settings).store
    _add(store, "kept", commit=True)
    assert _names(store) == ["kept"]


def test_a_transaction_left_open_does_not_hold_the_write_lock_after_the_block_exits(settings: Settings):
    store = build_app(settings).store
    with store.connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
    other = sqlite3.connect(settings.data_dir / "unlit.db", timeout=0.1)
    try:
        other.execute("BEGIN IMMEDIATE")
        other.rollback()
    finally:
        other.close()


def test_nested_blocks_share_the_connection_and_only_the_outermost_ends_the_transaction(settings: Settings):
    store = build_app(settings).store
    with store.connect() as outer:
        outer.execute(INSERT.format("pending"))
        with store.connect() as inner:
            pass
        assert (inner is outer, outer.in_transaction) == (True, True)
    assert _names(store) == []


def test_connect_after_close_gives_a_working_fresh_connection(settings: Settings):
    store = build_app(settings).store
    _add(store, "kept", commit=True)
    with store.connect() as before:
        pass
    store.close()
    with store.connect() as after:
        assert (after is before, _names(store)) == (False, ["kept"])


def test_close_closes_the_connection_of_the_calling_thread(settings: Settings):
    store = build_app(settings).store
    with store.connect() as connection:
        pass
    store.close()
    with pytest.raises(sqlite3.ProgrammingError):
        connection.execute("SELECT 1")


def test_close_without_a_connection_creates_nothing(settings: Settings):
    build_app(settings).store.close()
    assert settings.data_dir.exists() is False


def test_two_stores_on_one_file_see_each_others_committed_writes(settings: Settings):
    writer, reader = build_app(settings).store, build_app(settings).store
    assert _names(reader) == []
    _add(writer, "first", commit=True)
    assert _names(reader) == ["first"]
    _add(reader, "second", commit=True)
    assert _names(writer) == ["first", "second"]


def test_peek_sees_a_write_committed_through_the_live_connection(settings: Settings):
    store = build_app(settings).store
    _add(store, "seen", commit=True)
    with store.peek() as peeked:
        assert [row["name"] for row in peeked.execute("SELECT name FROM projects")] == ["seen"]


def test_a_failed_setup_leaves_no_connection_behind(settings: Settings):
    settings.data_dir.mkdir(parents=True)
    (settings.data_dir / "unlit.db").write_text("not sqlite", encoding="utf-8")
    store = build_app(settings).store
    for _ in range(2):
        with pytest.raises(sqlite3.DatabaseError):
            _use(store)
