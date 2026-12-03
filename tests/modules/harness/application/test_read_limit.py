"""Use case: read the usage-limit hit the end of a `claude` log reports."""
from datetime import UTC, datetime

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_log_tail import FakeLogTail
from tests.modules.harness.application.helpers import LOG, NOON_ISH, controller
from unlit.kernel.limits import LimitHit
from unlit.modules.harness.contract import LimitReached, NoLimitReached, ReadLimit

SESSION = "You've hit your session limit · resets 10pm (America/Sao_Paulo)"
WEEKLY = "You've hit your weekly limit · resets Oct 9, 8pm (America/Sao_Paulo)"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {LOG: "working\n" + SESSION + "\n"}, ReadLimit(LOG),
        LimitReached(LimitHit("session", datetime(2026, 10, 8, 1, 0, tzinfo=UTC), SESSION)), id="session-limit-in-log",
    ),
    pytest.param(
        {LOG: "Permission allow rule: Write(.claude/**) is not matched\n" + SESSION + "\n" + WEEKLY + "\n"}, ReadLimit(LOG),
        LimitReached(LimitHit("weekly", datetime(2026, 10, 9, 23, 0, tzinfo=UTC), WEEKLY)), id="weekly-after-other-output",
    ),
    pytest.param({LOG: "all fine\n"}, ReadLimit(LOG), NoLimitReached(), id="clean-log"),
    pytest.param({}, ReadLimit(LOG), NoLimitReached(), id="unreadable-log"),
])
def test_read_limit(given, when, then):
    assert controller(FakeLogTail(given)).read_limit(when) == then


@pytest.mark.parametrize("given, reads", [
    pytest.param({LOG: "all fine\n"}, 1, id="readable-log-reads-the-clock-once"),
    pytest.param({}, 0, id="unreadable-log-never-reads-the-clock"),
])
def test_the_clock_is_read_once_and_only_for_a_readable_log(given, reads):
    log, clock = FakeLogTail(given), FakeClock(NOON_ISH)

    controller(log, clock).read_limit(ReadLimit(LOG))

    assert (log.calls, clock.reads) == ([LOG], reads)
