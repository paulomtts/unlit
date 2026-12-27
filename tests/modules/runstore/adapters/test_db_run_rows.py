import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from unlit.infra.files import LocalFiles
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION
from unlit.modules.runstore.domain.run_config import HarnessAssignment, RunConfig
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun

RUN_A, RUN_B = "run-2026-10-07-01", "run-2026-10-07-02"

NOW = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)

LATER = datetime(2026, 10, 7, 12, 5, tzinfo=UTC)

DISPATCH = Dispatch(
    harness="claude",
    model="sonnet",
    role="coder",
    cwd=Path("/repo"),
    prompt_path=Path("/runs/a/prompt.txt"),
    result_path=Path("/runs/a/result.json"),
)

CONFIG = RunConfig(max_concurrent_stories=2, harness_map={"coder": HarnessAssignment(harness="claude", model="sonnet")})


def _client(tmp_path: Path) -> SqliteClient:
    return SqliteClient(tmp_path / "data" / "runs.db", (Migration(SCHEMA_VERSION, SCHEMA),))


def _project(client: SqliteClient, repo: Path) -> int:
    repo.mkdir(parents=True, exist_ok=True)
    with client.connect() as connection:
        project_id = DbProjects(client, LocalFiles()).register(repo, NOW)
        connection.commit()
    return project_id


def _write(client: SqliteClient, write: Callable[[DbRunRows], None]) -> None:
    with client.connect() as connection:
        write(DbRunRows(client))
        connection.commit()


def _rows(client: SqliteClient, table: str) -> list[dict[str, Any]]:
    with client.connect() as connection:
        return [dict(row) for row in connection.execute(f"SELECT * FROM {table} ORDER BY rowid")]


def _run(run_id: str = RUN_A, status: str = "started") -> Run:
    return Run(
        id=run_id,
        workflow="milestone",
        repo_dir=Path("/repo"),
        base_branch="main",
        branch_prefix="m1/",
        status=status,
        started_at=NOW,
        config=CONFIG,
        milestone_id="m1",
    )


def _story(card_id: str = "story-a", status: str = "started") -> StoryRun:
    return StoryRun(card_id=card_id, title="Fundações — ü", level=0, status=status, tip_branch="m1/tip")


def _subtask(card_id: str = "card-a", status: str = "started", worktree_path: Path | None = Path("/wt/card-a")) -> SubtaskRun:
    return SubtaskRun(card_id=card_id, branch=f"m1/task-{card_id}", base_branch="main", status=status, worktree_path=worktree_path)


def _phase(name: str = "implement", status: str = "started") -> PhaseRun:
    return PhaseRun(name=name, kind="agent", status=status, started_at=NOW, ended_at=LATER, detail="retry 1")


def _attempt(n: int = 1, status: str = "ok", paths: bool = True) -> Attempt:
    folder = Path(f"/runs/a/implement.{n}")
    return Attempt(
        n=n,
        dispatch=DISPATCH,
        status=status,
        exit_code=0,
        duration=4.5,
        prompt_path=folder / "prompt.txt" if paths else None,
        result_path=folder / "result.json" if paths else None,
        stdout_path=folder / "stdout.log" if paths else None,
    )


