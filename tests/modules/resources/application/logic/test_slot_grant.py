import itertools

import pytest

from unlit.modules.resources.application.logic.slot_grant import LINE_PATIENCE, LINE_PATIENCE_MAX, slot_verdict


def _three_checks_pass(running: int, limit: int, short: bool, held: int, ceiling: int | None) -> bool:
    """True exactly when the limit, the memory check and the project ceiling all let a step start."""
    return running < limit and not (short and running >= 1) and (ceiling is None or held < ceiling)


_BASE = list(itertools.product(range(4), range(1, 4), (False, True), range(3), (None, 0, 1, 2)))


@pytest.mark.parametrize("running, limit, short, held, ceiling, ahead, passes, expected", [
    pytest.param(0, 2, False, 0, None, 0, 0, None, id="as today, start"),
    pytest.param(2, 2, False, 0, None, 0, 0, "limit", id="as today, limit"),
    pytest.param(3, 1, False, 0, None, 2, 9, "limit", id="a cut below the running; no yield against the limit"),
    pytest.param(1, 2, True, 0, None, 0, 0, "memory", id="as today, memory"),
    pytest.param(0, 2, True, 0, None, 0, 0, None, id="the floor, as today"),
    pytest.param(0, 4, False, 1, 1, 0, 0, "project ceiling", id="as today, project ceiling"),
    pytest.param(2, 2, False, 1, 1, 0, 0, "limit", id="limit before project ceiling, as today"),
    pytest.param(1, 2, True, 1, 1, 0, 0, "memory", id="memory before project ceiling, as today"),
    pytest.param(1, 2, False, 0, None, 1, 0, "line", id="one step ahead"),
    pytest.param(0, 4, False, 0, None, 1, 0, "line", id="one step ahead, even with three slots free"),
    pytest.param(0, 2, True, 0, None, 1, 0, "line", id="short memory, none running: the first in line starts, not this one"),
    pytest.param(1, 2, False, 0, None, 1, 1, "line", id="one yield is not enough"),
    pytest.param(1, 2, False, 0, None, 1, 2, None, id="refused twice in a row: the one ahead does not take it"),
    pytest.param(1, 2, False, 0, None, 2, 3, "line", id="two ahead need four"),
    pytest.param(1, 2, False, 0, None, 9, 12, None, id="the cap"),
    pytest.param(1, 2, True, 0, None, 1, 2, "memory", id="the yield lifts line only"),
    pytest.param(0, 2, False, 0, 0, 0, 0, "project ceiling", id="a project ceiling of 0 is a ceiling"),
    pytest.param(2, 2, False, 0, None, 1, 99, "limit", id="many passes do not lift the limit"),
    pytest.param(1, 2, True, 0, None, 1, 99, "memory", id="many passes do not lift memory"),
    pytest.param(0, 2, False, 1, 1, 1, 99, "project ceiling", id="many passes do not lift the project ceiling"),
])
def test_slot_verdict(running, limit, short, held, ceiling, ahead, passes, expected):
    verdict = slot_verdict(running=running, limit=limit, short=short, held=held, ceiling=ceiling, ahead=ahead, passes=passes)
    assert verdict == expected


def test_with_nobody_ahead_the_verdict_is_the_three_checks_of_before():
    assert all(
        (slot_verdict(running=running, limit=limit, short=short, held=held, ceiling=ceiling, passes=passes) is None)
        == _three_checks_pass(running, limit, short, held, ceiling)
        for (running, limit, short, held, ceiling), passes in itertools.product(_BASE, (0, 5))
    )


def test_the_line_never_starts_what_the_three_checks_refuse():
    assert all(
        _three_checks_pass(running, limit, short, held, ceiling)
        for (running, limit, short, held, ceiling), ahead, passes in itertools.product(_BASE, range(8), range(14))
        if slot_verdict(running=running, limit=limit, short=short, held=held, ceiling=ceiling, ahead=ahead, passes=passes) is None
    )


def test_anyone_ahead_means_line_until_the_patience_runs_out():
    assert all(
        slot_verdict(running=running, limit=limit, short=short, held=held, ceiling=ceiling, ahead=ahead, passes=passes)
        == ("line" if passes < min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX) else None)
        for (running, limit, short, held, ceiling), ahead, passes in itertools.product(_BASE, range(1, 8), range(14))
        if _three_checks_pass(running, limit, short, held, ceiling)
    )
