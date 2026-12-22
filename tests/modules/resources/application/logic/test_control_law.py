from collections.abc import Callable
from functools import partial

import pytest

from tests.modules.resources.application.logic.sample_rows import calm, high, plain
from unlit.modules.resources.application.logic.control_law import is_calm, read_limits
from unlit.modules.resources.domain.host import HostFacts
from unlit.modules.resources.domain.limits import Ceilings, Costs, LimitChange, Reading
from unlit.modules.resources.domain.sample import RingRead, Sample

NOW = 100_000.0
FACTS = HostFacts(cores=8, ram_mb=16384, swap_mb=0)
COSTS = Costs(agent_mb=1024, gate_mb=2048)
CEILINGS = Ceilings(agent=8, gate=4)
RESERVE = 1638
NO_PSI = {"cpu_some10": None, "mem_some10": None, "mem_some60": None, "mem_full10": None, "io_some10": None}
NOTHING = {**NO_PSI, "load1": None, "mem_available_mb": None, "swap_used_mb": None}
FULL = partial(calm, running=(8, 4))
AGENTS_FULL = partial(calm, running=(8, 0))


def series(*makers: Callable[..., Sample]) -> list[Sample]:
    """One sample per maker, `seq` from 1 up, 15 s apart, the last at `NOW`."""
    last = len(makers)
    return [make(seq, NOW - 15.0 * (last - seq)) for seq, make in enumerate(makers, start=1)]


def read(*samples: Sample, now: float = NOW, ceilings: Ceilings = CEILINGS) -> Reading:
    """The reading of a ring holding `samples` as given, under the test machine."""
    return read_limits(RingRead(tuple(samples), False), now=now, ceilings=ceilings, facts=FACTS, costs=COSTS)


def raises(reading: Reading) -> list[tuple[int, str, int | None, int]]:
    """`(seq, kind, old, new)` of each `calm` change of `reading`."""
    return [(change.seq, change.kind, change.old, change.new) for change in reading.changes if change.reason == "calm"]


def test_an_empty_ring_is_the_floor_for_both_classes():
    reading = read()

    assert reading == Reading(agent=1, gate=1, state="empty", changes=(), newest=None)
    assert (reading.of("agent"), reading.of("gate")) == (1, 1)
    assert Reading(agent=3, gate=2, state="live", changes=(), newest=None).of("gate") == 2


@pytest.mark.parametrize("make", [
    pytest.param(calm, id="calm"),
    pytest.param(plain, id="neither calm nor high"),
    pytest.param(high, id="high"),
])
def test_the_first_record_starts_each_class_at_one(make):
    first = make(7, NOW)

    reading = read(first)

    assert (reading.agent, reading.gate, reading.state, reading.newest) == (1, 1, "live", first)
    assert reading.changes == (
        LimitChange(7, "agent", None, 1, "start", first),
        LimitChange(7, "gate", None, 1, "start", first),
    )


def test_four_calm_records_with_the_class_full_raise_it_by_one():
    four = series(*[partial(calm, running=(1, 0))] * 4)

    reading = read(*four)

    assert (reading.agent, reading.gate) == (2, 1)
    assert reading.changes[-1] == LimitChange(4, "agent", 1, 2, "calm", four[-1])
    assert read(*series(*[partial(calm, running=(1, 0))] * 3)).agent == 1
    assert raises(read(*series(*[AGENTS_FULL] * 8))) == [(4, "agent", 1, 2), (8, "agent", 2, 3)]
    assert read(*series(*[AGENTS_FULL] * 12)).agent == 4
    assert read(*series(*[partial(calm, running=(1, 0))] * 8)).agent == 2


def test_calm_records_nobody_filled_raise_nothing():
    reading = read(*series(*[calm] * 8))

    assert (reading.agent, reading.gate) == (1, 1)
    assert [change.reason for change in reading.changes] == ["start", "start"]
    assert raises(read(*series(calm, calm, calm, calm, AGENTS_FULL))) == [(5, "agent", 1, 2)]


@pytest.mark.parametrize("breaker", [
    pytest.param(plain, id="neither calm nor high"),
    pytest.param(high, id="high memory"),
    pytest.param(partial(high, signal="cpu"), id="high cpu"),
    pytest.param(partial(high, signal="io"), id="high io"),
])
def test_a_record_that_is_neither_calm_nor_high_ends_the_calm_run(breaker):
    seven = series(FULL, FULL, FULL, partial(breaker, running=(8, 4)), FULL, FULL, FULL)

    assert read(*seven).agent == 1
    assert raises(read(*series(FULL, FULL, FULL, partial(breaker, running=(8, 4)), FULL, FULL, FULL, FULL))) == [
        (8, "agent", 1, 2), (8, "gate", 1, 2),
    ]
    assert read(*series(FULL, FULL, FULL, breaker, calm, calm, calm, calm)).agent == 1


