from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Literal

from unlit.modules.resources.domain.host import HostFacts
from unlit.modules.resources.domain.limits import Ceilings, Costs, LimitChange, Reading, SlotKind
from unlit.modules.resources.domain.sample import RingRead, Sample

STALE_SECONDS = 120.0
"""A newest sample more than this many seconds before `now` makes the reading `stale`."""

MAX_AGE_SECONDS = 7200.0
"""A sample more than this many seconds before `now` does not count."""

FUTURE_SLACK_SECONDS = 60.0
"""A sample more than this many seconds after `now` does not count."""

FLOOR = 1
"""The lowest limit of any class."""

START_RAISE_RECORDS = 4
"""The calm samples in a row, with the class full in one of them, that raise its limit by one."""

RAISE_RECORDS = 12
"""The calm samples in a row that raise a class once it was cut in the replay."""

COOLDOWN_RECORDS = 20
"""The samples after a cut in which the class is not raised."""

CUT_PAUSE_RECORDS = 4
"""The samples after a cut in which the class is not cut again."""

BREAK_SECONDS = 120.0
"""Two neighbouring samples more than this many seconds apart are a break."""

MEMORY_SOME_CALM = 2.0
"""Calm needs the memory PSI `some avg10` and `some avg60` below this."""

MEMORY_FULL_CALM = 1.0
"""Calm needs the memory PSI `full avg10` below this."""

MEMORY_SOME_HIGH = 10.0
"""The memory PSI `some avg10` at or above this is high."""

MEMORY_FULL_HIGH = 5.0
"""The memory PSI `full avg10` at or above this is high."""

SWAP_RECORDS = 4
"""Swap growth is measured against the sample this many before."""

SWAP_HIGH_MB = 256
"""Swap growth in MiB at or above this is high."""

SWAP_CALM_MB = 64
"""Calm needs a known swap growth in MiB below this."""

IO_CALM = 15.0
"""Calm needs the IO PSI `some avg10` below this."""

IO_HIGH = 40.0
"""The IO PSI `some avg10` at or above this is high."""

CPU_CALM = 50.0
"""Calm needs the CPU PSI `some avg10` below this."""

CPU_HIGH = 80.0
"""The CPU PSI `some avg10` at or above this is high."""

LOAD_CALM = 0.8
"""Calm needs the one-minute load per CPU below this when the CPU PSI cannot be read."""

LOAD_HIGH = 1.5
"""The one-minute load per CPU at or above this is high when the CPU PSI cannot be read."""

RESERVE_MIN_MB = 1024
"""The least memory in MiB kept free beside the cost of one more step."""

RESERVE_SHARE = 10
"""The memory kept free is at least the machine's memory divided by this."""

KINDS: tuple[SlotKind, ...] = ("agent", "gate")
"""The classes in the order their changes are listed at the same `seq`."""


def _below(value: float | None, threshold: float) -> bool:
    return value is None or value < threshold


def _at_least(value: float | None, threshold: float) -> bool:
    return value is not None and value >= threshold


