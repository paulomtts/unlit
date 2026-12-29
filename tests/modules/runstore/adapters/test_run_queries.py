import json
import sqlite3
from collections.abc import Callable
from contextlib import closing, nullcontext
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import get_args

import pytest

from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import SCHEMA
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_cursor import ALL_PROJECTS, AllProjects, RunCursor
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunStatus
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, Status, StoryRun, SubtaskRun

TS = "2026-10-07T12:00:00+00:00"
T1 = "2026-10-01T09:00:00+00:00"
T2 = "2026-10-02T09:00:00+00:00"
T3 = "2026-10-03T09:00:00+00:00"

P, Q = 1, 2

ORPHAN = 1001

_DISPATCH = json.dumps({"harness": "claude", "model": "m", "role": "r", "cwd": "/w", "prompt_path": "/p", "result_path": "/r"})

Seed = Callable[[sqlite3.Connection], None]


def _client(folder: Path) -> SqliteClient:
    return SqliteClient(folder / "runs.db", (Migration(1, SCHEMA),))


def _project(connection: sqlite3.Connection, repo_dir: str) -> int:
    return connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES (?, ?)", (repo_dir, TS)).lastrowid


def _projects(connection: sqlite3.Connection) -> tuple[int, int]:
    found = (_project(connection, "/repo"), _project(connection, "/other-repo"))
    assert found == (P, Q)
    return found


def _seed(client: SqliteClient, seed: Seed) -> None:
    with client.connect() as connection:
        _projects(connection)
        seed(connection)
        connection.commit()


def _seeded(folder: Path, seed: Seed) -> RunQueries:
    client = _client(folder)
    _seed(client, seed)
    return RunQueries(client)


def _insert_run(
    connection: sqlite3.Connection,
    run_id: str,
    *,
    project_id: int,
    started_at: str | None,
    status: str = "started",
    workflow: str = "milestone",
    config: str = "{}",
    milestone_id: str | None = None,
) -> None:
    connection.execute(
        "INSERT INTO runs (project_id, id, workflow, repo_dir, base_branch, branch_prefix, status, started_at, config,"
        " milestone_id) VALUES (?, ?, ?, '/runs-repo', 'main', 'm1/', ?, ?, ?, ?)",
        (project_id, run_id, workflow, status, started_at, config, milestone_id),
    )


def _insert_orphan(connection: sqlite3.Connection, run_id: str, *, started_at: str | None) -> None:
    connection.commit()
    connection.execute("PRAGMA foreign_keys=OFF")
    try:
        _insert_run(connection, run_id, project_id=ORPHAN, started_at=started_at)
        connection.commit()
    finally:
        connection.execute("PRAGMA foreign_keys=ON")


def _story(connection: sqlite3.Connection, run_id: str, card_id: str, *, position: int, status: str = "pending") -> None:
    connection.execute(
        "INSERT INTO stories (project_id, run_id, card_id, title, level, status, position) VALUES (?, ?, ?, 'T', 0, ?, ?)",
        (P, run_id, card_id, status, position),
    )


def _subtask(
    connection: sqlite3.Connection, run_id: str, story_id: str, card_id: str, *, position: int, status: str = "pending"
) -> None:
    connection.execute(
        "INSERT INTO subtasks (project_id, run_id, story_id, card_id, branch, base_branch, status, position)"
        " VALUES (?, ?, ?, ?, 'b', 'main', ?, ?)",
        (P, run_id, story_id, card_id, status, position),
    )


def _phase(
    connection: sqlite3.Connection,
    run_id: str,
    story_id: str,
    card_id: str,
    name: str,
    *,
    position: int,
    status: str = "pending",
    started_at: str | None = None,
) -> None:
    connection.execute(
        "INSERT INTO phases (project_id, run_id, story_id, card_id, name, kind, status, started_at, position)"
        " VALUES (?, ?, ?, ?, ?, 'agent', ?, ?, ?)",
        (P, run_id, story_id, card_id, name, status, started_at, position),
    )


def _attempt(
    connection: sqlite3.Connection,
    run_id: str,
    story_id: str,
    card_id: str,
    phase: str,
    n: int,
    *,
    status: str = "started",
    dispatch: str = _DISPATCH,
) -> None:
    connection.execute(
        "INSERT INTO attempts (project_id, run_id, story_id, card_id, phase, n, status, dispatch) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (P, run_id, story_id, card_id, phase, n, status, dispatch),
    )


