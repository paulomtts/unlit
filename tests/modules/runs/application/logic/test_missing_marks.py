import pytest

from unlit.modules.runs.application.logic.missing_marks import Mark, missing_marks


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
