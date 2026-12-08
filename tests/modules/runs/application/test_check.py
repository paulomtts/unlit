"""Use case: check that a board has the shape a run accepts, and plan nothing."""

from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.modules.runs.application.helpers import controller
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    seed_board_milestone,
    seed_misshapen_board_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
from tests.modules.runs.application.services.story_rig import a_bare_rig
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.contract import CheckRefused, CheckShape, ShapeChecked
from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runs.domain.published import CardNode

FOLDER = Path("rel/repo")

REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"

M1, M2, M3 = a_plan_id(901), a_plan_id(902), a_plan_id(903)


def a_chained_milestone(board: FakeRunsBoard) -> None:
    seed_story(board.board, MILESTONE, 1, subtasks=2)


def nothing_more(board: FakeRunsBoard) -> None:
    pass


def a_board_that_is_down(board: FakeRunsBoard) -> None:
    board.down = True


def two_stories_that_block_each_other(board: FakeRunsBoard) -> None:
    seed_story(board.board, MILESTONE, 1, blocked_by=[a_plan_id(2)])
    seed_story(board.board, MILESTONE, 2, blocked_by=[a_plan_id(1)])


def two_more_milestones_that_block_each_other(board: FakeRunsBoard) -> None:
    seed_board_milestone(board.board, 902, 2, blocked_by=[903])
    seed_board_milestone(board.board, 903, 3, blocked_by=[902])


def an_unchained_story(board: FakeRunsBoard) -> None:
    seed_misshapen_story(board.board, MILESTONE, 1, "unchained")


def two_misshapen_milestones_one_after_the_other(board: FakeRunsBoard) -> None:
    seed_misshapen_story(board.board, MILESTONE, 2, "deep card")
    seed_misshapen_board_milestone(board.board, 901, 1, "unchained", blocked_by=[900])


class ABoardThatCrashes(FakeRunsBoard):
    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        raise RuntimeError("not a refusal")


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        ({}, a_chained_milestone), CheckShape(FOLDER, MILESTONE),
        ShapeChecked({"milestones": [{"milestone_id": MILESTONE, "title": MILESTONE_TITLE}]}),
        id="checked",
    ),
    pytest.param(
        ({"located": RecordsRefusedError("RepoDirError", REPO_DIR)}, nothing_more), CheckShape(FOLDER),
        CheckRefused("RepoDirError", REPO_DIR),
        id="records-refused",
    ),
    pytest.param(
        ({}, a_board_that_is_down), CheckShape(FOLDER), CheckRefused("BoardError", "the board is down"),
        id="board-failed",
    ),
    pytest.param(
        ({}, a_chained_milestone), CheckShape(FOLDER, "nothing like it"),
        CheckRefused(
            "MilestoneNotFoundError",
            'no milestone card matching "nothing like it" — root cards are: Milestone 3: orchestration',
        ),
        id="milestone-not-found",
    ),
    pytest.param(
        ({}, two_stories_that_block_each_other), CheckShape(FOLDER, MILESTONE),
        CheckRefused(
            "CensusOrderError",
            f"census: 2 card(s) could not be ordered — cyclic blocked_by among siblings: {a_plan_id(1)}, {a_plan_id(2)}",
        ),
        id="census-order",
    ),
    pytest.param(
        ({}, two_more_milestones_that_block_each_other), CheckShape(FOLDER),
        CheckRefused("DependencyCycleError", f"dag: dependency cycle among milestones #{M2}, #{M3}"),
        id="dependency-cycle",
    ),
    pytest.param(
        ({}, an_unchained_story), CheckShape(FOLDER, MILESTONE),
        CheckRefused("CardShapeError", shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(1, "unchained"))),
        id="card-shape",
    ),
    pytest.param(
        ({}, two_misshapen_milestones_one_after_the_other), CheckShape(FOLDER),
        CheckRefused("CardShapeError", "\n".join([
            shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, "deep card")),
            shape_refusal(M1, "Milestone 901", shape_problem(1, "unchained")),
        ])),
        id="card-shape-several",
    ),
])
def test_check(given, when, then):
    records, seed = given
    rig = a_bare_rig()
    rig.records = FakeRunRecords(rig.journal, **records)
    seed(rig.board)
    assert controller(rig).check(when) == then


def test_an_error_that_is_no_refusal_propagates():
    rig = a_bare_rig()
    rig.board = ABoardThatCrashes(rig.board.board)

    with pytest.raises(RuntimeError, match="not a refusal"):
        controller(rig).check(CheckShape(FOLDER))


def test_a_check_locates_the_folder_as_given():
    rig = a_bare_rig()
    a_chained_milestone(rig.board)

    controller(rig).check(CheckShape(FOLDER, MILESTONE))

    assert rig.records.located_from == [FOLDER]
