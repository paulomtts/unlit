import asyncio
import sqlite3
from collections.abc import Callable, Iterator
from typing import Any

import pytest

from tests.fakes.edges import DATA, REPO
from tests.modules.runs.application.services.milestone_program import (
    PREFIX,
    a_board,
    a_story,
    board_lock_refused,
    playing,
    run_id,
    stored,
)
from tests.modules.runs.application.wired import Wired
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.application.services.mark_repair_service import MarkRepairService
from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.domain.models import Run

BOARD_DB = DATA / "unlit" / "unlit.db"
"""The board's database under the sandbox data folder, where `a_board` puts it."""


class LockedBoard:
    """The board's database as another process holds it: `take` begins a write on a connection of its own, so every
    write of the board is refused once the short busy timeout runs out, and `release` closes that connection. Both may
    be called from a lane's thread; `release` with nothing taken does nothing."""

    def __init__(self) -> None:
        self.held: sqlite3.Connection | None = None

    def take(self) -> None:
        self.held = sqlite3.connect(BOARD_DB, isolation_level=None, check_same_thread=False)
        self.held.execute("BEGIN IMMEDIATE")

    def release(self) -> None:
        held, self.held = self.held, None
        if held is not None:
            held.close()


@pytest.fixture
def locked_board(monkeypatch: pytest.MonkeyPatch) -> Iterator[LockedBoard]:
    monkeypatch.setattr("unlit.infra.sql.client._BUSY_TIMEOUT", 0.05)
    board = LockedBoard()
    yield board
    board.release()


def fresh(w: Wired, engine: MilestoneEngineService) -> dict[str, Any]:
    """The report of a fresh run of `M` by `engine`, from `REPO` onto `main` under `PREFIX`, with the suite `true`."""
    given = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}
    return MilestoneRunService(w.milestone_preflights(), engine).run(w.ids["M"], **given)


def comment_row(w: Wired, key: str) -> tuple[str, int]:
    """The state and the failed attempts of the outbox row `key`."""
    with w.app.run_store.connect() as connection:
        row = connection.execute("SELECT state, failed_attempts FROM board_comments WHERE key = ?", (key,)).fetchone()
    return row["state"], row["failed_attempts"]


def done_key(w: Wired, title: str) -> str:
    return f"{run_id(w)}/{w.ids[title]}/done"


def after_the_repair(monkeypatch: pytest.MonkeyPatch, act: Callable[[str], None]) -> None:
    """`act` is called with the id of the story as each `MarkRepairService.repair` of a lane returns or raises."""
    real = MarkRepairService.repair

    def repair(self: MarkRepairService, story_id: str, *args: Any, **given: Any) -> list[str]:
        try:
            return real(self, story_id, *args, **given)
        finally:
            act(story_id)

    monkeypatch.setattr(MarkRepairService, "repair", repair)


def test_a_mark_missed_under_a_locked_board_is_written_before_integrate(locked_board):
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("a1", "review"): locked_board.take, ("b1", "explore"): locked_board.release})
    at_integrate: list[str] = []

    def integrations(run: Run) -> IntegrationService:
        at_integrate.append(w.statuses()["a1"])
        return w.integrations(run)

    report = fresh(w, w.engine(integrations=integrations))

    repaired = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"
    assert (report["done"], at_integrate, repaired in report["warnings"]) == (True, ["done"], True)
    assert (w.statuses()["a1"], w.statuses()["A"], comment_row(w, done_key(w, "a1"))) == ("done", "done", ("posted", 1))


def test_a_comment_that_failed_on_a_card_that_is_not_the_last_of_its_story_is_posted_at_the_end(locked_board):
    w = a_board(a_story("A", "a1", "a2"))
    playing(w, calls={("a1", "review"): locked_board.take, ("a2", "explore"): locked_board.release})

    report = fresh(w, w.engine())

    assert (report["done"], w.statuses()["a1"], comment_row(w, done_key(w, "a1"))) == (True, "done", ("posted", 1))


def unreadable_comment(w: Wired, title: str) -> None:
    """A pending comment of the run on the card `title` whose text is not UTF-8, so no read of the card's pending ones
    succeeds."""
    with w.app.run_store.connect() as connection:
        connection.execute(
            "INSERT INTO board_comments SELECT id, ?, ?, 'unreadable', CAST(x'ff' AS TEXT), 'pending', NULL, 0, '2026', NULL"
            " FROM projects",
            (run_id(w), w.ids[title]),
        )
        connection.commit()


def test_an_error_of_the_end_flush_is_a_warning_and_the_run_is_recorded_done():
    w = a_board(a_story("A", "a1", "a2"))
    playing(w, calls={("a2", "explore"): lambda: unreadable_comment(w, "a1")})

    report = fresh(w, w.engine())

    failed = "could not post the queued comments of the finished cards: RecordsRefusedError: "
    told = [text for text in report["warnings"] if text.startswith(failed)]
    assert (report["done"], stored(w).status, len(told)) == (True, "done", 1)
    assert "Could not decode to UTF-8 column 'body'" in told[0]


def test_a_story_run_that_ends_clean_writes_its_missed_mark(locked_board, monkeypatch):
    w = a_board(a_story("A", "a1"))
    playing(w, calls={("a1", "review"): locked_board.take})
    after_the_repair(monkeypatch, lambda _story: locked_board.release())

    given = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}
    report = asyncio.run(w.story_runs().run(w.ids["A"], **given))

    assert (report["done"], w.statuses()["a1"], w.statuses()["A"]) == (True, "done", "done")


def test_a_story_whose_marks_raise_is_a_warning_and_the_next_story_is_still_tried(locked_board, monkeypatch):
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={
        ("a1", "review"): locked_board.take, ("b1", "explore"): locked_board.release, ("b1", "review"): locked_board.take,
    })

    def lanes_over(story: str) -> None:
        if story == w.ids["B"]:
            locked_board.release()
            board_lock_refused(w)

    after_the_repair(monkeypatch, lanes_over)

    report = fresh(w, w.engine())

    told = [text.partition(": BoardLockError: ")[0] for text in report["warnings"] if ": BoardLockError: " in text]
    assert (report["done"], told) == (True, [f"could not repair the marks of story {w.ids[story]}" for story in "AB"])


def test_a_mark_the_board_refuses_in_the_lane_and_again_at_the_end_is_told_once(locked_board):
    w = a_board(a_story("A", "a1"))
    playing(w, calls={("a1", "review"): locked_board.take})

    report = fresh(w, w.engine())

    refused = [text for text in report["warnings"] if text.startswith(f"could not re-apply the mark 'done' on {w.ids['a1']}: ")]
    assert (report["done"], w.statuses()["a1"], len(refused)) == (True, "in_progress", 1), report
