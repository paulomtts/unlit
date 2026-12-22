"""Integration: a `mark_done` the board refused is written again at the end of its story, through the real controller,
with the refusal made in the board's own SQLite."""

import json
import sqlite3
from contextlib import closing

from tests.fakes.edges import DATA, REPO
from tests.fakes.scripted_agent import Acts, Passes
from tests.modules.runs.application.services.board_seeds import MILESTONE_TITLE, PREFIX
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, wired
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.contract import RunMilestone, RunReported, RunResult, StartRun
from unlit.modules.runs.domain.census import SubtaskPlan

BOARD_DB = DATA / "unlit" / "unlit.db"
MILESTONE, STORY, FIRST, SECOND = (str(SPREAD_UUIDS[n]) for n in range(1, 5))
"""The ids of the milestone, `Story 1` and its two subtasks, in the order `wired` mints them over `SPREAD_UUIDS`."""
FIRST_WORKTREE = worktree_for(REPO, subtask_branch(PREFIX, SubtaskPlan(FIRST, "Story 1 subtask 1", "todo")))
SECOND_WORKTREE = worktree_for(REPO, subtask_branch(PREFIX, SubtaskPlan(SECOND, "Story 1 subtask 2", "todo")))
CARDS = [
    CardSeed(MILESTONE_TITLE),
    CardSeed("Story 1", parent=MILESTONE_TITLE),
    CardSeed("Story 1 subtask 1", parent="Story 1"),
    CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]),
]
REFUSAL = "the board refuses the mark"
REFUSING = (
    "CREATE TRIGGER refuse_the_mark BEFORE UPDATE OF status ON cards"
    f" WHEN NEW.status = 'done' AND OLD.id = '{FIRST}' BEGIN SELECT RAISE(ABORT, '{REFUSAL}'); END"
)
"""A trigger of the board's database that aborts every write of the status `done` on subtask 1, and nothing else."""
REPAIRED = f"re-applied the mark 'done' on {FIRST}: the board said 'in_progress'"
WHOLE = RunMilestone(MILESTONE, PREFIX)


def on_the_board(statement: str) -> None:
    """Run `statement` on the board's database through a connection of its own, closed after it."""
    with closing(sqlite3.connect(BOARD_DB, isolation_level=None)) as connection:
        connection.execute(statement)


def a_refusing_board() -> Wired:
    """The program over a board with the milestone, `Story 1` and its two subtasks, the second blocked by the first,
    whose database refuses subtask 1's `done` from the start of the run until subtask 2's `explore` launches."""
    w = wired(
        cards=CARDS,
        plays={"explore": [Passes(), Acts(lambda: on_the_board("DROP TRIGGER refuse_the_mark"))]},
        uuids=SPREAD_UUIDS,
        directories=[str(FIRST_WORKTREE), str(SECOND_WORKTREE), str(worktree_for(REPO, integration_branch(PREFIX)))],
    )
    w.app.ports.runs.records.locate(REPO)
    on_the_board(REFUSING)
    return w


def run(w: Wired) -> RunResult:
    return w.runs.run(StartRun(WHOLE, root=REPO, base_branch="main", commands=("true",)))


def warning_codes(w: Wired) -> list[str]:
    """The `code` of every `warning` event `w`'s run store holds, oldest first."""
    with w.app.run_store.connect() as connection:
        rows = connection.execute("SELECT payload FROM events WHERE kind = 'warning' ORDER BY seq").fetchall()
    return [json.loads(row["payload"])["code"] for row in rows]


def test_a_mark_done_the_board_refused_is_applied_again_at_the_end_of_the_story():
    w = a_refusing_board()

    result = run(w)

    assert isinstance(result, RunReported)
    warnings = result.report["warnings"]
    assert any("best-effort phase 'mark_done' failed" in each and REFUSAL in each for each in warnings)
    assert REPAIRED in warnings
    assert w.statuses() == {
        MILESTONE_TITLE: "done", "Story 1": "done", "Story 1 subtask 1": "done", "Story 1 subtask 2": "done",
    }
    assert warning_codes(w) == ["mark_repaired"]


def test_the_next_run_does_not_plan_the_repaired_subtask_again():
    w = a_refusing_board()
    run(w)
    before = len(w.agent.launches)
    w.fakes.clock.advance(60)

    result = run(w)

    assert isinstance(result, RunReported)
    assert [
        launch for launch in w.agent.launches[before:] if FIRST in launch.brief.parts or launch.cwd == FIRST_WORKTREE
    ] == []
    assert result.report["done"] is True
    assert result.report["completed"] == []
