from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.kernel.limits import LimitHit
from unlit.modules.workflow.application.logic.limit_wait import (
    INTERRUPTED_DETAIL,
    limit_deadline,
    turn_allowance,
    waited_warning,
    waiting_detail,
)
from unlit.modules.workflow.domain.dispatch import RunnerSettings

NOW = datetime(2026, 12, 3, 2, 7, tzinfo=UTC)
SETTINGS = RunnerSettings(story_id="2143808b", card_id="bf8e415b", run_folder=Path("/data/unlit/runs/r1"),
                          launcher_mode="direct")
WAITING = replace(SETTINGS, max_limit_wait_hours=8)
SESSION_RESET = NOW + timedelta(hours=1, minutes=30)
WEEKLY_RESET = NOW + timedelta(days=2)
PAST_RESET = NOW - timedelta(hours=1)
SESSION = LimitHit("session", SESSION_RESET, "LIMIT session")
WEEKLY = LimitHit("weekly", WEEKLY_RESET, "LIMIT weekly")
UNKNOWN = LimitHit("session", None, "LIMIT session")
SESSION_PREFIX = f"usage limit hit (session, resets at {SESSION_RESET.isoformat()}): LIMIT session"
WEEKLY_PREFIX = f"usage limit hit (weekly, resets at {WEEKLY_RESET.isoformat()}): LIMIT weekly"
UNKNOWN_PREFIX = "usage limit hit (session, reset time unknown): LIMIT session"


@pytest.mark.parametrize("hit, waits, unknown_waits, settings, then", [
    pytest.param(SESSION, 1, 0, SETTINGS, (None, f"{SESSION_PREFIX}; waiting is disabled (--max-limit-wait 0)"),
                 id="a cap of 0 with a known reset"),
    pytest.param(UNKNOWN, 1, 1, SETTINGS, (None, f"{UNKNOWN_PREFIX}; waiting is disabled (--max-limit-wait 0)"),
                 id="a cap of 0 with no reset"),
    pytest.param(SESSION, 6, 0, WAITING, (None, f"{SESSION_PREFIX}; the limit was still hit after 5 waits"),
                 id="the sixth hit escalates"),
    pytest.param(UNKNOWN, 6, 6, WAITING, (None, f"{UNKNOWN_PREFIX}; the limit was still hit after 5 waits"),
                 id="the sixth hit with no reset escalates"),
    pytest.param(SESSION, 5, 0, WAITING, (SESSION_RESET + timedelta(seconds=60), ""),
                 id="the fifth hit still waits"),
    pytest.param(UNKNOWN, 5, 5, WAITING, (NOW + timedelta(seconds=3600), ""), id="a hit with no reset waits an hour"),
    pytest.param(SESSION, 1, 0, WAITING, (SESSION_RESET + timedelta(seconds=60), ""),
                 id="a known reset within the cap is the reset plus 60 s"),
    pytest.param(WEEKLY, 1, 0, WAITING, (None, f"{WEEKLY_PREFIX}; that is 48.0h away, over --max-limit-wait 8h"),
                 id="a reset beyond the cap names the hours and the cap"),
    pytest.param(WEEKLY, 1, 0, replace(SETTINGS, max_limit_wait_hours=1.6),
                 (None, f"{WEEKLY_PREFIX}; that is 48.0h away, over --max-limit-wait 1.6h"), id="a cap of 1.6 is shown 1.6h"),
    pytest.param(LimitHit("session", NOW + timedelta(hours=8, seconds=-60), "LIMIT session"), 1, 0, WAITING,
                 (NOW + timedelta(hours=8), ""), id="a reset exactly at the cap still waits"),
    pytest.param(LimitHit("session", NOW + timedelta(hours=8), "LIMIT session"), 1, 0, WAITING,
                 (None, f"usage limit hit (session, resets at {(NOW + timedelta(hours=8)).isoformat()}): LIMIT session;"
                        " that is 8.0h away, over --max-limit-wait 8h"),
                 id="a reset whose margin crosses the cap escalates"),
    pytest.param(SESSION, 1, 0, replace(WAITING, limit_margin=0), (SESSION_RESET, ""), id="the margin comes from the settings"),
    pytest.param(UNKNOWN, 1, 1, replace(WAITING, unknown_reset_backoff=30), (NOW + timedelta(seconds=30), ""),
                 id="the backoff comes from the settings"),
    pytest.param(LimitHit("session", PAST_RESET, "LIMIT session"), 1, 0, WAITING, (PAST_RESET + timedelta(seconds=60), ""),
                 id="a reset already past is returned as it is"),
])
def test_limit_deadline(hit, waits, unknown_waits, settings, then):
    assert limit_deadline(hit, waits, unknown_waits, NOW, settings) == then


@pytest.mark.parametrize("cap, then", [
    pytest.param(2, 5 * (7200 + 60), id="a cap of 2h"),
    pytest.param(5, 5 * (18000.0 + 60.0), id="a cap of 5h"),
    pytest.param(0, 0.0, id="a cap of 0"),
    pytest.param(-1, 0.0, id="a negative cap"),
    pytest.param(0.1, 5 * (3600 + 60), id="a cap under the backoff uses the backoff"),
    pytest.param(1, 5 * (3600 + 60), id="a cap of one hour equals the backoff"),
])
def test_turn_allowance(cap, then):
    assert turn_allowance(replace(SETTINGS, max_limit_wait_hours=cap)) == then


def test_the_texts():
    until = SESSION_RESET + timedelta(seconds=60)

    assert (waiting_detail(until, "session"), INTERRUPTED_DETAIL, waited_warning("explore", 2, "weekly", until)) == (
        "waiting for usage limit reset at 2026-12-03T03:38:00+00:00 (session limit)",
        "usage-limit wait interrupted by a stop request",
        "phase 'explore': attempt 2 hit the weekly usage limit; waited until 2026-12-03T03:38:00+00:00 and dispatched"
        " again")
