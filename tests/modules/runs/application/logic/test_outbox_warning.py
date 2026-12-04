import pytest

from unlit.modules.runs.application.logic.outbox_warning import outbox_warning
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.outbox import FailureCount

KEY = "r1/card-a/done"
CARD = "card-a"
ERROR = BoardError("the board is down")


@pytest.mark.parametrize("count, warning", [
    pytest.param(FailureCount(attempts=1, limit=3),
                 "board comment r1/card-a/done on card card-a not posted (attempt 1 of 3), will retry: the board is down",
                 id="a first failure will retry"),
    pytest.param(FailureCount(attempts=2, limit=3),
                 "board comment r1/card-a/done on card card-a not posted (attempt 2 of 3), will retry: the board is down",
                 id="one below the limit will retry"),
    pytest.param(FailureCount(attempts=3, limit=3),
                 "board comment r1/card-a/done on card card-a abandoned after 3 failed attempts: the board is down",
                 id="the limit abandons"),
    pytest.param(FailureCount(attempts=5, limit=3),
                 "board comment r1/card-a/done on card card-a abandoned after 5 failed attempts: the board is down",
                 id="past the limit abandons with the count"),
    pytest.param(FailureCount(attempts=1, limit=5),
                 "board comment r1/card-a/done on card card-a not posted (attempt 1 of 5), will retry: the board is down",
                 id="the limit is the count's own"),
])
def test_the_warning_says_retry_or_abandoned(count, warning):
    assert outbox_warning(KEY, CARD, count, ERROR) == warning


def test_the_warning_ends_with_the_error_s_text_as_given():
    error = RuntimeError("  odd: text\nwith a line  ")
    assert outbox_warning(KEY, CARD, FailureCount(attempts=1, limit=3), error).endswith(
        "will retry:   odd: text\nwith a line  ")
