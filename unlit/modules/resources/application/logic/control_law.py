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

MEMORY_SOME_CALM = 2.0
"""Calm needs the memory PSI `some avg10` and `some avg60` below this."""

MEMORY_FULL_CALM = 1.0
"""Calm needs the memory PSI `full avg10` below this."""

IO_CALM = 15.0
"""Calm needs the IO PSI `some avg10` below this."""

CPU_CALM = 50.0
"""Calm needs the CPU PSI `some avg10` below this."""

LOAD_CALM = 0.8
"""Calm needs the one-minute load per CPU below this when the CPU PSI cannot be read."""

RESERVE_MIN_MB = 1024
"""The least memory in MiB kept free beside the cost of one more step."""

RESERVE_SHARE = 10
"""The memory kept free is at least the machine's memory divided by this."""

KINDS: tuple[SlotKind, ...] = ("agent", "gate")
"""The classes in the order their changes are listed at the same `seq`."""


def _below(value: float | None, threshold: float) -> bool:
    return value is None or value < threshold


def is_calm(sample: Sample, kind: SlotKind, facts: HostFacts, costs: Costs) -> bool:
    """`True` exactly when `sample` has at least one readable value and every readable signal is calm for `kind`:
    memory PSI `some avg10` and `some avg60` below `MEMORY_SOME_CALM` and `full avg10` below `MEMORY_FULL_CALM`;
    available memory at least `max(RESERVE_MIN_MB, ram_mb // RESERVE_SHARE) + costs.of(kind)`; IO PSI below
    `IO_CALM`; CPU PSI below `CPU_CALM`; and, only when the CPU PSI is `None`, `load1 / cores` below `LOAD_CALM`.
    A `None` value skips its rule."""
    load = sample.load
    if not load.readable:
        return False
    reserve = max(RESERVE_MIN_MB, facts.ram_mb // RESERVE_SHARE)
    memory = load.mem_available_mb is None or load.mem_available_mb >= reserve + costs.of(kind)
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


def _counts(sample: Sample, now: float) -> bool:
    return now - MAX_AGE_SECONDS <= sample.at <= now + FUTURE_SLACK_SECONDS


def _running(sample: Sample, kind: SlotKind) -> int:
    return sample.agents_running if kind == "agent" else sample.gates_running


def read_limits(ring: RingRead, *, now: float, ceilings: Ceilings, facts: HostFacts, costs: Costs) -> Reading:
    """The limits replayed from the samples of `ring` that count (`at` from `now - MAX_AGE_SECONDS` to
    `now + FUTURE_SLACK_SECONDS`, both included), in ascending `seq` order. No sample counts: `FLOOR` for both
    classes, state `empty`. Otherwise each class starts at `FLOOR` at the first sample, and goes up by one, never
    past its ceiling, at the `START_RAISE_RECORDS`-th calm sample in a row once it was full (running at least its
    limit) in one of them; the count starts again after each raise and at every sample that is not calm. The state
    is `stale` when the newest sample (highest `seq`) is more than `STALE_SECONDS` before `now`, `live` otherwise.
    The same `ring` and arguments always give the same reading."""
    counted = sorted((sample for sample in ring.samples if _counts(sample, now)), key=lambda sample: sample.seq)
    if not counted:
        return Reading(agent=FLOOR, gate=FLOOR, state="empty", changes=(), newest=None)
    first = counted[0]
    limits = dict.fromkeys(KINDS, FLOOR)
    runs = dict.fromkeys(KINDS, 0)
    full = dict.fromkeys(KINDS, False)
    changes = [LimitChange(first.seq, kind, None, FLOOR, "start", first) for kind in KINDS]
    for sample in counted:
        for kind in KINDS:
            if not is_calm(sample, kind, facts, costs):
                runs[kind], full[kind] = 0, False
                continue
            runs[kind] += 1
            full[kind] = full[kind] or _running(sample, kind) >= limits[kind]
            if runs[kind] >= START_RAISE_RECORDS and full[kind] and limits[kind] < ceilings.of(kind):
                changes.append(LimitChange(sample.seq, kind, limits[kind], limits[kind] + 1, "calm", sample))
                limits[kind] += 1
                runs[kind], full[kind] = 0, False
    newest = counted[-1]
    state: Literal["live", "stale"] = "stale" if newest.at < now - STALE_SECONDS else "live"
    return Reading(agent=limits["agent"], gate=limits["gate"], state=state, changes=tuple(changes), newest=newest)