_ROWS = [
    pytest.param(
        lambda rows, project_id: rows.write_run(project_id=project_id, run_id=RUN_A, run=_run()),
        "runs",
        lambda project_id: {
            "project_id": project_id,
            "id": RUN_A,
            "workflow": "milestone",
            "repo_dir": "/repo",
            "base_branch": "main",
            "branch_prefix": "m1/",
            "status": "started",
            "started_at": "2026-10-07T12:00:00+00:00",
            "config": json.dumps(CONFIG.model_dump(mode="json"), sort_keys=True),
            "milestone_id": "m1",
        },
        id="run",
    ),
    pytest.param(
        lambda rows, project_id: rows.write_story(project_id=project_id, run_id=RUN_A, story=_story()),
        "stories",
        lambda project_id: {
            "project_id": project_id,
            "run_id": RUN_A,
            "card_id": "story-a",
            "title": "Fundações — ü",
            "level": 0,
            "status": "started",
            "tip_branch": "m1/tip",
            "position": 0,
        },
        id="story",
    ),
    pytest.param(
        lambda rows, project_id: rows.write_subtask(project_id=project_id, run_id=RUN_A, story_id="story-a", subtask=_subtask()),
        "subtasks",
        lambda project_id: {
            "project_id": project_id,
            "run_id": RUN_A,
            "story_id": "story-a",
            "card_id": "card-a",
            "branch": "m1/task-card-a",
            "base_branch": "main",
            "status": "started",
            "worktree_path": "/wt/card-a",
            "position": 0,
        },
        id="subtask",
    ),
    pytest.param(
        lambda rows, project_id: rows.write_phase(
            project_id=project_id, run_id=RUN_A, story_id="story-a", card_id="card-a", phase=_phase()
        ),
        "phases",
        lambda project_id: {
            "project_id": project_id,
            "run_id": RUN_A,
            "story_id": "story-a",
            "card_id": "card-a",
            "name": "implement",
            "kind": "agent",
            "status": "started",
            "started_at": "2026-10-07T12:00:00+00:00",
            "ended_at": "2026-10-07T12:05:00+00:00",
            "position": 0,
            "detail": "retry 1",
        },
        id="phase",
    ),
    pytest.param(
        lambda rows, project_id: rows.write_attempt(
            project_id=project_id, run_id=RUN_A, story_id="story-a", card_id="card-a", phase_name="implement", attempt=_attempt()
        ),
        "attempts",
        lambda project_id: {
            "project_id": project_id,
            "run_id": RUN_A,
            "story_id": "story-a",
            "card_id": "card-a",
            "phase": "implement",
            "n": 1,
            "status": "ok",
            "exit_code": 0,
            "duration": 4.5,
            "prompt_path": "/runs/a/implement.1/prompt.txt",
            "result_path": "/runs/a/implement.1/result.json",
            "stdout_path": "/runs/a/implement.1/stdout.log",
            "dispatch": json.dumps(DISPATCH.model_dump(mode="json"), sort_keys=True),
        },
        id="attempt",
    ),
]


@pytest.mark.parametrize("write, table, expected", _ROWS)
def test_each_row_is_written_with_its_columns(tmp_path, write, table, expected):
    client = _client(tmp_path)
    project_id = _project(client, tmp_path / "repo")

    _write(client, lambda rows: write(rows, project_id))

    assert _rows(client, table) == [expected(project_id)]


@pytest.mark.parametrize("write, table, columns", [
    pytest.param(
        lambda rows, project_id: rows.write_subtask(
            project_id=project_id, run_id=RUN_A, story_id="story-a", subtask=_subtask(worktree_path=None)
        ),
        "subtasks",
        ("worktree_path",),
        id="worktree-path",
    ),
    pytest.param(
        lambda rows, project_id: rows.write_attempt(
            project_id=project_id,
            run_id=RUN_A,
            story_id="story-a",
            card_id="card-a",
            phase_name="implement",
            attempt=_attempt(paths=False),
        ),
        "attempts",
        ("prompt_path", "result_path", "stdout_path"),
        id="attempt-paths",
    ),
])
def test_a_path_that_is_none_is_stored_as_null(tmp_path, write, table, columns):
    client = _client(tmp_path)
    project_id = _project(client, tmp_path / "repo")

    _write(client, lambda rows: write(rows, project_id))

    (row,) = _rows(client, table)
    assert [row[column] for column in columns] == [None] * len(columns)


def _story_node(rows: DbRunRows, project_id: int, key: int, again: bool) -> None:
    rows.write_story(project_id=project_id, run_id=RUN_A, story=_story(f"story-{key}", "done" if again else "started"))


def _subtask_node(rows: DbRunRows, project_id: int, key: int, again: bool) -> None:
    rows.write_subtask(
        project_id=project_id, run_id=RUN_A, story_id="story-a", subtask=_subtask(f"card-{key}", "done" if again else "started")
    )


def _phase_node(rows: DbRunRows, project_id: int, key: int, again: bool) -> None:
    rows.write_phase(
        project_id=project_id,
        run_id=RUN_A,
        story_id="story-a",
        card_id="card-a",
        phase=_phase(f"phase-{key}", "done" if again else "started"),
    )


