from collections.abc import Callable
from contextlib import nullcontext
from pathlib import Path

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    seed_board_milestone,
    seed_milestone,
    seed_misshapen_story,
    seed_story,
)
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.services.shape_check_service import ShapeCheckService
from unlit.modules.runs.domain.errors import BoardError, MilestoneNotFoundError, RecordsRefusedError

M1, M2, M3 = a_plan_id(901), a_plan_id(902), a_plan_id(903)
LOCATED = Path("/repo")
TYPED = Path("typed/elsewhere")
NOT_A_FOLDER = RecordsRefusedError(
    "RepoDirError", "--repo-dir 'typed/elsewhere' is not a directory (resolved to /nowhere/typed/elsewhere)",
)


def a_board(seed: Callable[[FakeBoardPort], None]) -> FakeRunsBoard:
    board = FakeRunsBoard()
    seed(board.board)
    return board


def an_empty_board(board: FakeBoardPort) -> None:
    pass


def a_chained_milestone(board: FakeBoardPort) -> None:
    seed_milestone(board)
    seed_story(board, MILESTONE, 1, subtasks=2)


def a_chained_milestone_beside_a_milestone_cycle(board: FakeBoardPort) -> None:
    a_chained_milestone(board)
    seed_board_milestone(board, 902, 2, blocked_by=[903])
    seed_board_milestone(board, 903, 3, blocked_by=[902])


def three_open_milestones_the_first_blocked_by_the_last(board: FakeBoardPort) -> None:
    seed_board_milestone(board, 901, 1, blocked_by=[903])
    seed_board_milestone(board, 902, 2)
    seed_board_milestone(board, 903, 3)


def a_done_and_a_canceled_misshapen_milestone_beside_an_open_one(board: FakeBoardPort) -> None:
    done = board.add_card("Milestone 901", card_id=M1, status="done")
    seed_misshapen_story(board, done, 1, "unchained")
    canceled = board.add_card("Milestone 902", card_id=M2, status="canceled")
    seed_misshapen_story(board, canceled, 2, "no subtask")
    seed_board_milestone(board, 903, 3)


def only_finished_milestones(board: FakeBoardPort) -> None:
    seed_board_milestone(board, 901, 1, status="done")
    seed_board_milestone(board, 902, 2, status="merged")


def two_open_milestones(board: FakeBoardPort) -> None:
    seed_board_milestone(board, 901, 1)
    seed_board_milestone(board, 902, 2)


@pytest.mark.parametrize("seed, milestone", [
    pytest.param(a_chained_milestone, MILESTONE, id="named by its id, a chained milestone passes and is named"),
    pytest.param(a_chained_milestone, "orchestration",
                 id="named by a piece of its title, a chained milestone passes and is named"),
    pytest.param(a_chained_milestone_beside_a_milestone_cycle, MILESTONE,
                 id="named, a chained milestone passes beside a cycle among other milestones"),
])
def test_a_well_shaped_milestone_passes_and_is_named(seed, milestone):
    service = ShapeCheckService(FakeRunRecords(), a_board(seed))

    assert service.check(TYPED, milestone) == {"milestones": [{"milestone_id": MILESTONE, "title": MILESTONE_TITLE}]}


def test_no_name_judges_every_open_milestone_in_level_order():
    service = ShapeCheckService(FakeRunRecords(), a_board(three_open_milestones_the_first_blocked_by_the_last))

    assert service.check(TYPED, None) == {"milestones": [
        {"milestone_id": M2, "title": "Milestone 902"},
        {"milestone_id": M3, "title": "Milestone 903"},
        {"milestone_id": M1, "title": "Milestone 901"},
    ]}


def test_no_name_skips_a_milestone_that_is_not_open():
    service = ShapeCheckService(FakeRunRecords(), a_board(a_done_and_a_canceled_misshapen_milestone_beside_an_open_one))

    assert service.check(TYPED, None) == {"milestones": [{"milestone_id": M3, "title": "Milestone 903"}]}


@pytest.mark.parametrize("seed", [
    pytest.param(an_empty_board, id="an empty board passes with no milestone"),
    pytest.param(only_finished_milestones, id="a board of finished milestones passes with no milestone"),
])
def test_a_board_with_no_open_milestone_passes_with_none(seed):
    service = ShapeCheckService(FakeRunRecords(), a_board(seed))

    assert service.check(TYPED, None) == {"milestones": []}


@pytest.mark.parametrize("seed, milestone, text", [
    pytest.param(a_chained_milestone, "nothing like it",
                 'no milestone card matching "nothing like it" — root cards are: Milestone 3: orchestration',
                 id="a name that matches no root is refused"),
    pytest.param(two_open_milestones, "Milestone 90",
                 'ambiguous milestone "Milestone 90" — matches: Milestone 901, Milestone 902',
                 id="a piece of two titles is refused as ambiguous"),
    pytest.param(two_open_milestones, "",
                 'ambiguous milestone "" — matches: Milestone 901, Milestone 902',
                 id="the empty name is a name, ambiguous on a board of two roots"),
])
def test_a_name_that_matches_no_milestone_or_several_is_refused(seed, milestone, text):
    service = ShapeCheckService(FakeRunRecords(), a_board(seed))

    with pytest.raises(MilestoneNotFoundError) as caught:
        service.check(TYPED, milestone)

    assert str(caught.value) == text


def test_a_repository_that_cannot_be_located_is_refused_before_the_board_is_read():
    board = a_board(a_chained_milestone)
    service = ShapeCheckService(FakeRunRecords(located=NOT_A_FOLDER), board)

    with pytest.raises(RecordsRefusedError) as caught:
        service.check(TYPED, None)

    assert caught.value is NOT_A_FOLDER
    assert board.board.calls == []


def test_a_board_that_is_down_is_its_own_refusal():
    board = a_board(a_chained_milestone)
    board.down = True
    records = FakeRunRecords()

    with pytest.raises(BoardError) as caught:
        ShapeCheckService(records, board).check(TYPED, MILESTONE)

    assert (str(caught.value), records.located_from, board.board.calls) == ("the board is down", [TYPED], [])


@pytest.mark.parametrize("seed, outcome", [
    pytest.param(a_chained_milestone, nullcontext(), id="a passing check reads the board once and writes nothing"),
])
def test_a_check_reads_the_board_once_and_writes_nothing(seed, outcome):
    board = a_board(seed)
    records = FakeRunRecords()

    with outcome:
        ShapeCheckService(records, board).check(TYPED, None)

    assert (board.board.calls, board.board.call_dirs, board.board.writes, records.journal) == (
        [("roots", False)], [LOCATED], [], [],
    )