def _a_run_with_a_tree(connection: sqlite3.Connection) -> None:
    _insert_run(connection, "run-a", project_id=P, started_at=T1, milestone_id="m-1")
    _story(connection, "run-a", "s-0", position=2)
    _story(connection, "run-a", "s-1", position=1, status="started")
    _subtask(connection, "run-a", "s-1", "c-1", position=1, status="started")
    _phase(connection, "run-a", "s-1", "c-1", "plan", position=2)
    _phase(connection, "run-a", "s-1", "c-1", "spec", position=1, status="started", started_at=T1)
    _attempt(connection, "run-a", "s-1", "c-1", "spec", 2, status="ok")
    _attempt(connection, "run-a", "s-1", "c-1", "spec", 1, status="gate_failed")
    _insert_run(connection, "run-b", project_id=Q, started_at=T2)
    _story(connection, "run-b", "s-1", position=1)
    _subtask(connection, "run-b", "s-1", "c-1", position=1)
    _phase(connection, "run-b", "s-1", "c-1", "spec", position=1)
    _attempt(connection, "run-b", "s-1", "c-1", "spec", 9)


def _ids(summaries) -> list[str]:
    return [summary.id for summary in summaries]


def _page_through(queries: RunQueries, scope: int | AllProjects, limit: int) -> list[str]:
    """Every id `scope` lists, page by page of `limit`, each page starting after the last id of the one before, until an
    empty page."""
    seen: list[str] = []
    before = None
    for _ in range(50):
        page = queries.list_runs(project_id=scope, limit=limit, before=before)
        if not page:
            return seen
        assert len(page) <= limit
        seen.extend(_ids(page))
        found = queries.run_cursor(page[-1].id)
        assert found is not None
        before = found[0]
    raise AssertionError(f"paging never ended: {seen}")


def _instants(connection: sqlite3.Connection) -> None:
    _insert_run(connection, "run-early", project_id=P, started_at="2026-10-01T08:59:59+00:00")
    _insert_run(connection, "run-exact", project_id=P, started_at=T1)
    _insert_run(connection, "run-half", project_id=P, started_at="2026-10-01T09:00:00.500000+00:00")
    _insert_run(connection, "run-null", project_id=P, started_at=None)


def _task_run(workflow: str, own: tuple[tuple[str, int], ...], others: tuple[tuple[str, int], ...]) -> Seed:
    def seed(connection: sqlite3.Connection) -> None:
        _insert_run(connection, "run-a", project_id=P, started_at=None, workflow=workflow)
        _insert_run(connection, "run-b", project_id=Q, started_at=None, workflow="task")
        for story, (card_id, position) in enumerate(own, start=1):
            _subtask(connection, "run-a", f"s-{story}", card_id, position=position)
        for card_id, position in others:
            _subtask(connection, "run-b", "s-1", card_id, position=position)

    return seed


def _bare(connection: sqlite3.Connection) -> None:
    _insert_run(connection, "run-a", project_id=P, started_at=None)


def _counted(connection: sqlite3.Connection) -> None:
    _insert_run(connection, "run-a", project_id=P, started_at=None)
    _insert_run(connection, "run-b", project_id=Q, started_at=None)
    for position, status in enumerate(("done", "failed", "cancelled"), start=1):
        _story(connection, "run-a", f"s-{position}", position=position, status=status)
    for position, status in enumerate(("done", "done", "escalated", "stopped"), start=1):
        _subtask(connection, "run-a", "s-1", f"c-{position}", position=position, status=status)
    _story(connection, "run-b", "s-1", position=1, status="done")
    _subtask(connection, "run-b", "s-1", "c-1", position=1, status="done")


Phase = tuple[str, str, str, int, str, str | None]


def _in_flight(phases: tuple[Phase, ...], attempts: tuple[tuple[str, str, int], ...] = ()) -> Seed:
    def seed(connection: sqlite3.Connection) -> None:
        _insert_run(connection, "run-a", project_id=P, started_at=None)
        _insert_run(connection, "run-b", project_id=Q, started_at=None)
        for story_id, card_id, name, position, status, started_at in phases:
            _phase(connection, "run-a", story_id, card_id, name, position=position, status=status, started_at=started_at)
        for run_id, phase, n in attempts:
            _attempt(connection, run_id, "s-1", "c-1", phase, n)

    return seed


_SPEC_STARTED: tuple[Phase, ...] = (("s-1", "c-1", "spec", 1, "started", T1),)


_NO_MODEL = json.dumps({"harness": "claude", "role": "r", "cwd": "/w", "prompt_path": "/p", "result_path": "/r"})


def _drifted(*, story_status: str = "pending", dispatch: str = _DISPATCH, config: str = "{}", run_status: str = "started") -> Seed:
    def seed(connection: sqlite3.Connection) -> None:
        _insert_run(connection, "run-a", project_id=P, started_at=None, status=run_status, config=config)
        _story(connection, "run-a", "s-1", position=1, status=story_status)
        _subtask(connection, "run-a", "s-1", "c-1", position=1)
        _phase(connection, "run-a", "s-1", "c-1", "spec", position=1)
        _attempt(connection, "run-a", "s-1", "c-1", "spec", 1, dispatch=dispatch)

    return seed


