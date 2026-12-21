"""The real program over the edge fakes, with the starting state of a runstore test written through the real runstore
controller."""
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from tests.fakes.edges import DATA, HERE, NOW, REPO, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_polls import FakePolls
from tests.fakes.fake_processes import FakeProcesses
from unlit.bootstrap.app import App
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import (
    CheckpointEntry,
    HoldRun,
    PhaseEntry,
    RecordAttempt,
    Recorded,
    RecordPhase,
    RecordRun,
    RecordStory,
    RecordSubtaskRow,
    ReleaseRun,
    RunHeld,
    SaveCheckpoint,
)
from unlit.modules.runstore.domain.errors import StoreSchemaError

UNLIT: Path = DATA / "unlit"
"""The data folder `wired` builds the program over; `wired` does not make it."""

RUNS_DB: Path = UNLIT / "runs.db"
"""The run database of the wired program."""

NEWER_VERSION = 1000
"""The schema version `newer_store` writes, above every version this build knows."""

NEWER_REFUSAL: str = str(StoreSchemaError(RUNS_DB, NEWER_VERSION, 1))
"""The message the real store refuses a `newer_store` with."""


@dataclass(frozen=True)
class RecordedRunSeed:
    """One run `wired` records before the test starts: its row (with `config` when given), its stories, each subtask
    under its story's `card_id`, each phase and each attempt under its story's and card's ids, and each checkpoint
    under its card's id, all in `repository`. A phase is `(story id, card id, phase)`; an attempt is `(story id, card
    id, phase name, attempt)`, the attempt as `Attempt.model_dump(mode="json")` gives it."""

    id: str
    repository: Path = REPO
    status: str = "started"
    stories: tuple[Mapping[str, object], ...] = ()
    subtasks: tuple[tuple[str, Mapping[str, object]], ...] = ()
    checkpoints: tuple[tuple[str, CheckpointEntry], ...] = ()
    config: Mapping[str, object] | None = None
    phases: tuple[tuple[str, str, PhaseEntry], ...] = ()
    attempts: tuple[tuple[str, str, str, Mapping[str, object]], ...] = ()

    def run_row(self) -> dict[str, object]:
        """The run's row as `RecordRun` takes it: `id`, `workflow` `task`, `repo_dir`, `base_branch` `main`,
        `branch_prefix` `t` and `status`, and `config` as a dict when the seed sets one."""
        row: dict[str, object] = {
            "id": self.id,
            "workflow": "task",
            "repo_dir": str(self.repository),
            "base_branch": "main",
            "branch_prefix": "t",
            "status": self.status,
        }
        if self.config is not None:
            row["config"] = dict(self.config)
        return row


@dataclass(frozen=True)
class Wired:
    """The wired program, its runstore controller, and the edge fakes it runs over."""

    runstore: RunstoreController
    app: App
    fakes: FakeEdges


def _recorded(seed: RecordedRunSeed, result: object) -> None:
    if not isinstance(result, Recorded):
        raise AssertionError(f"seed {seed.id!r} was not recorded: {result!r}")


def _record(app: App, seed: RecordedRunSeed) -> None:
    story_ids = {story["card_id"] for story in seed.stories}
    strays = [story_id for story_id, _ in seed.subtasks if story_id not in story_ids]
    if strays:
        raise AssertionError(f"seed {seed.id!r} has subtasks under stories it does not have: {strays!r}")
    cards = {(story_id, subtask["card_id"]) for story_id, subtask in seed.subtasks}
    orphans = [(story_id, card_id) for story_id, card_id, *_ in (*seed.phases, *seed.attempts) if (story_id, card_id) not in cards]
    if orphans:
        raise AssertionError(f"seed {seed.id!r} has phases or attempts under cards it does not have: {orphans!r}")
    seed.repository.mkdir(parents=True, exist_ok=True)
    held = app.runstore.hold_run(HoldRun(seed.repository, seed.id))
    if not isinstance(held, RunHeld):
        raise AssertionError(f"seed {seed.id!r} was not held: {held!r}")
    try:
        _recorded(seed, app.runstore.record_run(RecordRun(seed.run_row())))
        for story in seed.stories:
            _recorded(seed, app.runstore.record_story(RecordStory(story)))
        for story_id, subtask in seed.subtasks:
            _recorded(seed, app.runstore.record_subtask_row(RecordSubtaskRow(story_id, subtask)))
        for story_id, card_id, phase in seed.phases:
            _recorded(seed, app.runstore.record_phase(RecordPhase(story_id, card_id, phase)))
        for story_id, card_id, phase_name, attempt in seed.attempts:
            _recorded(seed, app.runstore.record_attempt(RecordAttempt(story_id, card_id, phase_name, attempt)))
        for card_id, entry in seed.checkpoints:
            _recorded(seed, app.runstore.save_checkpoint(SaveCheckpoint(card_id, entry)))
    finally:
        app.runstore.release_run(ReleaseRun(held.token))


