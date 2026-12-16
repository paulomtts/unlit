"""Use case: read the usage-limit hit the end of a `claude` log reports."""
from datetime import UTC, datetime

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.harness.application.wired import controller, wired
from unlit.kernel.limits import LimitHit
from unlit.modules.harness.contract import LimitReached, NoLimitReached, ReadLimit

LOG = SANDBOX / "d" / "unlit" / "runs" / "r1" / "card" / "plan.1" / "stdout.log"
SESSION = "You've hit your session limit · resets 10pm (America/Sao_Paulo)"
WEEKLY = "You've hit your weekly limit · resets Oct 9, 8pm (America/Sao_Paulo)"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {"logs": {LOG: "working\n" + SESSION + "\n"}}, ReadLimit(LOG),
        LimitReached(LimitHit("session", datetime(2026, 10, 8, 1, 0, tzinfo=UTC), SESSION)), id="session-limit-in-log",
    ),
    pytest.param(
        {"logs": {LOG: "Permission allow rule: Write(.claude/**) is not matched\n" + SESSION + "\n" + WEEKLY + "\n"}},
        ReadLimit(LOG),
        LimitReached(LimitHit("weekly", datetime(2026, 10, 9, 23, 0, tzinfo=UTC), WEEKLY)), id="weekly-after-other-output",
    ),
    pytest.param({"logs": {LOG: "all fine\n"}}, ReadLimit(LOG), NoLimitReached(), id="clean-log"),
    pytest.param({}, ReadLimit(LOG), NoLimitReached(), id="unreadable-log"),
])
def test_read_limit(given, when, then):
    assert controller(**given).read_limit(when) == then


@pytest.mark.parametrize("given, reads", [
    pytest.param({"logs": {LOG: "all fine\n"}}, 1, id="readable-log-reads-the-clock-once"),
    pytest.param({}, 0, id="unreadable-log-never-reads-the-clock"),
])
def test_the_clock_is_read_once_and_only_for_a_readable_log(given, reads):
    w = wired(**given)
    before = w.fakes.clock.reads

    w.harness.read_limit(ReadLimit(LOG))

    assert w.fakes.clock.reads - before == reads
