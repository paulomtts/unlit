import pytest

from unlit.modules.runs.application.logic.card_status import (
    FINISHED_STATUSES,
    LANDED_STATUSES,
    OUT_OF_PLAY_STATUSES,
    is_finished,
    is_landed,
    is_out_of_play,
)


def test_the_status_sets():
    assert FINISHED_STATUSES == frozenset({"done", "merged"})
    assert OUT_OF_PLAY_STATUSES == frozenset({"canceled", "archived"})
    assert LANDED_STATUSES == frozenset({"merged", "canceled", "archived"})
    assert LANDED_STATUSES <= FINISHED_STATUSES | OUT_OF_PLAY_STATUSES
    assert "done" not in LANDED_STATUSES


@pytest.mark.parametrize("status, finished, out_of_play", [
    pytest.param("done", True, False, id="done is finished and in play"),
    pytest.param("MERGED", True, False, id="merged in any case is finished and in play"),
    pytest.param("canceled", False, True, id="canceled is out of play and not finished"),
    pytest.param("ARCHIVED", False, True, id="archived in any case is out of play and not finished"),
    pytest.param("todo", False, False, id="todo is neither"),
    pytest.param("in_progress", False, False, id="in progress is neither"),
    pytest.param("blocked", False, False, id="blocked is neither"),
    pytest.param(None, False, False, id="no status is neither"),
    pytest.param("", False, False, id="an empty status is neither"),
])
def test_is_finished_and_is_out_of_play(status, finished, out_of_play):
    assert is_finished(status) is finished
    assert is_out_of_play(status) is out_of_play


@pytest.mark.parametrize("status, landed", [
    pytest.param("merged", True, id="merged is landed"),
    pytest.param("MERGED", True, id="merged in upper case is landed"),
    pytest.param("canceled", True, id="canceled is landed"),
    pytest.param("Archived", True, id="archived in mixed case is landed"),
    pytest.param("done", False, id="plain done is not landed"),
    pytest.param("Done", False, id="plain done in mixed case is not landed"),
    pytest.param("todo", False, id="todo is not landed"),
    pytest.param("in_progress", False, id="in progress is not landed"),
    pytest.param(None, False, id="no status is not landed"),
    pytest.param("", False, id="an empty status is not landed"),
])
def test_is_landed_means_merged_or_out_of_play_in_any_case(status, landed):
    assert is_landed(status) is landed
