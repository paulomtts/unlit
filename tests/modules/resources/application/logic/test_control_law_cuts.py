from collections.abc import Callable
from functools import partial

import pytest

from tests.modules.resources.application.logic.sample_rows import calm, high, plain
from unlit.modules.resources.application.logic.control_law import high_reason, read_limits
from unlit.modules.resources.domain.host import HostFacts
from unlit.modules.resources.domain.limits import Ceilings, Costs, LimitChange, Reading
from unlit.modules.resources.domain.sample import RingRead, Sample

NOW = 100_000.0
FACTS = HostFacts(cores=8, ram_mb=16384, swap_mb=0)
COSTS = Costs(agent_mb=1024, gate_mb=2048)
CEILINGS = Ceilings(agent=8, gate=4)
RESERVE = 1638
NO_PSI = {"cpu_some10": None, "mem_some10": None, "mem_some60": None, "mem_full10": None, "io_some10": None}
FULL = partial(calm, running=(8, 4))
AGENTS_FULL = partial(calm, running=(8, 0))
HALF = partial(calm, running=(4, 4))
FOUR_BY_FOUR = [(15.0, FULL)] * 12
EIGHT_AGENTS = [(15.0, AGENTS_FULL)] * 28


def series(*makers: Callable[..., Sample]) -> list[Sample]:
    """One sample per maker, `seq` from 1 up, 15 s apart, the last at `NOW`."""
    last = len(makers)
    return [make(seq, NOW - 15.0 * (last - seq)) for seq, make in enumerate(makers, start=1)]


def timed(*steps: tuple[float, Callable[..., Sample]]) -> list[Sample]:
    """One sample per `(gap, maker)`, `seq` from 1 up, each `gap` seconds after the sample before it (the first gap is
    not read), the last at `NOW`."""
    at = NOW - sum(gap for gap, _ in steps[1:])
    samples = []
    for seq, (gap, make) in enumerate(steps, start=1):
        at += gap if seq > 1 else 0.0
        samples.append(make(seq, at))
    return samples


def read(*samples: Sample, now: float = NOW, ceilings: Ceilings = CEILINGS, damaged: bool = False) -> Reading:
    """The reading of a ring holding `samples` as given, under the test machine."""
    return read_limits(RingRead(tuple(samples), damaged), now=now, ceilings=ceilings, facts=FACTS, costs=COSTS)


def raises(reading: Reading) -> list[tuple[int, str, int | None, int]]:
    """`(seq, kind, old, new)` of each `calm` change of `reading`."""
    return [(change.seq, change.kind, change.old, change.new) for change in reading.changes if change.reason == "calm"]


def cuts(reading: Reading) -> list[tuple[int, str, int | None, int, str]]:
    """`(seq, kind, old, new, reason)` of each change of `reading` that is neither `start` nor `calm`."""
    return [
        (change.seq, change.kind, change.old, change.new, change.reason)
        for change in reading.changes
        if change.reason not in ("start", "calm")
    ]


def test_memory_pressure_halves_what_ran_in_both_classes():
    ring = timed(*FOUR_BY_FOUR, (15.0, partial(high, running=(4, 4))))

    reading = read(*ring)

    assert (read(*ring[:12]).agent, read(*ring[:12]).gate) == (4, 4)
    assert (reading.agent, reading.gate) == (2, 2)
    assert reading.changes[-2:] == (
        LimitChange(13, "agent", 4, 2, "memory pressure", ring[-1]),
        LimitChange(13, "gate", 4, 2, "memory pressure", ring[-1]),
    )
    few_ran = read(*timed(*EIGHT_AGENTS, (15.0, partial(high, running=(2, 0)))))
    assert read(*timed(*EIGHT_AGENTS)).agent == 8
    assert (few_ran.agent, few_ran.gate, cuts(few_ran)) == (1, 1, [(29, "agent", 8, 1, "memory pressure")])
    assert cuts(read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, mem_full10=5.0))))) == [
        (13, "agent", 4, 2, "memory pressure"), (13, "gate", 4, 2, "memory pressure"),
    ]
    below = read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, mem_some10=9.9, mem_full10=4.9))))
    assert (below.agent, below.gate, cuts(below)) == (4, 4, [])


