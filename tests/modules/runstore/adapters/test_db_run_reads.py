import sqlite3
from collections.abc import Mapping
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from unlit.infra.clock import SystemClock
from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.processes import LocalProcesses
from unlit.infra.sql.client import SqliteClient
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_holds import DbRunHolds
from unlit.modules.runstore.adapters.db_run_reads import DbRunReads
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.live_control import Lease, LiveControl
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.adapters.store_run_journal import StoreRunJournal
from unlit.modules.runstore.domain.errors import JournalError, RefusedValueError
from unlit.modules.runstore.domain.published import CheckpointEntry
from unlit.modules.runstore.domain.run_replay import RunReplay
from unlit.modules.runstore.domain.run_tree import Run, StoryRun, SubtaskRun

RUN = "20261204T000000Z-aaaaaaaa"
OTHER = "20261204T000001Z-bbbbbbbb"
NOW = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)


class World:
    """A run database under `tmp_path` with two repositories, `repo` and `elsewhere`, written through `holds` and read
    through `reads`."""

    def __init__(self, tmp_path: Path) -> None:
        self.path = tmp_path / "data" / "unlit" / "runs.db"
        self.repo = tmp_path / "repo"
        self.elsewhere = tmp_path / "elsewhere"
        self.repo.mkdir()
        self.elsewhere.mkdir()
        client = SqliteClient(self.path, ())
        database = RunsDatabase(self.path, RandomIds())
        projects = DbProjects(client, LocalFiles())
        parts = {
            "database": database, "projects": projects, "leases": DbLeases(client), "events": DbEvents(client),
            "checkpoints": DbCheckpoints(client), "outbox": DbOutbox(client), "queries": RunQueries(client),
        }
        self.holds = DbRunHolds(
            client=client, rows=DbRunRows(client), clock=SystemClock(), ids=RandomIds(), processes=LocalProcesses(),
            replay=RunReplay(), retry=BusyRetry(), lease=Lease, control=LiveControl, journal=StoreRunJournal,
            **parts,
        )
        self.reads = DbRunReads(replay=RunReplay(), **parts)

    def recorded(self, repo: Path, run_id: str = RUN, claims: tuple[str, ...] = ()) -> str:
        token = self.holds.hold(repo, run_id, claims)
        self.holds.record_run(Run(
            id=run_id, workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m5", status="started",
            started_at=NOW,
        ).model_dump(mode="json"))
        self.holds.record_story(StoryRun(card_id="s1", title="Story", level=0).model_dump(mode="json"))
        self.holds.record_subtask_row("s1", SubtaskRun(card_id="c1", branch="m5/c1", base_branch="main").model_dump(mode="json"))
        return token


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_load_run_answers_the_projects_run_as_json(world: World) -> None:
    world.holds.release(world.recorded(world.repo), failed=False)
    loaded = world.reads.load_run(world.repo, RUN)
    assert loaded is not None and (loaded["id"], loaded["stories"][0]["subtasks"][0]["card_id"]) == (RUN, "c1")


def test_load_run_of_another_projects_run_is_none(world: World) -> None:
    world.holds.release(world.recorded(world.repo), failed=False)
    world.holds.release(world.recorded(world.elsewhere, OTHER), failed=False)
    assert (world.reads.load_run(world.elsewhere, RUN), world.reads.load_run(world.repo, OTHER)) == (None, None)


def test_reads_of_a_missing_database_create_nothing(world: World) -> None:
    answers = (
        world.reads.load_run(world.repo, RUN),
        world.reads.live_claim(world.repo, ["card:c1"], None, lambda row: True),
        world.reads.live_lease(RUN, lambda row: True),
        world.reads.checkpoint_cards(RUN),
    )
    assert (answers, world.path.exists()) == ((None, None, None, []), False)


def test_the_recorded_run_is_its_events_replayed(world: World) -> None:
    world.holds.release(world.recorded(world.repo), failed=False)
    recorded = world.reads.recorded_run(RUN)
    assert (recorded["id"], [story["card_id"] for story in recorded["stories"]]) == (RUN, ["s1"])


def test_a_run_with_no_events_is_a_journal_error(world: World) -> None:
    world.holds.release(world.recorded(world.repo), failed=False)
    with pytest.raises(JournalError):
        world.reads.recorded_run(OTHER)


def subtask_cards(run: Mapping[str, Any]) -> list[str]:
    return [subtask["card_id"] for story in run["stories"] for subtask in story["subtasks"]]


def test_the_recorded_run_is_read_from_the_events_and_never_from_the_rows(world: World) -> None:
    world.holds.release(world.recorded(world.repo), failed=False)
    with closing(sqlite3.connect(world.path)) as connection, connection:
        connection.execute("DELETE FROM subtasks")
    recorded, loaded = world.reads.recorded_run(RUN), world.reads.load_run(world.repo, RUN)
    assert loaded is not None and (subtask_cards(recorded), subtask_cards(loaded)) == (["c1"], [])


def test_a_recorded_event_that_is_no_run_is_a_value_error(world: World) -> None:
    world.holds.release(world.recorded(world.repo), failed=False)
    with closing(sqlite3.connect(world.path)) as connection, connection:
        connection.execute(
            "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source) "
            "SELECT project_id, run_id, run_seq + 100, ts, kind, ?, source FROM events WHERE kind = 'run_upsert'",
            ('{"not": "a run"}',),
        )
    with pytest.raises(ValueError, match="validation error"):
        world.reads.recorded_run(RUN)