def wired(
    runs: Sequence[RecordedRunSeed] = (),
    now: datetime = NOW,
    alive: Mapping[int, bool] | None = None,
    host: str = HERE,
    logs_polls: FakePolls | None = None,
    watch_polls: FakePolls | None = None,
    logs: Mapping[Path, bytes] | None = None,
) -> Wired:
    """The program as `wired_app` wires it over new edge fakes whose clock reads `now`, with `REPO` made, each `logs`
    entry's bytes written at its path, and each of `runs` recorded through the real runstore controller.

    `FakeProcesses(host, alive)` replaces the default processes when `alive` is given or `host` is not `HERE`;
    `logs_polls` and `watch_polls` replace their defaults when given. A seed the store does not record raises
    `AssertionError` naming the seed, a seed with a subtask under a story it does not have, or a phase or an attempt
    under a card it does not have, included; a row the run models refuse raises their `ValidationError`."""
    given: dict[str, Any] = {}
    if alive is not None or host != HERE:
        given["processes"] = FakeProcesses(host, alive)
    if logs_polls is not None:
        given["logs_polls"] = logs_polls
    if watch_polls is not None:
        given["watch_polls"] = watch_polls
    fakes = fake_edges(now=now, **given)
    app = wired_app(fakes)
    REPO.mkdir(parents=True, exist_ok=True)
    for path, data in (logs or {}).items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    for seed in runs:
        _record(app, seed)
    return Wired(app.runstore, app, fakes)


def controller(**given: Any) -> RunstoreController:
    """The runstore controller of `wired(**given)`."""
    return wired(**given).runstore


def newer_store() -> None:
    """Make `UNLIT` and mark `RUNS_DB` as written by a newer `unlit` (`PRAGMA user_version` `NEWER_VERSION`), so the
    real store refuses every later read with `StoreSchemaError` and `NEWER_REFUSAL`, whether the program was wired
    before or after."""
    UNLIT.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(RUNS_DB)
    try:
        connection.execute(f"PRAGMA user_version = {NEWER_VERSION}")
        connection.commit()
    finally:
        connection.close()


def bad_event(run_id: str, *, kind: str = "run_upsert", payload: str = "{}") -> None:
    """Append to `RUNS_DB`'s `events` one row of the recorded run `run_id` that the journal itself never writes, for a
    reader to refuse: the given `kind` and raw `payload` text, under the run's project, one `run_seq` above the run's
    highest, `ts` `2026-01-01T00:00:00Z`, `schema` 1, `source` `live`. A `run_id` with no `runs` row raises
    `LookupError`, nothing written."""
    connection = sqlite3.connect(RUNS_DB)
    try:
        found = connection.execute("SELECT project_id FROM runs WHERE id = ?", (run_id,)).fetchone()
        if found is None:
            raise LookupError(f"run {run_id!r} has no runs row")
        connection.execute(
            "INSERT INTO events (project_id, run_id, run_seq, ts, kind, schema, payload, source)"
            " SELECT ?, ?, COALESCE(MAX(run_seq), 0) + 1, ?, ?, 1, ?, 'live' FROM events WHERE run_id = ?",
            (found[0], run_id, "2026-01-01T00:00:00Z", kind, payload, run_id),
        )
        connection.commit()
    finally:
        connection.close()


def rewrite_run(run_id: str, **columns: object) -> None:
    """Set each of `columns` of `RUNS_DB`'s `runs` row `run_id` to its value, foreign keys off, writing no event, for a
    row the controller never writes. A `run_id` with no `runs` row raises `LookupError`, nothing written."""
    connection = sqlite3.connect(RUNS_DB)
    try:
        connection.execute("PRAGMA foreign_keys = OFF")
        if connection.execute("SELECT 1 FROM runs WHERE id = ?", (run_id,)).fetchone() is None:
            raise LookupError(f"run {run_id!r} has no runs row")
        assignments = ", ".join(f"{column} = ?" for column in columns)
        connection.execute(f"UPDATE runs SET {assignments} WHERE id = ?", (*columns.values(), run_id))
        connection.commit()
    finally:
        connection.close()


def drop_rows(table: str, **where: object) -> None:
    """Delete every row of `RUNS_DB`'s `table` whose columns equal all of `where`, foreign keys off, writing no event,
    for a row the journal never removes. A `where` that matches no row raises `LookupError`, nothing deleted."""
    condition = " AND ".join(f"{column} = ?" for column in where)
    connection = sqlite3.connect(RUNS_DB)
    try:
        connection.execute("PRAGMA foreign_keys = OFF")
        if connection.execute(f"SELECT 1 FROM {table} WHERE {condition}", tuple(where.values())).fetchone() is None:
            raise LookupError(f"no {table} row has {where!r}")
        connection.execute(f"DELETE FROM {table} WHERE {condition}", tuple(where.values()))
        connection.commit()
    finally:
        connection.close()
