from datetime import UTC, datetime, timedelta

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_sleeper import FakeSleeper
from unlit.modules.workflow.application.ports.sleeper import Sleeper

NOW = datetime(2026, 12, 3, 2, 7, tzinfo=UTC)


def test_sleeps_are_recorded_and_advance_the_given_clock():
    clock = FakeClock(NOW)
    port: Sleeper = FakeSleeper(clock)

    port.sleep(5.0)
    port.sleep(2.5)

    assert (port.sleeps, clock.now()) == ([5.0, 2.5], NOW + timedelta(seconds=7.5))


def test_with_no_clock_sleeps_are_only_recorded():
    port: Sleeper = FakeSleeper()

    port.sleep(5.0)

    assert port.sleeps == [5.0]
