import pytest

from unlit.modules.runstore.adapters.sleeping_polls import POLL_SECONDS, SleepingPolls


def _bounded(slept: list[float]) -> list[bool]:
    polls = SleepingPolls(sleep=slept.append, max_polls=2)
    return [polls.wait() for _ in range(3)]


def _unbounded(slept: list[float]) -> list[bool]:
    polls = SleepingPolls(sleep=slept.append)
    return [polls.wait() for _ in range(100)]


def _own_seconds(slept: list[float]) -> list[bool]:
    polls = SleepingPolls(seconds=1.5, sleep=slept.append, max_polls=1)
    return [polls.wait(), polls.wait()]


@pytest.mark.parametrize("wait, answers, slept", [
    pytest.param(_bounded, [True, True, False], [0.25, 0.25], id="bound-reached-does-not-sleep"),
    pytest.param(_unbounded, [True] * 100, [0.25] * 100, id="unbounded-by-default"),
    pytest.param(_own_seconds, [True, False], [1.5], id="own-seconds"),
])
def test_sleeping_polls(wait, answers, slept):
    seen: list[float] = []
    assert (wait(seen), seen, POLL_SECONDS) == (answers, slept, 0.25)
