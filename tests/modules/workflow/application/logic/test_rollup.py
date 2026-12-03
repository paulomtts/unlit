import pytest

from unlit.modules.workflow.application.logic.rollup import (
    FINISHED_STATUSES,
    HUMAN_TERMINAL_STATUSES,
    MAX_ANCESTRY_DEPTH,
    OUT_OF_PLAY_STATUSES,
    is_human_terminal,
    rollup_status,
    stored_status,
)


def test_the_status_sets_and_the_depth_cap():
    assert MAX_ANCESTRY_DEPTH == 16
    assert FINISHED_STATUSES == frozenset({"done", "merged"})
    assert OUT_OF_PLAY_STATUSES == frozenset({"canceled", "archived"})
    assert HUMAN_TERMINAL_STATUSES == frozenset({"merged", "canceled", "archived"})


@pytest.mark.parametrize("status, stored", [
    pytest.param("blocked", "todo", id="blocked reads as todo"),
    pytest.param("todo", "todo", id="todo stays todo"),
    pytest.param("in_progress", "in_progress", id="in progress stays in progress"),
    pytest.param("done", "done", id="done stays done"),
    pytest.param("BLOCKED", "BLOCKED", id="only the exact word blocked is flattened"),
])
def test_stored_status(status, stored):
    assert stored_status(status) == stored


@pytest.mark.parametrize("statuses, rolled", [
    pytest.param([], None, id="no children: nothing to write"),
    pytest.param(["todo", "todo"], "todo", id="every child todo is todo"),
    pytest.param(["todo", "blocked"], "todo", id="a blocked child counts as todo"),
    pytest.param(["blocked"], "todo", id="a lone blocked child counts as todo"),
    pytest.param(["done", "done"], "done", id="every child done is done"),
    pytest.param(["done", "todo"], "in_progress", id="one done among todo is in progress"),
    pytest.param(["done", "blocked"], "in_progress", id="one done beside a blocked child is in progress"),
    pytest.param(["in_progress"], "in_progress", id="a child in progress is in progress"),
    pytest.param(["todo", "in_progress", "done"], "in_progress", id="a mix is in progress"),
    pytest.param(["merged", "merged"], "done", id="every child merged is done"),
    pytest.param(["merged", "done"], "done", id="merged and done are done"),
    pytest.param(["MERGED", "Done"], "done", id="finished in any case is done"),
    pytest.param(["merged", "todo"], "in_progress", id="merged beside todo is in progress"),
    pytest.param(["canceled", "done"], "done", id="a canceled child is ignored beside done"),
    pytest.param(["canceled", "merged"], "done", id="a canceled child is ignored beside merged"),
    pytest.param(["canceled", "todo"], "todo", id="a canceled child is ignored beside todo"),
    pytest.param(["canceled", "done", "todo"], "in_progress", id="a canceled child is ignored beside a mix"),
    pytest.param(["canceled", "in_progress"], "in_progress", id="a canceled child is ignored beside in progress"),
    pytest.param(["archived", "done"], "done", id="an archived child is ignored beside done"),
    pytest.param(["archived", "merged"], "done", id="an archived child is ignored beside merged"),
    pytest.param(["archived", "todo"], "todo", id="an archived child is ignored beside todo"),
    pytest.param(["archived", "done", "todo"], "in_progress", id="an archived child is ignored beside a mix"),
    pytest.param(["archived", "in_progress"], "in_progress", id="an archived child is ignored beside in progress"),
    pytest.param(["CANCELED", "done"], "done", id="a CANCELED child is ignored beside done"),
    pytest.param(["CANCELED", "merged"], "done", id="a CANCELED child is ignored beside merged"),
    pytest.param(["CANCELED", "todo"], "todo", id="a CANCELED child is ignored beside todo"),
    pytest.param(["CANCELED", "done", "todo"], "in_progress", id="a CANCELED child is ignored beside a mix"),
    pytest.param(["CANCELED", "in_progress"], "in_progress", id="a CANCELED child is ignored beside in progress"),
    pytest.param(["canceled", "canceled"], None, id="every child canceled: nothing to write"),
    pytest.param(["archived", "archived"], None, id="every child archived: nothing to write"),
    pytest.param(["TODO"], "in_progress", id="an upper-case TODO is not unstarted: in progress"),
])
def test_rollup_status(statuses, rolled):
    assert rollup_status(statuses) == rolled


def test_rollup_status_accepts_a_generator():
    assert rollup_status(status for status in ["done", "done"]) == "done"


@pytest.mark.parametrize("status, terminal", [
    pytest.param("merged", True, id="merged is a person's"),
    pytest.param("canceled", True, id="canceled is a person's"),
    pytest.param("archived", True, id="archived is a person's"),
    pytest.param("MERGED", True, id="MERGED is a person's"),
    pytest.param("Canceled", True, id="Canceled is a person's"),
    pytest.param("done", False, id="done is not a person's"),
    pytest.param("todo", False, id="todo is not a person's"),
    pytest.param("in_progress", False, id="in progress is not a person's"),
    pytest.param(None, False, id="no status is not a person's"),
])
def test_is_human_terminal(status, terminal):
    assert is_human_terminal(status) is terminal
