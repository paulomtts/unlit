import json
from pathlib import Path

from unlit.infra.sql.client import SqliteClient
from unlit.kernel.logic.iso import iso
from unlit.modules.runstore.domain.run_tree import Attempt, PhaseRun, Run, StoryRun, SubtaskRun


class DbRunRows:
    """The `runs`, `stories`, `subtasks`, `phases` and `attempts` rows of the run database: one row per node of a run's
    tree.

    Every `write_*` method writes one row as an upsert keyed by the node's coordinates: a node written again is updated
    in place, keeping its `project_id` and, for a story, a subtask or a phase, the `position` it was first given, which
    is the count of its siblings at that first insert. `delete_run` deletes a whole run's tree. Timestamps are stored as
    ISO-8601 text, `config` and `dispatch` as JSON with sorted keys, paths as text; a `None` is stored as NULL. Every
    method works on the calling thread's connection, so inside a caller's `connect()` block it joins that transaction;
    none begins, commits or rolls back one. SQLite's errors propagate unchanged.
    """

    def __init__(self, store: SqliteClient) -> None:
        self._store = store

    def write_run(self, *, project_id: int, run_id: str, run: Run) -> None:
        """Upsert the `runs` row `run_id` from `run`; its `stories` are not written."""
        with self._store.connect() as connection:
            connection.execute(
                """
                INSERT INTO runs (project_id, id, workflow, repo_dir, base_branch,
                                  branch_prefix, status, started_at, config, milestone_id)
                VALUES (:project_id, :id, :workflow, :repo_dir, :base_branch,
                        :branch_prefix, :status, :started_at, :config, :milestone_id)
                ON CONFLICT(id) DO UPDATE SET
                    workflow=excluded.workflow,
                    repo_dir=excluded.repo_dir,
                    base_branch=excluded.base_branch,
                    branch_prefix=excluded.branch_prefix,
                    status=excluded.status,
                    started_at=excluded.started_at,
                    config=excluded.config,
                    milestone_id=excluded.milestone_id
                """,
                {
                    "project_id": project_id,
                    "id": run_id,
                    "workflow": run.workflow,
                    "repo_dir": str(run.repo_dir),
                    "base_branch": run.base_branch,
                    "branch_prefix": run.branch_prefix,
                    "status": run.status,
                    "started_at": iso(run.started_at),
                    "config": json.dumps(run.config.model_dump(mode="json"), sort_keys=True),
                    "milestone_id": run.milestone_id,
                },
            )

    def write_story(self, *, project_id: int, run_id: str, story: StoryRun) -> None:
        """Upsert the `stories` row of `story` in `run_id`, placed after the run's stories already written; its
        `subtasks` are not written."""
        with self._store.connect() as connection:
            connection.execute(
                """
                INSERT INTO stories (project_id, run_id, card_id, title, level, status,
                                     tip_branch, position)
                VALUES (:project_id, :run_id, :card_id, :title, :level, :status, :tip_branch,
                        (SELECT COUNT(*) FROM stories WHERE run_id = :run_id))
                ON CONFLICT(run_id, card_id) DO UPDATE SET
                    title=excluded.title,
                    level=excluded.level,
                    status=excluded.status,
                    tip_branch=excluded.tip_branch
                """,
                {
                    "project_id": project_id,
                    "run_id": run_id,
                    "card_id": story.card_id,
                    "title": story.title,
                    "level": story.level,
                    "status": story.status,
                    "tip_branch": story.tip_branch,
                },
            )

    def write_subtask(self, *, project_id: int, run_id: str, story_id: str, subtask: SubtaskRun) -> None:
        """Upsert the `subtasks` row of `subtask` under `story_id` in `run_id`, placed after that story's subtasks
        already written; its `phases` are not written."""
        with self._store.connect() as connection:
            connection.execute(
                """
                INSERT INTO subtasks (project_id, run_id, story_id, card_id, branch,
                                      base_branch, status, worktree_path, position)
                VALUES (:project_id, :run_id, :story_id, :card_id, :branch, :base_branch,
                        :status, :worktree_path,
                        (SELECT COUNT(*) FROM subtasks
                          WHERE run_id = :run_id AND story_id = :story_id))
                ON CONFLICT(run_id, story_id, card_id) DO UPDATE SET
                    branch=excluded.branch,
                    base_branch=excluded.base_branch,
                    status=excluded.status,
                    worktree_path=excluded.worktree_path
                """,
                {
                    "project_id": project_id,
                    "run_id": run_id,
                    "story_id": story_id,
                    "card_id": subtask.card_id,
                    "branch": subtask.branch,
                    "base_branch": subtask.base_branch,
                    "status": subtask.status,
                    "worktree_path": _text(subtask.worktree_path),
                },
            )

    def write_phase(self, *, project_id: int, run_id: str, story_id: str, card_id: str, phase: PhaseRun) -> None:
        """Upsert the `phases` row of `phase` under `card_id` of `story_id` in `run_id`, placed after that card's phases
        already written; its `attempts` are not written."""
        with self._store.connect() as connection:
            connection.execute(
                """
                INSERT INTO phases (project_id, run_id, story_id, card_id, name, kind,
                                    status, started_at, ended_at, detail, position)
                VALUES (:project_id, :run_id, :story_id, :card_id, :name, :kind, :status,
                        :started_at, :ended_at, :detail,
                        (SELECT COUNT(*) FROM phases
                          WHERE run_id = :run_id AND story_id = :story_id
                            AND card_id = :card_id))
                ON CONFLICT(run_id, story_id, card_id, name) DO UPDATE SET
                    kind=excluded.kind,
                    status=excluded.status,
                    started_at=excluded.started_at,
                    ended_at=excluded.ended_at,
                    detail=excluded.detail
                """,
                {
                    "project_id": project_id,
                    "run_id": run_id,
                    "story_id": story_id,
                    "card_id": card_id,
                    "name": phase.name,
                    "kind": phase.kind,
                    "status": phase.status,
                    "started_at": iso(phase.started_at),
                    "ended_at": iso(phase.ended_at),
                    "detail": phase.detail,
                },
            )

    def write_attempt(
        self, *, project_id: int, run_id: str, story_id: str, card_id: str, phase_name: str, attempt: Attempt
    ) -> None:
        """Upsert the `attempts` row of `attempt` (keyed by its `n`) under phase `phase_name` of `card_id` of `story_id`
        in `run_id`."""
        with self._store.connect() as connection:
            connection.execute(
                """
                INSERT INTO attempts (project_id, run_id, story_id, card_id, phase, n,
                                      status, exit_code, duration,
                                      prompt_path, result_path, stdout_path, dispatch)
                VALUES (:project_id, :run_id, :story_id, :card_id, :phase, :n, :status,
                        :exit_code, :duration,
                        :prompt_path, :result_path, :stdout_path, :dispatch)
                ON CONFLICT(run_id, story_id, card_id, phase, n) DO UPDATE SET
                    status=excluded.status,
                    exit_code=excluded.exit_code,
                    duration=excluded.duration,
                    prompt_path=excluded.prompt_path,
                    result_path=excluded.result_path,
                    stdout_path=excluded.stdout_path,
                    dispatch=excluded.dispatch
                """,
                {
                    "project_id": project_id,
                    "run_id": run_id,
                    "story_id": story_id,
                    "card_id": card_id,
                    "phase": phase_name,
                    "n": attempt.n,
                    "status": attempt.status,
                    "exit_code": attempt.exit_code,
                    "duration": attempt.duration,
                    "prompt_path": _text(attempt.prompt_path),
                    "result_path": _text(attempt.result_path),
                    "stdout_path": _text(attempt.stdout_path),
                    "dispatch": json.dumps(attempt.dispatch.model_dump(mode="json"), sort_keys=True),
                },
            )

    def delete_run(self, run_id: str) -> None:
        """Delete every `attempts`, `phases`, `subtasks` and `stories` row of `run_id`, then its `runs` row, in that
        order. Another run's rows and every other table are never touched; a run with no rows is a no-op."""
        with self._store.connect() as connection:
            connection.execute("DELETE FROM attempts WHERE run_id = ?", (run_id,))
            connection.execute("DELETE FROM phases WHERE run_id = ?", (run_id,))
            connection.execute("DELETE FROM subtasks WHERE run_id = ?", (run_id,))
            connection.execute("DELETE FROM stories WHERE run_id = ?", (run_id,))
            connection.execute("DELETE FROM runs WHERE id = ?", (run_id,))


def _text(value: Path | None) -> str | None:
    return None if value is None else str(value)