def test_a_live_claim_is_the_first_held_key_of_another_run(world: World) -> None:
    token = world.recorded(world.repo, claims=("card:c1",))
    found = world.reads.live_claim(world.repo, ["card:c2", "card:c1"], None, lambda row: True)
    own = world.reads.live_claim(world.repo, ["card:c1"], RUN, lambda row: True)
    dead = world.reads.live_claim(world.repo, ["card:c1"], None, lambda row: False)
    elsewhere = world.reads.live_claim(world.elsewhere, ["card:c1"], None, lambda row: True)
    world.holds.release(token, failed=False)
    assert found is not None and (found[0], found[1].run_id, own, dead, elsewhere) == ("card:c1", RUN, None, None, None)


def test_a_live_lease_is_answered_only_while_live(world: World) -> None:
    token = world.recorded(world.repo)
    live = world.reads.live_lease(RUN, lambda row: True)
    dead = world.reads.live_lease(RUN, lambda row: False)
    world.holds.release(token, failed=False)
    assert (live is not None and live.token, dead, world.reads.live_lease(RUN, lambda row: True)) == (token, None, None)


def test_checkpoint_reads_answer_the_saved_rows(world: World) -> None:
    token = world.recorded(world.repo)
    world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "turn", {"name": "a"}, NOW, None))
    world.holds.release(token, failed=False)
    opened = world.reads.latest_open_checkpoint("c1", "task")
    assert (world.reads.checkpoint_cards(RUN), opened is not None and opened.reason) == ([("c1", "task")], "turn")


def test_pending_comments_filter_by_run_and_cards(world: World) -> None:
    token = world.recorded(world.repo)
    world.holds.enqueue_comment(run_id=RUN, card_id="c1", key="k1", body="one", now=NOW)
    world.holds.enqueue_comment(run_id=RUN, card_id="c2", key="k2", body="two", now=NOW)
    world.holds.release(token, failed=False)
    assert (
        [row.key for row in world.reads.pending_comments(RUN, None)],
        [row.key for row in world.reads.pending_comments(None, ["c2"])],
        world.reads.pending_comments(None, []),
        world.reads.pending_comments(OTHER, None),
    ) == (["k1", "k2"], ["k2"], [], [])


def test_a_run_checkpoint_is_the_named_runs_newest(world: World) -> None:
    token = world.recorded(world.repo)
    world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "turn", {"name": "a"}, NOW, None))
    world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "escalated", {"name": "b"}, NOW, None))
    world.holds.release(token, failed=False)
    other = world.recorded(world.repo, run_id=OTHER)
    world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "done", {"name": "c"}, NOW, None))
    world.holds.release(other, failed=False)

    newest = world.reads.latest_run_checkpoint(RUN, "c1", turn_only=False)
    turn = world.reads.latest_run_checkpoint(RUN, "c1", turn_only=True)

    assert (
        newest is not None and (newest.run_id, newest.reason, newest.agent),
        turn is not None and (turn.run_id, turn.reason, turn.agent),
    ) == ((RUN, "escalated", {"name": "b"}), (RUN, "turn", {"name": "a"}))


def test_a_run_checkpoint_of_an_unknown_run_or_card_is_none(world: World) -> None:
    token = world.recorded(world.repo)
    world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "turn", {}, NOW, None))
    world.holds.release(token, failed=False)

    assert (
        world.reads.latest_run_checkpoint("20261204T000009Z-cccccccc", "c1", turn_only=False),
        world.reads.latest_run_checkpoint(RUN, "c9", turn_only=False),
        world.reads.latest_run_checkpoint(RUN, "c9", turn_only=True),
    ) == (None, None, None)


def test_a_run_checkpoint_of_a_missing_database_is_none_and_creates_nothing(world: World) -> None:
    answers = (
        world.reads.latest_run_checkpoint(RUN, "c1", turn_only=False),
        world.reads.latest_run_checkpoint(RUN, "c1", turn_only=True),
    )
    assert (answers, world.path.exists()) == ((None, None), False)


def test_stored_values_that_do_not_read_back_are_refused_under_their_own_names(world: World) -> None:
    token = world.recorded(world.repo, claims=("card:c1",))
    with closing(sqlite3.connect(world.path)) as connection, connection:
        connection.execute("UPDATE run_leases SET heartbeat_at = 'junk'")
        connection.execute(
            "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source) "
            "SELECT project_id, run_id, run_seq + 100, ts, kind, ?, source FROM events WHERE kind = 'run_upsert'",
            ('{"not": "a run"}',),
        )
    with pytest.raises(RefusedValueError) as claim:
        world.reads.live_claim(world.repo, ["card:c1"], None, lambda row: True)
    with pytest.raises(RefusedValueError) as replayed:
        world.reads.recorded_run(RUN)
    world.holds.release(token, failed=False)
    assert (claim.value.kind, str(claim.value), replayed.value.kind) == (
        "ValueError", "Invalid isoformat string: 'junk'", "ValidationError"
    )