@pytest.mark.parametrize("load, reason", [
    pytest.param({"cpu_some10": 80.0}, "cpu pressure", id="cpu at 80"),
    pytest.param({"io_some10": 40.0}, "io pressure", id="io at 40"),
    pytest.param({**NO_PSI, "load1": 12.0}, "load", id="1.5 per CPU without pressure values"),
    pytest.param({"cpu_some10": 79.9}, None, id="cpu at 79.9"),
    pytest.param({"load1": 100.0, "cpu_some10": 10.0}, None, id="the load is ignored when the cpu pressure reads"),
])
def test_cpu_and_io_pressure_cut_the_gates_and_leave_the_agents(load, reason):
    reading = read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, **load))))

    assert reading.agent == 4
    assert (reading.gate, cuts(reading)) == ((2, [(13, "gate", 4, 2, reason)]) if reason else (4, []))
    both = calm(1, NOW, mem_some10=12.0, cpu_some10=90.0)
    assert (high_reason(both, [], "agent", FACTS), high_reason(both, [], "gate", FACTS)) == ("memory pressure",) * 2
    cpu = high(1, NOW, signal="cpu")
    assert (high_reason(cpu, [], "agent", FACTS), high_reason(cpu, [], "gate", FACTS)) == (None, "cpu pressure")


def test_a_cut_is_never_below_one():
    from_two = read(*timed(*[(15.0, FULL)] * 4, (15.0, partial(high, running=(1, 1)))))
    from_three = read(*timed(*[(15.0, FULL)] * 8, (15.0, high)))

    assert cuts(from_two) == [(5, "agent", 2, 1, "memory pressure"), (5, "gate", 2, 1, "memory pressure")]
    assert cuts(from_three) == [(9, "agent", 3, 1, "memory pressure"), (9, "gate", 3, 1, "memory pressure")]
    at_floor = read(*series(FULL, partial(high, running=(8, 4)), FULL, FULL, FULL, FULL))
    assert (cuts(at_floor), raises(at_floor)) == ([], [(6, "agent", 1, 2), (6, "gate", 1, 2)])


def test_no_second_cut_for_four_records():
    reading = read(*timed(*EIGHT_AGENTS, *[(15.0, partial(high, running=(8, 0)))] * 5))

    assert (reading.agent, cuts(reading)) == (4, [(29, "agent", 8, 4, "memory pressure")])


def test_a_fifth_high_record_cuts_again():
    hot = partial(high, running=(8, 0))

    six = read(*timed(*EIGHT_AGENTS, *[(15.0, hot)] * 6))
    with_plain = read(*timed(*EIGHT_AGENTS, (15.0, hot), (15.0, plain), *[(15.0, hot)] * 4))

    assert (six.agent, cuts(six)) == (2, [(29, "agent", 8, 4, "memory pressure"), (34, "agent", 4, 2, "memory pressure")])
    assert cuts(with_plain) == cuts(six)


def test_no_raise_for_twenty_records_after_a_cut():
    cut = [(15.0, AGENTS_FULL)] * 12 + [(15.0, partial(high, running=(4, 0)))]

    twenty = read(*timed(*cut, *[(15.0, AGENTS_FULL)] * 20))
    twenty_one = read(*timed(*cut, *[(15.0, AGENTS_FULL)] * 21))

    assert (twenty.agent, raises(twenty)[-1][0], cuts(twenty)) == (2, 12, [(13, "agent", 4, 2, "memory pressure")])
    assert (twenty_one.agent, raises(twenty_one)[-1]) == (3, (34, "agent", 2, 3))


def test_after_a_cut_a_raise_needs_twelve_calm_records():
    cut = [(15.0, AGENTS_FULL)] * 12 + [(15.0, partial(high, running=(4, 0)))]

    eleven = read(*timed(*cut, *[(15.0, AGENTS_FULL)] * 32))
    twelve = read(*timed(*cut, *[(15.0, AGENTS_FULL)] * 33))

    assert (eleven.agent, raises(eleven)[-1]) == (3, (34, "agent", 2, 3))
    assert (twelve.agent, raises(twelve)[-1]) == (4, (46, "agent", 3, 4))
    assert [seq for seq, *_ in raises(read(*timed(*EIGHT_AGENTS)))] == [4, 8, 12, 16, 20, 24, 28]


def test_swap_that_grew_by_256_mb_over_four_records_cuts():
    grew = read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, swap_used_mb=256))))
    almost = read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, swap_used_mb=255))))

    assert (grew.agent, grew.gate) == (2, 2)
    assert cuts(grew) == [(13, "agent", 4, 2, "swapping"), (13, "gate", 4, 2, "swapping")]
    assert (almost.agent, almost.gate, cuts(almost)) == (4, 4, [])
    after_break = [*FOUR_BY_FOUR, (121.0, HALF), (15.0, HALF), (15.0, HALF), (15.0, partial(HALF, swap_used_mb=4096))]
    assert cuts(read(*timed(*after_break))) == []
    assert cuts(read(*timed(*after_break, (15.0, partial(HALF, swap_used_mb=8192)))))[0][4] == "swapping"
    unknown = [*[(15.0, FULL)] * 8, (15.0, partial(FULL, swap_used_mb=None)), *[(15.0, FULL)] * 3]
    assert cuts(read(*timed(*unknown, (15.0, partial(HALF, swap_used_mb=4096))))) == []
    assert cuts(read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, swap_used_mb=None))))) == []
    before = [(15.0, FULL)] * 7
    assert read(*timed(*before, (15.0, partial(FULL, swap_used_mb=63)))).agent == 3
    assert read(*timed(*before, (15.0, partial(FULL, swap_used_mb=64)))).agent == 2