def _run_node(rows: DbRunRows, project_id: int, key: int, again: bool) -> None:
    run_id = (RUN_A, RUN_B)[key - 1]
    rows.write_run(project_id=project_id, run_id=run_id, run=_run(run_id, "done" if again else "started"))


def _attempt_node(rows: DbRunRows, project_id: int, key: int, again: bool) -> None:
    rows.write_attempt(
        project_id=project_id,
        run_id=RUN_A,
        story_id="story-a",
        card_id="card-a",
        phase_name="implement",
        attempt=_attempt(key, "ok" if again else "started"),
    )


@pytest.mark.parametrize("write, table, updated, positions", [
    pytest.param(_story_node, "stories", "done", [0, 1], id="story"),
    pytest.param(_subtask_node, "subtasks", "done", [0, 1], id="subtask"),
    pytest.param(_phase_node, "phases", "done", [0, 1], id="phase"),
    pytest.param(_run_node, "runs", "done", [None, None], id="run"),
    pytest.param(_attempt_node, "attempts", "ok", [None, None], id="attempt"),
])
def test_writing_a_row_again_updates_it_and_keeps_its_position(tmp_path, write, table, updated, positions):
    client = _client(tmp_path)
    first, other = _project(client, tmp_path / "repo"), _project(client, tmp_path / "other-repo")

    _write(client, lambda rows: write(rows, first, 1, False))
    _write(client, lambda rows: write(rows, first, 2, False))
    _write(client, lambda rows: write(rows, other, 1, True))

    found = _rows(client, table)
    assert [(row["status"], row["project_id"]) for row in found] == [(updated, first), ("started", first)]
    assert [row.get("position") for row in found] == positions


def _story_in(rows: DbRunRows, project_id: int, parent: str, key: str) -> None:
    rows.write_story(project_id=project_id, run_id=parent, story=_story(key))


def _subtask_in(rows: DbRunRows, project_id: int, parent: str, key: str) -> None:
    rows.write_subtask(project_id=project_id, run_id=RUN_A, story_id=parent, subtask=_subtask(key))


def _phase_in(rows: DbRunRows, project_id: int, parent: str, key: str) -> None:
    rows.write_phase(project_id=project_id, run_id=RUN_A, story_id="story-a", card_id=parent, phase=_phase(key))


@pytest.mark.parametrize("write, table, parents", [
    pytest.param(_story_in, "stories", (RUN_A, RUN_B), id="stories-per-run"),
    pytest.param(_subtask_in, "subtasks", ("story-a", "story-b"), id="subtasks-per-story"),
    pytest.param(_phase_in, "phases", ("card-a", "card-b"), id="phases-per-card"),
])
def test_position_counts_only_the_rows_siblings(tmp_path, write, table, parents):
    client = _client(tmp_path)
    project_id = _project(client, tmp_path / "repo")

    _write(client, lambda rows: write(rows, project_id, parents[0], "n-1"))
    _write(client, lambda rows: write(rows, project_id, parents[0], "n-2"))
    _write(client, lambda rows: write(rows, project_id, parents[1], "n-3"))

    assert [row["position"] for row in _rows(client, table)] == [0, 1, 0]


def test_a_row_joins_the_callers_transaction(tmp_path):
    client = _client(tmp_path)
    project_id = _project(client, tmp_path / "repo")

    with client.connect() as connection:
        DbRunRows(client).write_story(project_id=project_id, run_id=RUN_A, story=_story())
        inside = connection.execute("SELECT COUNT(*) FROM stories").fetchone()[0]
        connection.rollback()

    assert inside == 1
    assert _rows(client, "stories") == []


_TREE_TABLES = ("runs", "stories", "subtasks", "phases", "attempts")

_KEPT_TABLES = ("checkpoints", "checkpoint_floors", "run_controls", "run_leases", "run_claims", "board_comments", "events")


