import json
import sqlite3
from contextlib import AbstractContextManager, nullcontext
from datetime import UTC, datetime
from typing import Literal

from unlit.infra.sql.client import SqliteClient
from unlit.kernel.logic.canceled import canonical_status
from unlit.modules.runstore.domain.run_config import RunConfig
from unlit.modules.runstore.domain.run_cursor import AllProjects, RunCursor
from unlit.modules.runstore.domain.run_summary import ProgressCount, ProgressCurrent, RunProgress, RunProject, RunSummary
from unlit.modules.runstore.domain.run_tree import Attempt, PhaseRun, Run, StoryRun, SubtaskRun

_CURRENT_PHASE_SQL = """
SELECT phases.card_id AS card,
       phases.name    AS phase,
       (SELECT MAX(attempts.n) FROM attempts
         WHERE attempts.run_id   = phases.run_id
           AND attempts.story_id = phases.story_id
           AND attempts.card_id  = phases.card_id
           AND attempts.phase    = phases.name) AS attempt
  FROM phases
 WHERE phases.run_id = ? AND phases.status = 'started'
 ORDER BY phases.started_at DESC, phases.story_id, phases.card_id, phases.position
 LIMIT 1
"""
"""The run's in-flight phase: the `started` one that started last (a NULL `started_at` sorts last under `DESC`), ties
broken by story, card, then position, with the highest attempt number of that phase, or NULL before its first attempt
row."""