def test_low_memory_cuts():
    short = read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, mem_available_mb=RESERVE - 1))))
    enough = read(*timed(*FOUR_BY_FOUR, (15.0, partial(HALF, mem_available_mb=RESERVE))))

    assert cuts(short) == [(13, "agent", 4, 2, "low memory"), (13, "gate", 4, 2, "low memory")]
    assert (enough.agent, enough.gate, cuts(enough), len(raises(enough))) == (4, 4, [], 6)


def test_a_gap_of_more_than_two_minutes_holds_the_limit_and_restarts_the_window():
    three = [(15.0, AGENTS_FULL)] * 3

    gap = read(*timed(*three, (121.0, AGENTS_FULL)))
    after = read(*timed(*three, (121.0, AGENTS_FULL), *[(15.0, AGENTS_FULL)] * 4))

    assert (gap.agent, read(*series(*[AGENTS_FULL] * 4)).agent) == (1, 2)
    assert raises(after) == [(8, "agent", 1, 2)]
    assert read(*timed(*three, (120.0, AGENTS_FULL))).agent == 2
    assert read(*timed(*three, (121.0, calm), *[(15.0, calm)] * 4)).agent == 1
    held = read(*timed(*FOUR_BY_FOUR, (121.0, partial(high, running=(4, 4)))))
    assert (held.agent, held.gate, cuts(held)) == (4, 4, [])
    next_high = read(*timed(*FOUR_BY_FOUR, (121.0, partial(high, running=(4, 4))), (15.0, partial(high, running=(4, 4)))))
    assert cuts(next_high) == [(14, "agent", 4, 2, "memory pressure"), (14, "gate", 4, 2, "memory pressure")]


def test_a_clock_set_back_holds_the_limit_for_one_window():
    eight = timed(*[(15.0, AGENTS_FULL)] * 3, (-45.0, AGENTS_FULL), *[(15.0, AGENTS_FULL)] * 4)

    reading = read(*eight)

    assert [read(*eight[:count]).agent for count in range(1, 8)] == [1] * 7
    assert raises(reading) == [(8, "agent", 1, 2)]
    assert read(*eight[:4]).newest == eight[3]
    assert read(*timed(*[(15.0, AGENTS_FULL)] * 3, (0.0, AGENTS_FULL))).agent == 2
    set_back = read(*timed(*FOUR_BY_FOUR, (-45.0, partial(high, running=(4, 4)))))
    assert (set_back.agent, set_back.gate, cuts(set_back)) == (4, 4, [])


def test_a_damaged_ring_is_the_floor_and_says_so():
    twelve = timed(*FOUR_BY_FOUR)
    newest = twelve[-1]

    reading = read(*twelve, damaged=True)

    assert reading == Reading(agent=1, gate=1, state="damaged", changes=(
        LimitChange(12, "agent", 4, 1, "ring damaged", newest),
        LimitChange(12, "gate", 4, 1, "ring damaged", newest),
    ), newest=newest)
    eight = timed(*[(15.0, AGENTS_FULL)] * 8)
    assert read(*eight, damaged=True).changes == (LimitChange(8, "agent", 3, 1, "ring damaged", eight[-1]),)
    cut = timed(*FOUR_BY_FOUR, (15.0, partial(high, running=(4, 4))))
    assert cuts(read(*cut, damaged=True)) == [(13, "agent", 2, 1, "ring damaged"), (13, "gate", 2, 1, "ring damaged")]
    assert read(calm(1, NOW), damaged=True) == Reading(agent=1, gate=1, state="damaged", changes=(), newest=calm(1, NOW))
    assert read(damaged=True) == Reading(agent=1, gate=1, state="damaged", changes=(), newest=None)
    assert read(*twelve, now=NOW + 121.0, damaged=True).state == "damaged"


def test_the_same_ring_gives_the_same_reading_twice():
    hot = partial(high, running=(4, 4))
    ring = timed(*FOUR_BY_FOUR, (15.0, hot), (15.0, hot), (121.0, FULL), *[(15.0, FULL)] * 3)

    for damaged in (False, True):
        assert read(*ring, damaged=damaged) == read(*ring, damaged=damaged)
        assert read(*reversed(ring), damaged=damaged) == read(*ring, damaged=damaged)
    assert cuts(read(*ring)) == [(13, "agent", 4, 2, "memory pressure"), (13, "gate", 4, 2, "memory pressure")]
