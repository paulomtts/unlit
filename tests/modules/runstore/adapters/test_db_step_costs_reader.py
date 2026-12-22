import json
from contextlib import closing
from pathlib import Path

from unlit.infra.ids import RandomIds
from unlit.modules.runstore.adapters.db_step_costs_reader import NEWEST_STEP_COSTS, DbStepCostsReader
from unlit.modules.runstore.adapters.runs_database import RunsDatabase

TS = "2026-10-07T12:00:00Z"


def _database(root: Path) -> RunsDatabase:
    return RunsDatabase(root / "data" / "runs.db", RandomIds())


def _cost(wall: float, kind: str = "gate") -> str:
    return json.dumps({"class": kind, "wall_seconds": wall, "cpu_seconds": 0.5, "peak_rss_kb": 2048})


def _reader(root: Path, *events: tuple[str, str]) -> DbStepCostsReader:
    """A reader of `root`'s database holding `events`, each `(kind, payload text)`, in that order, under one run."""
    database = _database(root)
    with closing(database.open_db()) as connection:
        project_id = connection.execute("INSERT INTO projects (repo_dir, created_at) VALUES ('/repo', ?)", (TS,)).lastrowid
        for run_seq, (kind, payload) in enumerate(events, start=1):
            connection.execute(
                "INSERT INTO events (project_id, run_id, run_seq, ts, kind, payload, source) VALUES (?, 'run-1', ?, ?, ?, ?, 'live')",
                (project_id, run_seq, TS, kind, payload),
            )
        connection.commit()
    return DbStepCostsReader(database=database)


def test_the_newest_come_first_up_to_the_limit(tmp_path: Path) -> None:
    reader = _reader(tmp_path, *[("step_cost", _cost(wall)) for wall in (1.0, 2.0, 3.0, 4.0, 5.0)])
    assert reader.newest("gate", 3) == [json.loads(_cost(wall)) for wall in (5.0, 4.0, 3.0)]


def test_only_step_costs_of_the_class_are_read(tmp_path: Path) -> None:
    reader = _reader(
        tmp_path,
        ("warning", _cost(1.0)),
        ("governor_limit", _cost(2.0)),
        ("step_cost", _cost(3.0, kind="agent")),
        ("step_cost", _cost(4.0)),
    )
    assert reader.newest("gate", 50) == [json.loads(_cost(4.0))]


def test_a_payload_that_is_not_a_json_object_is_not_read(tmp_path: Path) -> None:
    reader = _reader(tmp_path, ("step_cost", "not json"), ("step_cost", "[1]"), ("step_cost", "3"), ("step_cost", _cost(1.0)))
    assert reader.newest("gate", 50) == [json.loads(_cost(1.0))]


def test_no_file_reads_none_and_makes_none(tmp_path: Path) -> None:
    found = DbStepCostsReader(database=_database(tmp_path)).newest("gate", 50)
    assert (found, (tmp_path / "data").exists()) == ([], False)


def test_the_read_uses_the_kind_index(tmp_path: Path) -> None:
    with closing(_database(tmp_path).open_db()) as connection:
        plan = [row["detail"] for row in connection.execute(f"EXPLAIN QUERY PLAN {NEWEST_STEP_COSTS}", {"kind": "gate", "limit": 50})]
    assert plan == ["SEARCH events USING INDEX events_kind_seq (kind=?)"]