_EVERY_QUERY: list[Callable[[RunQueries], object]] = [
    lambda queries: queries.list_runs(project_id=ALL_PROJECTS),
    lambda queries: queries.latest_run_id(project_id=P),
    lambda queries: queries.run_cursor("run-a"),
    lambda queries: queries.run_project_id("run-a"),
    lambda queries: queries.run_known("run-a"),
    lambda queries: queries.load_run("run-a"),
    lambda queries: queries.run_status("run-a"),
    lambda queries: queries.run_config("run-a"),
]


def test_list_runs_lists_only_the_given_projects_runs(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-mine", project_id=P, started_at=T1)
        _insert_run(connection, "run-theirs", project_id=Q, started_at=T2)

    queries = _seeded(tmp_path, seed)
    assert (
        _ids(queries.list_runs(project_id=P)),
        _ids(queries.list_runs(project_id=Q)),
        queries.list_runs(project_id=None),
        queries.latest_run_id(project_id=P),
        queries.latest_run_id(project_id=None),
    ) == (["run-mine"], ["run-theirs"], [], "run-mine", None)


def _statements_of_latest_run_id(folder: Path, runs: int) -> tuple[int, str | None]:
    def seed(connection):
        for n in range(runs):
            _insert_run(connection, f"run-{n:03}", project_id=P, started_at=f"2026-10-01T09:{n:02}:00+00:00")

    queries = _seeded(folder, seed)
    statements: list[str] = []
    with _client(folder).connect() as connection:
        connection.set_trace_callback(statements.append)
        latest = queries.latest_run_id(project_id=P, connection=connection)
    return len(statements), latest


def test_latest_run_id_costs_the_same_queries_for_one_run_and_for_many(tmp_path):
    one, latest_of_one = _statements_of_latest_run_id(tmp_path / "one", 1)
    many, latest_of_many = _statements_of_latest_run_id(tmp_path / "many", 12)

    assert (latest_of_one, latest_of_many) == ("run-000", "run-011")
    assert many == one


def test_run_project_id_is_the_runs_project_or_none(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-mine", project_id=P, started_at=T1)
        _insert_run(connection, "run-theirs", project_id=Q, started_at=T2)

    queries = _seeded(tmp_path, seed)
    assert (queries.run_project_id("run-mine"), queries.run_project_id("run-theirs"), queries.run_project_id("no-such-run")) == (
        P,
        Q,
        None,
    )


def test_run_known_is_true_for_an_events_row_or_a_runs_row(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-rows", project_id=P, started_at=None)
        connection.execute(
            "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source)"
            " VALUES (?, 'run-events', 1, ?, 'lease_acquired', '{}', 'live')",
            (P, TS),
        )

    client = _client(tmp_path)
    _seed(client, seed)
    queries = RunQueries(client)
    with client.connect() as connection:
        known = (queries.run_known("run-rows"), queries.run_known("run-events"), queries.run_known("nope"))
        open_after = connection.in_transaction
    assert (known, open_after) == ((True, True, False), False)


@pytest.mark.parametrize(
    "call",
    [
        pytest.param(lambda queries: queries.list_runs(P), id="list-runs-positional"),
        pytest.param(lambda queries: queries.list_runs(), id="list-runs-missing"),
        pytest.param(lambda queries: queries.latest_run_id(P), id="latest-run-id-positional"),
        pytest.param(lambda queries: queries.latest_run_id(), id="latest-run-id-missing"),
    ],
)
def test_list_runs_and_latest_run_id_take_project_id_by_keyword_only(tmp_path, call):
    queries = RunQueries(_client(tmp_path))
    with pytest.raises(TypeError):
        call(queries)


def test_list_runs_rows_carry_their_project_beside_their_own_repo_dir(tmp_path):
    queries = _seeded(tmp_path, lambda connection: _insert_run(connection, "run-mine", project_id=P, started_at=T1))
    [summary] = queries.list_runs(project_id=P)
    assert (summary.project, summary.repo_dir) == (RunProject(id=P, repo_dir=Path("/repo")), Path("/runs-repo"))


def test_list_runs_lists_a_run_with_no_project_row_with_a_null_project(tmp_path):
    queries = _seeded(tmp_path, lambda connection: _insert_orphan(connection, "run-orphan", started_at=None))
    [summary] = queries.list_runs(project_id=ORPHAN)
    assert (summary.id, summary.project) == ("run-orphan", None)


def test_all_projects_lists_every_projects_runs_in_one_order(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-a1", project_id=P, started_at="2026-09-01T09:00:00+00:00")
        _insert_run(connection, "run-b2", project_id=Q, started_at="2026-09-02T09:00:00+00:00")
        _insert_run(connection, "run-a3", project_id=P, started_at="2026-09-03T09:00:00+00:00")

    queries = _seeded(tmp_path, seed)
    listed = queries.list_runs(project_id=ALL_PROJECTS)
    assert (_ids(listed), [summary.project.id for summary in listed], queries.list_runs(project_id=None)) == (
        ["run-a3", "run-b2", "run-a1"],
        [P, Q, P],
        [],
    )


def test_all_projects_lists_a_run_with_no_project_row_with_a_null_project(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-mine", project_id=P, started_at="2026-09-02T09:00:00+00:00")
        _insert_orphan(connection, "run-orphan", started_at="2026-09-01T09:00:00+00:00")

    listed = _seeded(tmp_path, seed).list_runs(project_id=ALL_PROJECTS)
    assert (_ids(listed), [summary.project for summary in listed]) == (
        ["run-mine", "run-orphan"],
        [RunProject(id=P, repo_dir=Path("/repo")), None],
    )


def test_all_projects_lists_a_legacy_cancelled_run_as_canceled(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-old", project_id=Q, started_at="2026-09-01T09:00:00+00:00", status="cancelled")
        _insert_run(connection, "run-new", project_id=P, started_at="2026-09-02T09:00:00+00:00")

    queries = _seeded(tmp_path, seed)
    listed = queries.list_runs(project_id=ALL_PROJECTS, limit=1)
    cursor, _ = queries.run_cursor("run-new")
    rest = queries.list_runs(project_id=ALL_PROJECTS, limit=1, before=cursor)
    assert (_ids(listed), [(summary.id, summary.status) for summary in rest]) == (["run-new"], [("run-old", "canceled")])


def test_limit_returns_the_newest_rows(tmp_path):
    def seed(connection):
        for day in (1, 2, 3):
            _insert_run(connection, f"run-{day}", project_id=P, started_at=f"2026-09-0{day}T09:00:00+00:00")

    queries = _seeded(tmp_path, seed)
    assert (_ids(queries.list_runs(project_id=P, limit=2)), _ids(queries.list_runs(project_id=P, limit=10))) == (
        ["run-3", "run-2"],
        ["run-3", "run-2", "run-1"],
    )


@pytest.mark.parametrize("limit", [1, 2, 3])
def test_paging_by_run_id_never_skips_or_repeats_a_run(tmp_path, limit):
    def seed(connection):
        _insert_run(connection, "run-a", project_id=P, started_at=T1)
        _insert_run(connection, "run-b", project_id=P, started_at=T2)
        _insert_run(connection, "run-c", project_id=Q, started_at=T2)
        _insert_run(connection, "run-d", project_id=P, started_at=T2)
        _insert_run(connection, "run-e", project_id=P, started_at=T3)
        _insert_run(connection, "run-n1", project_id=P, started_at=None)
        _insert_run(connection, "run-n2", project_id=Q, started_at=None)

    queries = _seeded(tmp_path, seed)
    assert (
        _page_through(queries, P, limit),
        _page_through(queries, ALL_PROJECTS, limit),
        _ids(queries.list_runs(project_id=ALL_PROJECTS)),
    ) == (
        _ids(queries.list_runs(project_id=P)),
        ["run-e", "run-d", "run-c", "run-b", "run-a", "run-n2", "run-n1"],
        ["run-e", "run-d", "run-c", "run-b", "run-a", "run-n2", "run-n1"],
    )


def test_a_dated_cursor_keeps_every_null_started_run(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-a", project_id=P, started_at=T1)
        _insert_run(connection, "run-b", project_id=P, started_at=T2)
        _insert_run(connection, "run-n", project_id=P, started_at=None)

    queries = _seeded(tmp_path, seed)
    cursor, _ = queries.run_cursor("run-b")
    assert _ids(queries.list_runs(project_id=P, before=cursor)) == ["run-a", "run-n"]


def test_a_null_started_cursor_keeps_only_null_started_runs_with_a_smaller_id(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-dated", project_id=P, started_at=T1)
        for run_id in ("run-n1", "run-n2", "run-n3"):
            _insert_run(connection, run_id, project_id=P, started_at=None)

    queries = _seeded(tmp_path, seed)
    cursor, _ = queries.run_cursor("run-n2")
    assert (cursor, _ids(queries.list_runs(project_id=P, before=cursor))) == (
        RunCursor(started_at=None, id="run-n2"),
        ["run-n1"],
    )


def test_the_last_row_as_cursor_is_an_empty_page(tmp_path):
    queries = _seeded(tmp_path, lambda connection: _insert_run(connection, "run-a", project_id=P, started_at=T1))
    cursor, _ = queries.run_cursor("run-a")
    assert queries.list_runs(project_id=P, limit=5, before=cursor) == []


@pytest.mark.parametrize(
    "before",
    [
        pytest.param(datetime(2026, 10, 1, 9, 0, tzinfo=UTC), id="utc"),
        pytest.param(datetime(2026, 10, 1, 11, 0, tzinfo=timezone(timedelta(hours=2))), id="offset"),
        pytest.param(datetime.fromisoformat("2026-10-01T09:00:00"), id="naive"),
        pytest.param(datetime.fromisoformat("2026-10-01T09:00:00Z"), id="z"),
        pytest.param(datetime(2026, 10, 1, 14, 30, tzinfo=timezone(timedelta(hours=5, minutes=30))), id="half-hour-offset"),
    ],
)
def test_before_an_instant_is_strict_and_compared_in_utc(tmp_path, before):
    queries = _seeded(tmp_path, _instants)
    assert _ids(queries.list_runs(project_id=P, before=before)) == ["run-early"]


def test_before_an_instant_counts_fractional_seconds_and_drops_null_starts(tmp_path):
    queries = _seeded(tmp_path, _instants)
    half = datetime(2026, 10, 1, 9, 0, 0, 500000, tzinfo=UTC)
    half_at_plus_two = datetime(2026, 10, 1, 11, 0, 0, 500000, tzinfo=timezone(timedelta(hours=2)))
    later = datetime(2026, 10, 2, tzinfo=UTC)
    assert (
        _ids(queries.list_runs(project_id=P, before=half)),
        _ids(queries.list_runs(project_id=P, before=half_at_plus_two)),
        _ids(queries.list_runs(project_id=P, before=later)),
        _ids(queries.list_runs(project_id=P, limit=1, before=later)),
    ) == (["run-exact", "run-early"], ["run-exact", "run-early"], ["run-half", "run-exact", "run-early"], ["run-half"])


def test_list_runs_pages_fractional_seconds_in_instant_order(tmp_path):
    queries = _seeded(tmp_path, _instants)
    in_order = ["run-half", "run-exact", "run-early", "run-null"]
    assert (_ids(queries.list_runs(project_id=P)), _page_through(queries, P, 1)) == (in_order, in_order)


def test_run_cursor_is_the_stored_started_at_id_and_project(tmp_path):
    def seed(connection):
        _insert_run(connection, "run-mine", project_id=P, started_at=T1)
        _insert_run(connection, "run-theirs", project_id=Q, started_at=None)

    queries = _seeded(tmp_path, seed)
    assert (queries.run_cursor("run-mine"), queries.run_cursor("run-theirs"), queries.run_cursor("no-such-run")) == (
        (RunCursor(started_at=T1, id="run-mine"), P),
        (RunCursor(started_at=None, id="run-theirs"), Q),
        None,
    )


def test_list_runs_takes_no_positional_argument(tmp_path):
    queries = _seeded(tmp_path, lambda connection: _insert_run(connection, "run-a", project_id=P, started_at=T1))
    with pytest.raises(TypeError):
        queries.list_runs(P, 5)
    assert queries.list_runs(project_id=P) == queries.list_runs(project_id=P, limit=None, before=None)


def test_a_summary_carries_the_runs_row_as_stored(tmp_path):
    queries = _seeded(
        tmp_path,
        lambda connection: _insert_run(
            connection, "run-a", project_id=P, started_at="2026-10-01T09:00:00.250000+00:00", status="escalated", milestone_id="m-1"
        ),
    )
    [summary] = queries.list_runs(project_id=P)
    assert (
        summary.workflow,
        summary.base_branch,
        summary.branch_prefix,
        summary.status,
        summary.started_at,
        summary.milestone_id,
        summary.lease,
    ) == ("milestone", "main", "m1/", "escalated", datetime(2026, 10, 1, 9, 0, 0, 250000, tzinfo=UTC), "m-1", None)


@pytest.mark.parametrize(
    "workflow, own, others, expected",
    [
        pytest.param("task", (("c-a", 2), ("c-b", 1)), (), "c-b", id="lowest-position"),
        pytest.param("task", (("c-z", 1), ("c-y", 1)), (), "c-y", id="lowest-card-at-one-position"),
        pytest.param("task", (), (), None, id="no-subtask"),
        pytest.param("milestone", (("c-a", 1),), (), None, id="not-a-task-run"),
        pytest.param("task", (), (("c-x", 1),), None, id="another-runs-subtask"),
    ],
)
def test_a_summarys_card_is_the_task_runs_first_subtask(tmp_path, workflow, own, others, expected):
    [summary] = _seeded(tmp_path, _task_run(workflow, own, others)).list_runs(project_id=P)
    assert summary.card_id == expected


@pytest.mark.parametrize(
    "config, outcome, expected",
    [
        pytest.param('{"story_id": "s-1"}', nullcontext(), ["s-1"], id="story-run"),
        pytest.param("{}", nullcontext(), [None], id="no-key"),
        pytest.param('{"story_id": null}', nullcontext(), [None], id="null"),
        pytest.param('{"story_id": 5}', pytest.raises(ValueError, match="validation error"), None, id="number"),
        pytest.param("not json", pytest.raises(sqlite3.OperationalError, match="malformed JSON"), None, id="not-json"),
    ],
)
def test_a_summarys_story_is_its_configs_story_id(tmp_path, config, outcome, expected):
    queries = _seeded(tmp_path, lambda connection: _insert_run(connection, "run-a", project_id=P, started_at=None, config=config))
    with outcome:
        assert [summary.story_id for summary in queries.list_runs(project_id=P)] == expected


def test_a_summary_reads_every_run_status_and_only_those(tmp_path):
    values = get_args(get_args(RunStatus)[0])

    def seed(connection):
        for value in values:
            _insert_run(connection, f"run-{value}", project_id=P, started_at=None, status=value)

    listed = _seeded(tmp_path / "every", seed).list_runs(project_id=P)
    bogus = _seeded(tmp_path / "bogus", lambda connection: _insert_run(connection, "run-a", project_id=P, started_at=None, status="bogus"))
    with pytest.raises(ValueError, match="validation error"):
        bogus.list_runs(project_id=P)
    assert (set(values), {summary.id: summary.status for summary in listed}) == (
        set(get_args(get_args(Status)[0])),
        {f"run-{value}": value for value in values},
    )


@pytest.mark.parametrize(
    "seed, expected",
    [
        pytest.param(
            _bare,
            RunProgress(stories=ProgressCount(done=0, total=0), subtasks=ProgressCount(done=0, total=0), current=None),
            id="no-tree-rows",
        ),
        pytest.param(
            _counted,
            RunProgress(stories=ProgressCount(done=1, total=3), subtasks=ProgressCount(done=2, total=4), current=None),
            id="only-done-counts-toward-done",
        ),
    ],
)
def test_progress_counts_done_of_total_at_each_level(tmp_path, seed, expected):
    [summary] = _seeded(tmp_path, seed).list_runs(project_id=P)
    assert summary.progress == expected


@pytest.mark.parametrize(
    "phases, expected",
    [
        pytest.param(
            (("s-1", "c-1", "spec", 1, "started", T1), ("s-1", "c-1", "plan", 2, "started", T2)),
            ProgressCurrent(card="c-1", phase="plan", attempt=None),
            id="started-last",
        ),
        pytest.param(
            (("s-1", "c-1", "spec", 1, "started", None), ("s-1", "c-2", "plan", 1, "started", T1)),
            ProgressCurrent(card="c-2", phase="plan", attempt=None),
            id="null-start-sorts-last",
        ),
        pytest.param(
            (("s-2", "c-1", "spec", 1, "started", T1), ("s-1", "c-2", "plan", 1, "started", T1)),
            ProgressCurrent(card="c-2", phase="plan", attempt=None),
            id="smaller-story-wins-a-tie",
        ),
        pytest.param(
            (("s-1", "c-2", "spec", 1, "started", T1), ("s-1", "c-1", "plan", 2, "started", T1)),
            ProgressCurrent(card="c-1", phase="plan", attempt=None),
            id="smaller-card-wins-a-tie-before-position",
        ),
        pytest.param(
            (("s-1", "c-1", "spec", 1, "started", T1), ("s-1", "c-1", "plan", 2, "started", T1)),
            ProgressCurrent(card="c-1", phase="spec", attempt=None),
            id="smaller-position-wins-a-tie",
        ),
        pytest.param(
            (("s-1", "c-1", "spec", 1, "started", T1), ("s-1", "c-1", "plan", 2, "done", T2)),
            ProgressCurrent(card="c-1", phase="spec", attempt=None),
            id="a-done-phase-is-never-current",
        ),
        pytest.param((("s-1", "c-1", "spec", 1, "done", T1),), None, id="no-started-phase"),
    ],
)
def test_progress_current_is_the_started_phase_that_started_last(tmp_path, phases, expected):
    [summary] = _seeded(tmp_path, _in_flight(phases)).list_runs(project_id=P)
    assert summary.progress.current == expected


@pytest.mark.parametrize(
    "attempts, expected",
    [
        pytest.param((("run-a", "spec", 1), ("run-a", "spec", 3)), 3, id="highest-n"),
        pytest.param((), None, id="no-attempt-row"),
        pytest.param((("run-a", "plan", 5), ("run-a", "spec", 1)), 1, id="another-phase"),
        pytest.param((("run-b", "spec", 7),), None, id="other-run"),
    ],
)
def test_progress_current_attempt_is_the_highest_n_or_none(tmp_path, attempts, expected):
    [summary] = _seeded(tmp_path, _in_flight(_SPEC_STARTED, attempts)).list_runs(project_id=P)
    assert summary.progress.current == ProgressCurrent(card="c-1", phase="spec", attempt=expected)


def test_latest_run_id_is_the_first_row_list_runs_lists(tmp_path):
    client = _client(tmp_path)
    queries = RunQueries(client)
    fresh = (queries.latest_run_id(project_id=P), queries.list_runs(project_id=ALL_PROJECTS))

    def seed(connection):
        _project(connection, "/empty")
        _insert_run(connection, "run-a", project_id=P, started_at=T1)
        _insert_run(connection, "run-b", project_id=P, started_at=T2)
        _insert_run(connection, "run-c", project_id=P, started_at=T2)
        _insert_run(connection, "run-n", project_id=P, started_at=None)
        _insert_run(connection, "run-q", project_id=Q, started_at=T3)

    _seed(client, seed)
    assert (
        fresh,
        queries.latest_run_id(project_id=P),
        queries.latest_run_id(project_id=ALL_PROJECTS),
        queries.latest_run_id(project_id=3),
    ) == ((None, []), "run-c", "run-q", None)


def test_no_query_writes_or_leaves_a_transaction_open(tmp_path):
    client = _client(tmp_path)
    _seed(client, _a_run_with_a_tree)
    queries = RunQueries(client)
    with client.connect() as connection:
        before = connection.total_changes
        inside = [(query(queries) is not None, connection.in_transaction) for query in _EVERY_QUERY]
        changed_inside = connection.total_changes - before
    outside = [query(queries) is not None for query in _EVERY_QUERY]
    with client.connect() as connection:
        after = (connection.total_changes - before, connection.in_transaction)
    with client.connect() as connection:
        _insert_run(connection, "run-uncommitted", project_id=P, started_at=None)
        joined = (
            queries.run_known("run-uncommitted"),
            queries.run_project_id("run-uncommitted"),
            connection.in_transaction,
        )
    assert (inside, changed_inside, outside, after, joined, queries.run_known("run-uncommitted")) == (
        [(True, False)] * len(_EVERY_QUERY),
        0,
        [True] * len(_EVERY_QUERY),
        (0, False),
        (True, P, True),
        False,
    )


def test_load_run_assembles_the_tree_in_position_order(tmp_path):
    dispatch = Dispatch(harness="claude", model="m", role="r", cwd=Path("/w"), prompt_path=Path("/p"), result_path=Path("/r"))
    started = datetime(2026, 10, 1, 9, 0, tzinfo=UTC)
    expected = Run(
        id="run-a",
        workflow="milestone",
        repo_dir=Path("/runs-repo"),
        base_branch="main",
        branch_prefix="m1/",
        status="started",
        started_at=started,
        config=RunConfig(),
        milestone_id="m-1",
        stories=[
            StoryRun(
                card_id="s-1",
                title="T",
                level=0,
                status="started",
                subtasks=[
                    SubtaskRun(
                        card_id="c-1",
                        branch="b",
                        base_branch="main",
                        status="started",
                        phases=[
                            PhaseRun(
                                name="spec",
                                kind="agent",
                                status="started",
                                started_at=started,
                                attempts=[
                                    Attempt(n=1, dispatch=dispatch, status="gate_failed"),
                                    Attempt(n=2, dispatch=dispatch, status="ok"),
                                ],
                            ),
                            PhaseRun(name="plan", kind="agent", status="pending"),
                        ],
                    )
                ],
            ),
            StoryRun(card_id="s-0", title="T", level=0, status="pending"),
        ],
    )
    assert _seeded(tmp_path, _a_run_with_a_tree).load_run("run-a") == expected


def test_load_run_is_none_for_an_unknown_run(tmp_path):
    fresh = RunQueries(_client(tmp_path / "fresh"))
    seeded = _seeded(tmp_path / "seeded", _a_run_with_a_tree)
    assert (fresh.load_run("run-a"), seeded.load_run("no-such-run")) == (None, None)


def test_load_run_reads_through_a_given_connection(tmp_path):
    expected = _seeded(tmp_path / "c", _a_run_with_a_tree).load_run("run-a")
    theirs = _client(tmp_path / "b")
    _seed(theirs, _a_run_with_a_tree)
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = RunQueries(_client(tmp_path / "a")).load_run("run-a", connection=given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert expected is not None
    assert (found, after, (tmp_path / "a").exists()) == (expected, (False, 1), False)


@pytest.mark.parametrize(
    "seed, outcome, expected",
    [
        pytest.param(_drifted(story_status="bogus"), pytest.raises(ValueError, match="validation error"), None, id="story-status"),
        pytest.param(_drifted(dispatch=_NO_MODEL), pytest.raises(ValueError, match="validation error"), None, id="dispatch-without-model"),
        pytest.param(_drifted(config='{"nope": 1}'), pytest.raises(ValueError, match="validation error"), None, id="config-unknown-key"),
        pytest.param(_drifted(run_status="cancelled"), nullcontext(), "canceled", id="legacy-cancelled"),
    ],
)
def test_load_run_refuses_a_drifted_projection(tmp_path, seed, outcome, expected):
    queries = _seeded(tmp_path, seed)
    with outcome:
        assert queries.load_run("run-a").status == expected


@pytest.mark.parametrize(
    "stored, run_id, expected",
    [
        pytest.param("done", "run-a", "done", id="done"),
        pytest.param("cancelled", "run-a", "canceled", id="legacy-cancelled"),
        pytest.param("bogus", "run-a", "bogus", id="unvalidated"),
        pytest.param("done", "no-such-run", None, id="unknown-run"),
    ],
)
def test_run_status_is_the_stored_status_with_the_legacy_spelling_read(tmp_path, stored, run_id, expected):
    queries = _seeded(tmp_path, lambda connection: _insert_run(connection, "run-a", project_id=P, started_at=None, status=stored))
    assert queries.run_status(run_id) == expected


@pytest.mark.parametrize(
    "config, run_id, outcome, expected",
    [
        pytest.param(
            '{"launcher": "bwrap", "story_id": "s-1"}',
            "run-a",
            nullcontext(),
            RunConfig(launcher="bwrap", story_id="s-1"),
            id="recorded",
        ),
        pytest.param("{}", "run-a", nullcontext(), RunConfig(), id="defaults"),
        pytest.param('{"nope": 1}', "run-a", pytest.raises(ValueError, match="validation error"), None, id="unknown-key"),
        pytest.param("{}", "no-such-run", nullcontext(), None, id="unknown-run"),
    ],
)
def test_run_config_is_the_validated_config_or_none(tmp_path, config, run_id, outcome, expected):
    queries = _seeded(tmp_path, lambda connection: _insert_run(connection, "run-a", project_id=P, started_at=None, config=config))
    with outcome:
        assert queries.run_config(run_id) == expected


@pytest.mark.parametrize("read, expected", [
    pytest.param(lambda queries, given: _ids(queries.list_runs(project_id=P, connection=given)), ["run-a"], id="list_runs"),
    pytest.param(lambda queries, given: queries.latest_run_id(project_id=Q, connection=given), "run-b", id="latest_run_id"),
    pytest.param(lambda queries, given: queries.run_project_id("run-b", connection=given), Q, id="run_project_id"),
])
def test_each_reader_reads_through_a_given_connection(tmp_path, read, expected):
    theirs = _client(tmp_path / "b")
    _seed(theirs, _a_run_with_a_tree)
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = read(RunQueries(_client(tmp_path / "a")), given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert (found, after, (tmp_path / "a").exists()) == (expected, (False, 1), False)


def test_run_cursor_reads_through_a_given_connection(tmp_path):
    theirs = _client(tmp_path / "b")
    _seed(theirs, _a_run_with_a_tree)
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = RunQueries(_client(tmp_path / "a")).run_cursor("run-b", connection=given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert (found, after, (tmp_path / "a").exists()) == ((RunCursor(started_at=T2, id="run-b"), Q), (False, 1), False)


@pytest.mark.parametrize("run_id, expected", [
    pytest.param("run-a", True, id="known-in-b"),
    pytest.param("no-such-run", False, id="in-neither"),
])
def test_run_known_reads_through_a_given_connection(tmp_path, run_id, expected):
    theirs = _client(tmp_path / "b")
    _seed(theirs, _a_run_with_a_tree)
    theirs.close()
    with closing(sqlite3.connect(tmp_path / "b" / "runs.db")) as given:
        given.row_factory = sqlite3.Row
        found = RunQueries(_client(tmp_path / "a")).run_known(run_id, connection=given)
        after = (given.in_transaction, given.execute("SELECT 1").fetchone()[0])
    assert (found, after, (tmp_path / "a").exists()) == (expected, (False, 1), False)
