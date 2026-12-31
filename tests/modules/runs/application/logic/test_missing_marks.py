import pytest

from unlit.modules.runs.application.logic.missing_marks import Mark, missing_marks, unfinished_marks


@pytest.mark.parametrize("rows, board, expected", [
    pytest.param([("c", "done")], {"c": "in_progress"}, [Mark("c", "done", "in_progress")],
                 id="done in the run and in_progress on the board"),
    pytest.param([("c", "done")], {"c": "todo"}, [Mark("c", "done", "todo")], id="done and todo"),
    pytest.param([("c", "done")], {"c": "done"}, [], id="done and done"),
    pytest.param([("c", "done")], {"c": "merged"}, [], id="done and merged is left"),
    pytest.param([("c", "started")], {"c": "todo"}, [Mark("c", "in_progress", "todo")], id="started and todo"),
    pytest.param([("c", "started")], {"c": "in_progress"}, [], id="started and in_progress"),
    pytest.param([("c", "pending")], {"c": "todo"}, [], id="pending and todo"),
    pytest.param([("c", "done")], {}, [], id="a card the board lacks"),
    pytest.param(
        [("a", "stopped"), ("b", "escalated")], {"a": "todo", "b": "todo"},
        [Mark("a", "in_progress", "todo"), Mark("b", "in_progress", "todo")],
        id="escalated and stopped with todo keep their order",
    ),
    pytest.param([("c", "done")], {"c": "TODO"}, [Mark("c", "done", "TODO")], id="statuses compare in lower case"),
    pytest.param([("c", "DONE")], {"c": "Done"}, [], id="a done board status in another case is done"),
    pytest.param([("c", "done")], {"c": "blocked"}, [Mark("c", "done", "blocked")], id="blocked is not done"),
    pytest.param([("c", "done")], {"c": "Canceled"}, [], id="a status only a person sets in any case is left"),
])
def test_missing_marks(rows, board, expected):
    assert missing_marks(rows, board) == expected


@pytest.mark.parametrize("rows, board, expected", [
    pytest.param([("c", "done")], {"c": "in_progress"}, [Mark("c", "done", "in_progress")],
                 id="done in the run and in_progress on the board"),
    pytest.param([("c", "done")], {"c": "In_Progress"}, [Mark("c", "done", "In_Progress")],
                 id="the board status in another case is kept as given"),
    pytest.param([("c", "DONE")], {"c": "in_progress"}, [Mark("c", "done", "in_progress")],
                 id="the run status compares in lower case"),
    pytest.param(
        [("a", "done"), ("b", "done")], {"a": "in_progress", "b": "in_progress"},
        [Mark("a", "done", "in_progress"), Mark("b", "done", "in_progress")],
        id="marks keep the order of the rows",
    ),
])
def test_a_done_row_the_board_shows_in_progress_gets_done(rows, board, expected):
    assert unfinished_marks(rows, board) == expected


@pytest.mark.parametrize("board", [
    pytest.param({"c": "todo"}, id="todo a person set"),
    pytest.param({"c": "blocked"}, id="blocked"),
    pytest.param({"c": "done"}, id="done"),
    pytest.param({"c": "merged"}, id="merged"),
    pytest.param({"c": "canceled"}, id="canceled"),
    pytest.param({"c": "archived"}, id="archived"),
    pytest.param({"c": "TODO"}, id="todo in another case"),
    pytest.param({}, id="a card the board lacks"),
])
def test_a_done_row_in_any_other_board_status_gets_no_mark(board):
    assert unfinished_marks([("c", "done")], board) == []


@pytest.mark.parametrize("run_status", [
    pytest.param("started", id="started"),
    pytest.param("escalated", id="escalated"),
    pytest.param("stopped", id="stopped"),
    pytest.param("pending", id="pending"),
])
def test_a_row_that_is_not_done_gets_no_mark(run_status):
    assert unfinished_marks([("c", run_status)], {"c": "in_progress"}) == []