def reserve(facts: HostFacts) -> int:
    """The memory in MiB kept free beside the cost of one more step on the machine `facts`:
    `max(RESERVE_MIN_MB, facts.ram_mb // RESERVE_SHARE)`."""
    return max(RESERVE_MIN_MB, facts.ram_mb // RESERVE_SHARE)


def is_calm(sample: Sample, kind: SlotKind, facts: HostFacts, costs: Costs) -> bool:
    """`True` exactly when `sample` has at least one readable value and every readable signal is calm for `kind`:
    memory PSI `some avg10` and `some avg60` below `MEMORY_SOME_CALM` and `full avg10` below `MEMORY_FULL_CALM`;
    available memory at least `max(RESERVE_MIN_MB, ram_mb // RESERVE_SHARE) + costs.of(kind)`; IO PSI below
    `IO_CALM`; CPU PSI below `CPU_CALM`; and, only when the CPU PSI is `None`, `load1 / cores` below `LOAD_CALM`.
    A `None` value skips its rule."""
    load = sample.load
    if not load.readable:
        return False
    memory = load.mem_available_mb is None or load.mem_available_mb >= reserve(facts) + costs.of(kind)
    per_core = load.cpu_some10 is not None or load.load1 is None or load.load1 / facts.cores < LOAD_CALM
    return (
        _below(load.mem_some10, MEMORY_SOME_CALM)
        and _below(load.mem_some60, MEMORY_SOME_CALM)
        and _below(load.mem_full10, MEMORY_FULL_CALM)
        and memory
        and _below(load.io_some10, IO_CALM)
        and _below(load.cpu_some10, CPU_CALM)
        and per_core
    )


def _swap_growth(sample: Sample, earlier: Sequence[Sample]) -> int | None:
    if len(earlier) < SWAP_RECORDS:
        return None
    used, before = sample.load.swap_used_mb, earlier[-SWAP_RECORDS].load.swap_used_mb
    return None if used is None or before is None else used - before


def high_reason(sample: Sample, earlier: Sequence[Sample], kind: SlotKind, facts: HostFacts) -> str | None:
    """The reason `sample` is high for `kind`, or `None`. `earlier` is the samples before `sample`, oldest first; only
    its last `SWAP_RECORDS` are read. The rows, in this order, the first that holds and cuts `kind` answering:
    `"memory pressure"` (memory PSI `some avg10` at least `MEMORY_SOME_HIGH` or `full avg10` at least
    `MEMORY_FULL_HIGH`), `"low memory"` (available memory below `max(RESERVE_MIN_MB, ram_mb // RESERVE_SHARE)`) and
    `"swapping"` (swap growth over the `SWAP_RECORDS` samples before at least `SWAP_HIGH_MB`), which cut both
    classes; `"io pressure"` (IO PSI at least `IO_HIGH`), `"cpu pressure"` (CPU PSI at least `CPU_HIGH`) and
    `"load"` (`load1 / cores` at least `LOAD_HIGH`, only when the CPU PSI is `None`), which cut only `gate`. A `None`
    value skips its rule; the swap growth is unknown, and its rule skipped, when `earlier` holds fewer than
    `SWAP_RECORDS` samples."""
    load = sample.load
    growth = _swap_growth(sample, earlier)
    rows: tuple[tuple[str, bool, tuple[SlotKind, ...]], ...] = (
        ("memory pressure", _at_least(load.mem_some10, MEMORY_SOME_HIGH) or _at_least(load.mem_full10, MEMORY_FULL_HIGH), KINDS),
        ("low memory", load.mem_available_mb is not None and load.mem_available_mb < reserve(facts), KINDS),
        ("swapping", growth is not None and growth >= SWAP_HIGH_MB, KINDS),
        ("io pressure", _at_least(load.io_some10, IO_HIGH), ("gate",)),
        ("cpu pressure", _at_least(load.cpu_some10, CPU_HIGH), ("gate",)),
        ("load", load.cpu_some10 is None and load.load1 is not None and load.load1 / facts.cores >= LOAD_HIGH, ("gate",)),
    )
    return next((reason for reason, holds, cuts in rows if holds and kind in cuts), None)


def _counts(sample: Sample, now: float) -> bool:
    return now - MAX_AGE_SECONDS <= sample.at <= now + FUTURE_SLACK_SECONDS


def _running(sample: Sample, kind: SlotKind) -> int:
    return sample.agents_running if kind == "agent" else sample.gates_running


def _is_break(before: Sample, sample: Sample) -> bool:
    return sample.at - before.at > BREAK_SECONDS or sample.at < before.at


@dataclass(frozen=True)
class _Law:
    kind: SlotKind
    ceiling: int
    limit: int = FLOOR
    run: int = 0
    full: bool = False
    last_cut: int | None = None


def _within(law: _Law, position: int, records: int) -> bool:
    return law.last_cut is not None and position - law.last_cut <= records


def _step(law: _Law, sample: Sample, position: int, reason: str | None, calm: bool) -> tuple[_Law, LimitChange | None]:
    running = _running(sample, law.kind)
    cut = max(FLOOR, min(law.limit, running) // 2)
    if reason is not None and not _within(law, position, CUT_PAUSE_RECORDS) and cut < law.limit:
        change = LimitChange(sample.seq, law.kind, law.limit, cut, reason, sample)
        return replace(law, limit=cut, run=0, full=False, last_cut=position), change
    if not calm:
        return replace(law, run=0, full=False), None
    counted = replace(law, run=law.run + 1, full=law.full or running >= law.limit)
    needed = START_RAISE_RECORDS if law.last_cut is None else RAISE_RECORDS
    if counted.run < needed or not counted.full or _within(law, position, COOLDOWN_RECORDS) or law.limit >= law.ceiling:
        return counted, None
    change = LimitChange(sample.seq, law.kind, law.limit, law.limit + 1, "calm", sample)
    return replace(law, limit=law.limit + 1, run=0, full=False), change


def _replay(counted: list[Sample], ceilings: Ceilings, facts: HostFacts, costs: Costs) -> tuple[dict[SlotKind, _Law], list[LimitChange]]:
    first = counted[0]
    laws = {kind: _Law(kind, ceilings.of(kind)) for kind in KINDS}
    changes = [LimitChange(first.seq, kind, None, FLOOR, "start", first) for kind in KINDS]
    earlier: list[Sample] = []
    for position, sample in enumerate(counted):
        if position and _is_break(counted[position - 1], sample):
            earlier = [sample]
            laws = {kind: replace(law, run=0, full=False) for kind, law in laws.items()}
            continue
        growth = _swap_growth(sample, earlier)
        for kind in KINDS:
            calm = is_calm(sample, kind, facts, costs) and (growth is None or growth < SWAP_CALM_MB)
            laws[kind], change = _step(laws[kind], sample, position, high_reason(sample, earlier, kind, facts), calm)
            if change is not None:
                changes.append(change)
        earlier.append(sample)
    return laws, changes


def read_limits(ring: RingRead, *, now: float, ceilings: Ceilings, facts: HostFacts, costs: Costs) -> Reading:
    """The limits replayed from the samples of `ring` that count (`at` from `now - MAX_AGE_SECONDS` to
    `now + FUTURE_SLACK_SECONDS`, both included), in ascending `seq` order; every count is in samples, never in
    seconds. No sample counts: `FLOOR` for both classes, no change, state `damaged` when `ring.damaged` and `empty`
    otherwise. Otherwise each class starts at `FLOOR` at the first sample, and then at each sample:

    - the sample after a break (more than `BREAK_SECONDS` after the one before it, or before it in time) holds: no
      cut, no raise, and the calm count starts again;
    - a sample high for the class (`high_reason`, the swap growth measured only within samples since the last break)
      cuts it to `max(FLOOR, min(limit, running) // 2)`, with the high reason, when that is below the limit and the
      class is not within `CUT_PAUSE_RECORDS` samples after its last cut;
    - a sample calm for the class (`is_calm`, and a known swap growth below `SWAP_CALM_MB`) counts toward a raise by
      one, never past its ceiling, once the class was full (running at least its limit) in one of them, at the
      `START_RAISE_RECORDS`-th calm sample in a row, or the `RAISE_RECORDS`-th once the class was cut, and never
      within `COOLDOWN_RECORDS` samples after its last cut;
    - a cut, a raise and any sample neither cutting nor calm start the calm count again.

    When `ring.damaged`, both limits are `FLOOR`, the state is `damaged`, and the only changes are one `"ring damaged"`
    change at the newest sample for each class whose replayed limit is above `FLOOR`. Otherwise the state is `stale`
    when the newest sample (highest `seq`) is more than `STALE_SECONDS` before `now`, `live` otherwise. The same
    `ring` and arguments always give the same reading."""
    counted = sorted((sample for sample in ring.samples if _counts(sample, now)), key=lambda sample: sample.seq)
    if not counted:
        return Reading(agent=FLOOR, gate=FLOOR, state="damaged" if ring.damaged else "empty", changes=(), newest=None)
    laws, changes = _replay(counted, ceilings, facts, costs)
    newest = counted[-1]
    if ring.damaged:
        dropped = tuple(
            LimitChange(newest.seq, kind, law.limit, FLOOR, "ring damaged", newest) for kind, law in laws.items() if law.limit > FLOOR
        )
        return Reading(agent=FLOOR, gate=FLOOR, state="damaged", changes=dropped, newest=newest)
    state: Literal["live", "stale"] = "stale" if newest.at < now - STALE_SECONDS else "live"
    return Reading(agent=laws["agent"].limit, gate=laws["gate"].limit, state=state, changes=tuple(changes), newest=newest)