def _tree_rows(rows: DbRunRows, project_id: int, run_id: str) -> None:
    rows.write_run(project_id=project_id, run_id=run_id, run=_run(run_id))
    rows.write_story(project_id=project_id, run_id=run_id, story=_story())
    rows.write_subtask(project_id=project_id, run_id=run_id, story_id="story-a", subtask=_subtask())
    rows.write_phase(project_id=project_id, run_id=run_id, story_id="story-a", card_id="card-a", phase=_phase())
    rows.write_attempt(
        project_id=project_id, run_id=run_id, story_id="story-a", card_id="card-a", phase_name="implement", attempt=_attempt()
    )


def _kept_rows(client: SqliteClient, project_id: int) -> None:
    ts = "2026-10-07T12:00:00+00:00"
    with client.connect() as connection:
        connection.execute(
            "INSERT INTO checkpoints (project_id, run_id, card_id, seq, workflow, digest, reason, agent, saved_at)"
            " VALUES (?, ?, 'card-a', 0, 'task', 'sha256:a', 'turn', '{}', ?)",
            (project_id, RUN_A, ts),
        )
        connection.execute(
            "INSERT INTO checkpoint_floors (project_id, run_id, card_id, seq, phase, loop, source_run, floor)"
            " VALUES (?, ?, 'card-a', 0, 'implement', 1, ?, 0)",
            (project_id, RUN_A, RUN_B),
        )
        connection.execute(
            "INSERT INTO run_controls (project_id, run_id, seq, lease, command, requested_at) VALUES (?, ?, 0, 't1', 'pause', ?)",
            (project_id, RUN_A, ts),
        )
        connection.execute(
            "INSERT INTO run_leases (project_id, run_id, token, pid, host, acquired_at, heartbeat_at, accepting)"
            " VALUES (?, ?, 't1', 1, 'h', ?, ?, 1)",
            (project_id, RUN_A, ts, ts),
        )
        connection.execute(
            "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at) VALUES (?, 'k', ?, 't1', ?)",
            (project_id, RUN_A, ts),
        )
        connection.execute(
            "INSERT INTO board_comments (project_id, run_id, card_id, key, body, state, created_at)"
            " VALUES (?, ?, 'card-a', 'k1', 'body', 'pending', ?)",
            (project_id, RUN_A, ts),
        )
        connection.execute(
            "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source) VALUES (?, ?, 1, ?, 'run_upsert', '{}', 'live')",
            (project_id, RUN_A, ts),
        )
        connection.commit()


def _snapshot(client: SqliteClient) -> dict[str, list[dict[str, Any]]]:
    return {table: _rows(client, table) for table in (*_TREE_TABLES, *_KEPT_TABLES)}


def _of_run(row: dict[str, Any]) -> str:
    return row["id"] if "id" in row else row["run_id"]


def test_delete_run_deletes_only_that_runs_tree_rows(tmp_path):
    client = _client(tmp_path)
    project_id = _project(client, tmp_path / "repo")

    def seed(rows: DbRunRows) -> None:
        _tree_rows(rows, project_id, RUN_A)
        _tree_rows(rows, project_id, RUN_B)

    _write(client, seed)
    _kept_rows(client, project_id)
    before = _snapshot(client)

    _write(client, lambda rows: rows.delete_run(RUN_A))
    after = _snapshot(client)
    _write(client, lambda rows: rows.delete_run(RUN_A))
    again = _snapshot(client)

    assert {table: after[table] for table in _TREE_TABLES} == {
        table: [row for row in before[table] if _of_run(row) == RUN_B] for table in _TREE_TABLES
    }
    assert all(len(after[table]) == 1 for table in _TREE_TABLES)
    assert {table: after[table] for table in _KEPT_TABLES} == {table: before[table] for table in _KEPT_TABLES}
    assert all(before[table] for table in _KEPT_TABLES)
    assert again == after


def test_delete_run_outside_a_committed_block_is_rolled_back(tmp_path):
    client = _client(tmp_path)
    project_id = _project(client, tmp_path / "repo")
    _write(client, lambda rows: _tree_rows(rows, project_id, RUN_A))
    before = _snapshot(client)

    DbRunRows(client).delete_run(RUN_A)

    assert _snapshot(client) == before
    assert all(len(before[table]) == 1 for table in _TREE_TABLES)