class RunQueries:
    """Read-only queries over the run database's projection: each run's summary with its progress, one run's listing
    cursor and single fields, and one run's assembled tree.

    Every method works on the calling thread's connection, so inside a caller's `connect()` block it joins that block and
    sees what the block sees; a caller lists runs and loads one over one connection by opening one block. No method
    writes, commits, rolls back or begins a transaction. SQLite errors propagate unchanged. `list_runs`,
    `latest_run_id`, `run_project_id`, `run_known`, `run_cursor` and `load_run` given `connection` run their queries on
    that connection instead: the client's connection is not opened, and the given one is neither committed, rolled back
    nor closed.
    """

    def __init__(self, store: SqliteClient) -> None:
        self._store = store

    def list_runs(
        self,
        *,
        project_id: int | None | AllProjects,
        limit: int | None = None,
        before: RunCursor | datetime | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> list[RunSummary]:
        """The runs of project `project_id`, newest first, each as a `RunSummary`.

        An `int` lists only the rows whose `runs.project_id` is that id; `None` (a repository with no `projects` row)
        lists nothing; `ALL_PROJECTS` lists every project's runs in one order, not grouped by project.

        The order is `started_at DESC, id DESC`, compared as stored text: a NULL `started_at` sorts last, and within one
        `started_at` the larger id comes first. `limit` keeps at most that many rows (`None`: all); the caller checks it
        is at least 1. `before` starts the page later in that order:

        - a `RunCursor` keeps the rows strictly after the cursor run. With a dated cursor that is every earlier
          `started_at`, the same `started_at` with a smaller id, and every NULL `started_at`; with a NULL one, the NULL
          `started_at` rows with a smaller id. Paging by the last id of each page never skips or repeats a run.
        - a `datetime` keeps the rows whose `started_at` is a strictly earlier instant; NULL `started_at` rows are
          dropped. A naive value is taken as UTC, an aware one converted to UTC, and the result compared as `isoformat()`
          text, which is the instant order because every stored `started_at` shares one UTC format (`'+'` sorts below
          `'.'`, so a whole second precedes its fractions).

        `limit` and `before` apply in SQL, so `progress` is counted only for the rows returned. Each row is validated:
        the legacy status `cancelled` reads `canceled` and a status outside the seven raises `ValidationError`.
        `card_id` is the card of a `task` run's subtask row with the lowest `position`, then the lowest card id, and
        `None` for any other workflow or with no subtask row. `story_id` is the `config` JSON's `story_id`, `None` when
        the key is absent or null; a `config` that is not JSON raises `sqlite3.OperationalError`, and a `story_id` that
        is neither a string nor null raises `ValidationError`. `lease` is always `None`. `progress` is always filled:
        `done` of `total` stories and subtasks of the run, where only status `done` counts toward `done`, and `current`
        the run's `started` phase that started last (`None` when no phase is `started`); a run with no tree rows is 0 of
        0 with no `current`. `project` is the run's `projects` row, `None` when `runs.project_id` names none, and such a
        run is still listed.
        """
        if project_id is None:
            return []
        where: list[str] = []
        params: list[object] = []
        if not isinstance(project_id, AllProjects):
            where.append("runs.project_id = ?")
            params.append(project_id)
        if isinstance(before, RunCursor):
            if before.started_at is None:
                where.append("(runs.started_at IS NULL AND runs.id < ?)")
                params.append(before.id)
            else:
                where.append("(runs.started_at < ? OR (runs.started_at = ? AND runs.id < ?) OR runs.started_at IS NULL)")
                params.extend([before.started_at, before.started_at, before.id])
        elif isinstance(before, datetime):
            instant = before.replace(tzinfo=UTC) if before.tzinfo is None else before.astimezone(UTC)
            where.append("runs.started_at < ?")
            params.append(instant.isoformat())
        sql = (
            "SELECT runs.id, runs.workflow, runs.repo_dir, runs.base_branch, runs.branch_prefix, runs.status,"
            " runs.started_at, runs.milestone_id, runs.config -> '$.story_id' AS story_id,"
            " CASE WHEN runs.workflow = 'task' THEN ("
            "   SELECT subtasks.card_id FROM subtasks WHERE subtasks.run_id = runs.id"
            "    ORDER BY subtasks.position, subtasks.card_id LIMIT 1"
            " ) END AS card_id,"
            " projects.id AS project_key, projects.repo_dir AS project_repo_dir"
            " FROM runs LEFT JOIN projects ON projects.id = runs.project_id"
        )
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY runs.started_at DESC, runs.id DESC"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        with self._reading(connection) as reading:
            rows = reading.execute(sql, params).fetchall()
            return [_summary(reading, row) for row in rows]

    def latest_run_id(self, *, project_id: int | None, connection: sqlite3.Connection | None = None) -> str | None:
        """The id of the first run `list_runs(project_id=project_id)` lists, or `None` when it lists none.

        Scoped exactly as `list_runs`: `None` gives `None`, and a newer run of another project is never returned. Only
        that first row is read, however many runs there are. On `connection` when given.
        """
        summaries = self.list_runs(project_id=project_id, limit=1, connection=connection)
        return summaries[0].id if summaries else None

    def run_project_id(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> int | None:
        """`runs.project_id` of `run_id`, or `None` when the run has no `runs` row. On `connection` when given."""
        with self._reading(connection) as reading:
            row = reading.execute("SELECT project_id FROM runs WHERE id = ?", (run_id,)).fetchone()
        return None if row is None else row["project_id"]

    def run_known(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> bool:
        """Whether `run_id` has an `events` row, of any kind and any project, or a `runs` row.

        Lease and claim events can precede the run's `runs` row, and a `runs` row can exist without events: either makes
        the run known. The one definition of a run looked up by id alone. On `connection` when given.
        """
        with self._reading(connection) as reading:
            row = reading.execute(
                "SELECT EXISTS (SELECT 1 FROM events WHERE run_id = ?) OR EXISTS (SELECT 1 FROM runs WHERE id = ?)",
                (run_id, run_id),
            ).fetchone()
        return bool(row[0])

    def run_cursor(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> tuple[RunCursor, int] | None:
        """`run_id` as a `list_runs` `before` cursor, with its `runs.project_id`, or `None` when the run has no `runs` row.

        The cursor holds the stored `started_at` text, so the keyset compares exactly the value the listing sorted. The
        project id lets a caller scoped to one repository refuse a run of another project. On `connection` when given.
        """
        with self._reading(connection) as reading:
            row = reading.execute("SELECT started_at, id, project_id FROM runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            return None
        return RunCursor(started_at=row["started_at"], id=row["id"]), row["project_id"]

    def load_run(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> Run | None:
        """One run's tree as a `Run`, or `None` when the run has no `runs` row.

        The run's `stories` are its `stories` rows in `position` order; each story's `subtasks` the rows of that run and
        story in `position` order; each subtask's `phases` the rows of that run, story and card in `position` order;
        each phase's `attempts` the rows of that run, story, card and phase in `n` order. Rows of other runs are never
        read into the tree. Every value goes through the records' validators, so a projection that drifted from them
        raises `ValidationError`; the legacy status `cancelled` reads `canceled`. On `connection` when given.
        """
        with self._reading(connection) as reading:
            row = reading.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
            if row is None:
                return None
            run = Run(
                id=row["id"],
                workflow=row["workflow"],
                repo_dir=row["repo_dir"],
                base_branch=row["base_branch"],
                branch_prefix=row["branch_prefix"],
                status=row["status"],
                started_at=row["started_at"],
                config=json.loads(row["config"]),
                milestone_id=row["milestone_id"],
            )
            for story_row in reading.execute(
                "SELECT * FROM stories WHERE run_id = ? ORDER BY position", (run_id,)
            ).fetchall():
                run.stories.append(_story_run(reading, run_id, story_row))
            return run

    def run_status(self, run_id: str) -> str | None:
        """`runs.status` of `run_id`, or `None` when the run has no `runs` row.

        The legacy spelling `cancelled` is returned as `canceled`; any other stored value is returned as stored,
        unvalidated.
        """
        with self._store.connect() as connection:
            row = connection.execute("SELECT status FROM runs WHERE id = ?", (run_id,)).fetchone()
        return None if row is None else canonical_status(row["status"])

    def run_config(self, run_id: str) -> RunConfig | None:
        """`runs.config` of `run_id` as a validated `RunConfig`, or `None` when the run has no `runs` row. A config the
        record refuses raises `ValidationError`."""
        with self._store.connect() as connection:
            row = connection.execute("SELECT config FROM runs WHERE id = ?", (run_id,)).fetchone()
        return None if row is None else RunConfig.model_validate_json(row["config"])

    def _reading(self, connection: sqlite3.Connection | None) -> AbstractContextManager[sqlite3.Connection]:
        return self._store.connect() if connection is None else nullcontext(connection)


def _progress_count(connection: sqlite3.Connection, table: Literal["stories", "subtasks"], run_id: str) -> ProgressCount:
    row = connection.execute(
        f"SELECT COUNT(*) AS total, COALESCE(SUM(status = 'done'), 0) AS done FROM {table} WHERE run_id = ?", (run_id,)
    ).fetchone()
    return ProgressCount(done=row["done"], total=row["total"])


def _run_progress(connection: sqlite3.Connection, run_id: str) -> RunProgress:
    row = connection.execute(_CURRENT_PHASE_SQL, (run_id,)).fetchone()
    return RunProgress(
        stories=_progress_count(connection, "stories", run_id),
        subtasks=_progress_count(connection, "subtasks", run_id),
        current=None if row is None else ProgressCurrent(**dict(row)),
    )


def _summary(connection: sqlite3.Connection, row: sqlite3.Row) -> RunSummary:
    fields = dict(row)
    project_key = fields.pop("project_key")
    project_repo_dir = fields.pop("project_repo_dir")
    return RunSummary.model_validate(
        {
            **fields,
            "story_id": None if fields["story_id"] is None else json.loads(fields["story_id"]),
            "progress": _run_progress(connection, fields["id"]),
            "project": None if project_key is None else RunProject(id=project_key, repo_dir=project_repo_dir),
        }
    )


def _story_run(connection: sqlite3.Connection, run_id: str, row: sqlite3.Row) -> StoryRun:
    story = StoryRun(
        card_id=row["card_id"],
        title=row["title"],
        level=row["level"],
        status=row["status"],
        tip_branch=row["tip_branch"],
    )
    for subtask_row in connection.execute(
        "SELECT * FROM subtasks WHERE run_id = ? AND story_id = ? ORDER BY position", (run_id, story.card_id)
    ).fetchall():
        story.subtasks.append(_subtask_run(connection, run_id, story.card_id, subtask_row))
    return story


def _subtask_run(connection: sqlite3.Connection, run_id: str, story_id: str, row: sqlite3.Row) -> SubtaskRun:
    subtask = SubtaskRun(
        card_id=row["card_id"],
        branch=row["branch"],
        base_branch=row["base_branch"],
        status=row["status"],
        worktree_path=row["worktree_path"],
    )
    for phase_row in connection.execute(
        "SELECT * FROM phases WHERE run_id = ? AND story_id = ? AND card_id = ? ORDER BY position",
        (run_id, story_id, subtask.card_id),
    ).fetchall():
        subtask.phases.append(_phase_run(connection, run_id, story_id, subtask.card_id, phase_row))
    return subtask


def _phase_run(connection: sqlite3.Connection, run_id: str, story_id: str, card_id: str, row: sqlite3.Row) -> PhaseRun:
    phase = PhaseRun(
        name=row["name"],
        kind=row["kind"],
        status=row["status"],
        started_at=row["started_at"],
        ended_at=row["ended_at"],
        detail=row["detail"],
    )
    for attempt_row in connection.execute(
        "SELECT * FROM attempts WHERE run_id = ? AND story_id = ? AND card_id = ? AND phase = ? ORDER BY n",
        (run_id, story_id, card_id, phase.name),
    ).fetchall():
        phase.attempts.append(_attempt(attempt_row))
    return phase


def _attempt(row: sqlite3.Row) -> Attempt:
    return Attempt(
        n=row["n"],
        dispatch=json.loads(row["dispatch"]),
        status=row["status"],
        exit_code=row["exit_code"],
        duration=row["duration"],
        prompt_path=row["prompt_path"],
        result_path=row["result_path"],
        stdout_path=row["stdout_path"],
    )