def test_the_limit_never_passes_the_ceiling():
    sixteen = series(*[FULL] * 16)

    capped = read(*sixteen, ceilings=Ceilings(agent=2, gate=1))

    assert (capped.agent, capped.gate) == (2, 1)
    assert raises(capped) == [(4, "agent", 1, 2)]
    assert raises(read(*sixteen, ceilings=Ceilings(agent=1, gate=1))) == []


def test_a_raise_needs_memory_for_one_more_step_at_its_cost():
    short = read(*series(*[partial(FULL, mem_available_mb=RESERVE + 1024 - 1)] * 4))
    enough = read(*series(*[partial(FULL, mem_available_mb=RESERVE + 1024)] * 4))

    assert (short.agent, short.gate) == (1, 1)
    assert (enough.agent, enough.gate) == (2, 1)
    assert is_calm(calm(1, NOW, mem_available_mb=RESERVE + 1024), "agent", FACTS, COSTS)
    assert not is_calm(calm(1, NOW, mem_available_mb=RESERVE + 1024), "gate", FACTS, COSTS)
    assert is_calm(calm(1, NOW, mem_available_mb=RESERVE + 2048), "gate", FACTS, COSTS)


def test_the_two_classes_are_raised_apart():
    agents_only = read(*series(*[AGENTS_FULL] * 4))
    io_busy = read(*series(*[partial(FULL, io_some10=20.0)] * 4))

    assert (agents_only.agent, agents_only.gate) == (2, 1)
    assert (io_busy.agent, io_busy.gate) == (1, 1)


def test_a_newest_record_older_than_two_minutes_is_stale_and_holds():
    four = series(*[FULL] * 4)
    fresh = read(*four)

    stale = read(*four, now=NOW + 121.0)

    assert (fresh.agent, fresh.gate, fresh.state) == (2, 2, "live")
    assert (stale.agent, stale.gate, stale.changes, stale.state) == (fresh.agent, fresh.gate, fresh.changes, "stale")
    assert read(*four, now=NOW + 120.0).state == "live"


def test_records_in_the_future_or_older_than_two_hours_do_not_count():
    kept = calm(2, NOW)

    only_kept = read(calm(1, NOW + 61.0), kept, calm(3, NOW - 7201.0))

    assert (only_kept.newest, [change.seq for change in only_kept.changes]) == (kept, [2, 2])
    assert read(calm(1, NOW + 61.0), calm(2, NOW - 7201.0)).state == "empty"
    assert (read(calm(1, NOW + 60.0)).state, read(calm(1, NOW - 7200.0)).state) == ("live", "stale")
    backwards = [plain(1, NOW - 60.0, running=(8, 4))] + [FULL(seq, NOW - 15.0 * (5 - seq)) for seq in range(2, 6)]
    by_seq = read(*reversed(backwards))
    assert raises(by_seq) == [(5, "agent", 1, 2), (5, "gate", 1, 2)]
    assert (by_seq.newest, by_seq.state) == (backwards[-1], "live")


@pytest.mark.parametrize("load, agent", [
    pytest.param({"load1": 6.3}, 2, id="0.79 per CPU raises"),
    pytest.param({"load1": 6.4}, 1, id="0.8 per CPU holds"),
    pytest.param({"load1": 6.3, "mem_available_mb": RESERVE + 1024 - 1}, 1, id="memory below the reserve and cost holds"),
    pytest.param({"load1": 100.0, "cpu_some10": 10.0}, 2, id="the load is ignored when the cpu pressure reads"),
])
def test_without_pressure_values_the_load_and_the_memory_decide(load, agent):
    assert read(*series(*[partial(AGENTS_FULL, **{**NO_PSI, **load})] * 4)).agent == agent


@pytest.mark.parametrize("field, value", [
    pytest.param("mem_some10", 2.0, id="memory some avg10 at 2"),
    pytest.param("mem_some60", 2.0, id="memory some avg60 at 2"),
    pytest.param("mem_full10", 1.0, id="memory full avg10 at 1"),
    pytest.param("io_some10", 15.0, id="io at 15"),
    pytest.param("cpu_some10", 50.0, id="cpu at 50"),
])
def test_each_pressure_at_its_threshold_is_not_calm(field, value):
    assert not is_calm(calm(1, NOW, **{field: value}), "agent", FACTS, COSTS)
    assert is_calm(calm(1, NOW, **{field: value - 0.1}), "agent", FACTS, COSTS)


def test_a_record_with_no_readable_value_is_not_calm():
    empty = FULL(1, NOW, **NOTHING)

    assert (is_calm(empty, "agent", FACTS, COSTS), is_calm(empty, "gate", FACTS, COSTS)) == (False, False)
    assert raises(read(*series(*[partial(FULL, **NOTHING)] * 4))) == []
