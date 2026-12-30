import asyncio
import sqlite3
from collections.abc import Iterator, Sequence
from typing import Any

import pytest

from tests.fakes.edges import DATA, REPO
from tests.modules.runs.application.services.milestone_program import (
    PREFIX,
    a_board,
    a_story,
    playing,
    run_id,
    run_rows,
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


def released_after_the_repair(monkeypatch: pytest.MonkeyPatch, board: LockedBoard) -> None:
    """`board` is released as the first `MarkRepairService.repair` returns or raises."""
    real = MarkRepairService.repair

    def repair(self: MarkRepairService, *args: Any, **given: Any) -> list[str]:
        try:
            return real(self, *args, **given)
        finally:
            board.release()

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


def test_an_error_of_the_end_flush_is_a_warning_and_the_run_is_recorded_done(monkeypatch):
    w = a_board(a_story("A", "a1", "a2"))
    outbox = w.app.ports.runs.outbox
    real = outbox.pending_comments
    built = {w.ids["a1"], w.ids["a2"]}
    raised: list[bool] = []

    def pending_comments(run: str | None, cards: Sequence[str] | None) -> Any:
        if not raised and cards is not None and set(cards) == built:
            raised.append(True)
            raise RuntimeError("the outbox is away")
        return real(run, cards)

    monkeypatch.setattr(outbox, "pending_comments", pending_comments)

    report = fresh(w, w.engine())

    failed = "could not post the queued comments of the finished cards: RuntimeError: the outbox is away"
    assert (report["done"], stored(w).status, failed in report["warnings"]) == (True, "done", True)


def test_a_story_run_that_ends_clean_writes_its_missed_mark(locked_board, monkeypatch):
    w = a_board(a_story("A", "a1"))
    playing(w, calls={("a1", "review"): locked_board.take})
    released_after_the_repair(monkeypatch, locked_board)

    given = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}
    report = asyncio.run(w.story_runs().run(w.ids["A"], **given))

    assert (report["done"], w.statuses()["a1"], w.statuses()["A"]) == (True, "done", "done")


def test_a_story_whose_marks_raise_is_a_warning_and_the_next_story_is_still_marked(monkeypatch):
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    real = MarkRepairService.finish
    asked: list[str] = []

    def finish(self: MarkRepairService, story_id: str, *args: Any, **given: Any) -> list[str]:
        asked.append(story_id)
        if story_id == w.ids["A"]:
            raise RuntimeError("the marks are away")
        return real(self, story_id, *args, **given)

    monkeypatch.setattr(MarkRepairService, "finish", finish)

    report = fresh(w, w.engine())

    failed = f"could not repair the marks of story {w.ids['A']}: RuntimeError: the marks are away"
    assert (report["done"], asked, failed in report["warnings"]) == (True, [w.ids["A"], w.ids["B"]], True)


def test_a_keyboard_interrupt_of_the_end_pass_propagates_with_no_final_run_row(monkeypatch):
    w = a_board(a_story("A", "a1"))

    def finish(*_: object, **__: object) -> list[str]:
        raise KeyboardInterrupt

    monkeypatch.setattr(MarkRepairService, "finish", finish)

    with pytest.raises(KeyboardInterrupt):
        fresh(w, w.engine())

    assert run_rows(w) == ["started"]
