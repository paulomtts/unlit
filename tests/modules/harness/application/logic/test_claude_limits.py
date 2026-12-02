"""The usage-limit parser over the exact lines real `claude` runs logged (2026-10-05 to 2026-10-07)."""
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from unlit.kernel.limits import LimitHit
from unlit.modules.harness.application.logic.claude_limits import parse_limit

SP = ZoneInfo("America/Sao_Paulo")
NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=SP)


def _utc(year: int, month: int, day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=UTC)


@pytest.mark.parametrize("line, kind, resets_at", [
    pytest.param("You've hit your session limit · resets 10pm (America/Sao_Paulo)", "session", _utc(2026, 10, 8, 1),
                 id="10pm-tonight"),
    pytest.param("You've hit your session limit · resets 2:30pm (America/Sao_Paulo)", "session", _utc(2026, 10, 7, 17, 30),
                 id="2-30pm-today"),
    pytest.param("You've hit your session limit · resets 7:30pm (America/Sao_Paulo)", "session", _utc(2026, 10, 7, 22, 30),
                 id="7-30pm-today"),
    pytest.param("You've hit your session limit · resets 12pm (America/Sao_Paulo)", "session", _utc(2026, 10, 8, 15),
                 id="12pm-is-noon-tomorrow"),
    pytest.param("You've hit your weekly limit · resets Oct 9, 8pm (America/Sao_Paulo)", "weekly", _utc(2026, 10, 9, 23),
                 id="weekly-with-a-date"),
    pytest.param("You’ve hit your session limit · resets 10pm (America/Sao_Paulo)", "session", _utc(2026, 10, 8, 1),
                 id="curly-apostrophe"),
    pytest.param("You've hit your session limit · resets 10pm (UTC)", "session", _utc(2026, 10, 7, 22), id="utc-zone"),
])
def test_the_real_lines(line, kind, resets_at):
    assert parse_limit(line + "\n", NOON_ISH) == LimitHit(kind, resets_at, line)


def test_a_reset_time_already_past_today_means_tomorrow():
    late = datetime(2026, 10, 7, 23, 30, tzinfo=SP)

    midnight = parse_limit("You've hit your session limit · resets 12am (America/Sao_Paulo)", late)
    passed = parse_limit("You've hit your session limit · resets 11pm (America/Sao_Paulo)", late)
    tonight = parse_limit("You've hit your session limit · resets 11:45pm (America/Sao_Paulo)", late)

    assert midnight is not None and midnight.resets_at == _utc(2026, 10, 8, 3)
    assert passed is not None and passed.resets_at == _utc(2026, 10, 9, 2)
    assert tonight is not None and tonight.resets_at == _utc(2026, 10, 8, 2, 45)


def test_the_anchor_is_read_in_the_named_zone_not_utc():
    """01:00Z on Oct 8 is still Oct 7 22:00 in Sao Paulo, so `11pm` is tonight."""
    anchor = datetime(2026, 10, 8, 1, 0, tzinfo=UTC)

    hit = parse_limit("You've hit your session limit · resets 11pm (America/Sao_Paulo)", anchor)

    assert hit is not None and hit.resets_at == _utc(2026, 10, 8, 2)


def test_a_date_already_past_this_year_means_next_year():
    anchor = datetime(2026, 12, 30, 12, 0, tzinfo=SP)

    hit = parse_limit("You've hit your weekly limit · resets Jan 2, 8am (America/Sao_Paulo)", anchor)

    assert hit is not None and hit.resets_at == _utc(2027, 1, 2, 11)


@pytest.mark.parametrize("line", [
    pytest.param("You've hit your session limit · resets 10pm (Mars/Olympus_Mons)", id="unknown-zone"),
    pytest.param("You've hit your session limit · resets 10pm", id="no-zone"),
    pytest.param("You've hit your session limit", id="no-resets"),
    pytest.param("You've hit your session limit · resets soon (America/Sao_Paulo)", id="no-time"),
    pytest.param("You've hit your session limit · resets 25pm (America/Sao_Paulo)", id="hour-out-of-range"),
    pytest.param("You've hit your weekly limit · resets Foo 9, 8pm (America/Sao_Paulo)", id="unknown-month"),
    pytest.param("You've hit your weekly limit · resets Feb 30, 8pm (America/Sao_Paulo)", id="no-such-date"),
])
def test_an_unusable_reset_is_a_hit_with_no_time(line):
    hit = parse_limit(line, NOON_ISH)

    assert hit is not None and hit.resets_at is None


@pytest.mark.parametrize("text", [
    pytest.param("", id="empty"),
    pytest.param("garbage\n\x00\x01 resets 10pm (America/Sao_Paulo)", id="garbage"),
    pytest.param("The plan stopped on \"You've hit your session limit\" earlier.", id="quoted-in-prose"),
    pytest.param("I've written the result file. You've hit your session limit · resets 10pm (UTC)", id="mid-line"),
    pytest.param("Permission allow rule: Write(.claude/**) is not matched", id="unrelated-line"),
])
def test_text_that_is_not_the_limit_line_is_none(text):
    assert parse_limit(text, NOON_ISH) is None


def test_the_limit_line_among_other_output_is_found_and_the_last_one_wins():
    text = (
        "Permission allow rule (settings.json): Write(.claude/**) is not matched\n"
        "You've hit your session limit · resets 2:30pm (America/Sao_Paulo)\n"
        "You've hit your weekly limit · resets Oct 9, 8pm (America/Sao_Paulo)\n"
    )

    hit = parse_limit(text, NOON_ISH)

    assert hit is not None and hit.kind == "weekly"


def test_a_limit_of_another_kind_is_reported_as_other():
    hit = parse_limit("You've hit your Opus limit · resets 10pm (UTC)", NOON_ISH)

    assert hit is not None and (hit.kind, hit.resets_at) == ("other", _utc(2026, 10, 7, 22))


def test_a_raw_line_keeps_its_text_stripped_of_surrounding_whitespace():
    line = "You've hit your session limit · resets 10pm (UTC)"

    assert parse_limit("   " + line + "  \t\n", NOON_ISH) == LimitHit("session", _utc(2026, 10, 7, 22), line)
