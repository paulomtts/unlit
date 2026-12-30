import contextlib
import threading
from dataclasses import asdict

from unlit.kernel.time import Clock
from unlit.modules.resources.application.logic.ceilings import ceilings
from unlit.modules.resources.application.logic.control_law import read_limits, reserve
from unlit.modules.resources.application.logic.resources_view import resources_view
from unlit.modules.resources.application.logic.slot_grant import slot_verdict
from unlit.modules.resources.application.ports.slot_files import SlotFiles
from unlit.modules.resources.application.services.line_service import LineService
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.application.services.sampler_service import SamplerService
from unlit.modules.resources.contract import ClaimSlot, LimitChanged, ReleaseSlot, SlotGranted, SlotReleased, SlotUnknown, SlotWithheld
from unlit.modules.resources.domain.errors import MachineConfigError, SlotLocksUnavailable
from unlit.modules.resources.domain.host import HostFacts
from unlit.modules.resources.domain.limits import Ceilings, Costs, LimitChange, Reading, SlotKind
from unlit.modules.resources.domain.sample import RingRead, Sample

NO_SLOT = 0
"""The hold of a claim granted while the governor is off: no slot was taken."""

UNCOUNTED = -1
"""The `running` of a claim withheld because another claim of the class holds its gate lock."""

FIRST_LOCAL_HOLD = -2
"""The hold of the first claim this service decides inside the process because a lock cannot be taken; each later
such hold is one lower."""


class GovernorService:
    def __init__(
        self, machine: MachineService, slots: SlotFiles, sampler: SamplerService, clock: Clock, governed: bool,
        line: LineService,
    ) -> None:
        self._machine = machine
        self._slots = slots
        self._sampler = sampler
        self._clock = clock
        self._governed = governed
        self._line = line
        self._lock = threading.Lock()
        self._reported = 0
        self._told: set[str] = set()
        self._local: dict[int, SlotKind] = {}
        self._next_local = FIRST_LOCAL_HOLD

    def claim(self, cmd: ClaimSlot) -> SlotGranted | SlotWithheld:
        """`SlotGranted(0)` when the governor is off, reading and locking nothing and touching no file of the line.
        Otherwise raises the `MachineConfigError` of `machine.config()` before any file is touched. The limit is the
        class's ceiling in `fixed` mode; in `adaptive` mode the machine is first sampled (`SamplerService.refresh`) and
        the limit is `read_limits` of the ring at the clock's now, or the ceiling when no sample counts and the load
        cannot be read. `cmd.place` is the claim's place in the line of its class: `None` for none (the line is neither
        read nor written), `NEW_PLACE` for a place to be given when the claim is refused, or a place an earlier
        `SlotWithheld` of this service answered (a number this service does not hold is taken as `NEW_PLACE`). A slot
        is kept when, under the class's gate lock, fewer slots than the limit are held machine-wide, the admission
        check passes (none held, or the newest counted sample's available memory unknown or at least `reserve(facts)`
        plus the class's cost), this process holds fewer than `cmd.ceiling` (any number for `None`) and the line lets
        the claim pass: `SlotGranted(hold)`, the place given up once the slot is held. The line holds a claim back
        while live places of its class stand ahead of its place, for at most `min(LINE_PATIENCE * ahead,
        LINE_PATIENCE_MAX)` asks in a row; the count starts again from 0 when the claim is refused for another reason
        or when the number ahead falls. Else `SlotWithheld(limit, running, reason, changes, place)`, the reason the
        first that holds of `"busy"` (the gate lock held elsewhere; `running` -1), `"limit"`, `"memory"`, `"project
        ceiling"`, `"line"`, and `place` the place to name at the next ask: the place the line gave or kept,
        `cmd.place` unchanged on `"busy"`, `None` when the claim named none or the line gave it up. A limit below the
        steps running withholds new claims only. In `adaptive` mode `changes` hold, in the ring's order, each change of
        the replay with a `seq` above the highest this service reported (from the start again when the ring's highest
        `seq` is below it), then, once per service, a `"no load reading"` change to the ceiling; `fixed` gives none.
        When a lock of the slots or the ring cannot be taken in `adaptive` mode the claim is decided in this process,
        without the line and raising nothing: granted with a negative hold, the place given up, while this service's
        in-process holds of the class are fewer than its ceiling and than `cmd.ceiling`, else `SlotWithheld(ceiling,
        in-process holds, "limit" | "project ceiling", place=cmd.place)`; the first such claim of this service carries
        one `"locks unavailable: <error>"` change to the ceiling. In `fixed` mode `SlotLocksUnavailable` is raised when
        the slots cannot be locked. No error of the line is raised: a line that cannot be used decides the claim as
        without it, and the reason of a withheld claim that names a place, while the line of its class has a fault,
        ends in `"; line fault: <error>"` (the line counts the plain reason). When the slots raise after the line gave
        the claim a new place, that place is given up, `cmd.place` is kept, and the error propagates."""
        if not self._governed:
            return SlotGranted(NO_SLOT)
        config = self._machine.config()
        facts = self._machine.facts()
        tops = ceilings(config, facts)
        if config.mode == "fixed":
            return self._take(cmd, tops.of(cmd.kind), False, ())
        return self._adaptive(cmd, tops, facts)

    def view(self) -> dict[str, object]:
        """`{"mode": "off"}` when the governor is off, reading nothing. Otherwise raises the `MachineConfigError` of
        `machine.config()` before anything else is read, and answers `resources_view` of the config's mode, the
        reading, the slots running of each class (counted without the gate lock over its ceiling, so possibly one too
        many while a claim runs, never one too few), the ceilings of that config on `machine.facts()`,
        `machine.costs()`, the config's `gate_nice`, `machine.load()` and those facts. The reading is `None` in `fixed`
        mode, where no ring is read or made, and `read_limits` of `SamplerService.read()` at the clock's now in
        `adaptive` mode. Appends no sample, keeps no slot, takes no gate lock and leaves the changes a later claim
        reports as they were. Raises `SlotLocksUnavailable` when the slots cannot be counted or the ring cannot be made
        or read."""
        if not self._governed:
            return {"mode": "off"}
        config = self._machine.config()
        facts = self._machine.facts()
        tops = ceilings(config, facts)
        costs = self._machine.costs()
        load = self._machine.load()
        running = {"agent": self._slots.running("agent", tops.agent), "gate": self._slots.running("gate", tops.gate)}
        reading = None
        if config.mode == "adaptive":
            now = self._clock.now().timestamp()
            reading = read_limits(self._sampler.read(), now=now, ceilings=tops, facts=facts, costs=costs)
        return resources_view(config.mode, reading, running, tops, costs, config.gate_nice, load, facts)

    def release(self, cmd: ReleaseSlot) -> SlotReleased | SlotUnknown:
        """`SlotReleased()` when the slot of `cmd.hold`, or the in-process hold `cmd.hold`, is given up, and
        `SlotUnknown(cmd.hold)`, changing nothing, for a hold this service did not give or has already released. In
        `adaptive` mode the machine is then sampled as `SamplerService.refresh` does; a broken machine file, `fixed`
        mode or a lock that cannot be taken skip it, and sampling never changes the answer or raises."""
        with self._lock:
            local = self._local.pop(cmd.hold, None) is not None
        released = local or self._slots.release(cmd.hold)
        self._sample_quietly()
        return SlotReleased() if released else SlotUnknown(cmd.hold)

    def _adaptive(self, cmd: ClaimSlot, tops: Ceilings, facts: HostFacts) -> SlotGranted | SlotWithheld:
        costs = self._machine.costs()
        changes: tuple[LimitChanged, ...] = ()
        try:
            ring = self._sampler.refresh()
            reading = read_limits(ring, now=self._clock.now().timestamp(), ceilings=tops, facts=facts, costs=costs)
            changes = self._news(ring, reading, facts, tops, costs)
            limit = reading.of(cmd.kind)
            if reading.newest is None and not self._machine.load().readable:
                limit = tops.of(cmd.kind)
                changes += self._once("no load reading", "no load reading", cmd.kind, facts, tops, costs)
            return self._take(cmd, limit, _short(reading.newest, cmd.kind, facts, costs), changes)
        except SlotLocksUnavailable as error:
            reason = f"locks unavailable: {error.text}"
            changes += self._once("locks unavailable", reason, cmd.kind, facts, tops, costs)
            return self._in_process(cmd, tops.of(cmd.kind), changes)

    def _take(self, cmd: ClaimSlot, limit: int, short: bool, changes: tuple[LimitChanged, ...]) -> SlotGranted | SlotWithheld:
        seen: list[tuple[str, int | None]] = []

        def decide(running: int) -> bool:
            ahead, passes = self._line.standing(cmd.kind, cmd.place)
            reason = slot_verdict(running=running, limit=limit, short=short, held=self._slots.held(cmd.kind),
                                  ceiling=cmd.ceiling, ahead=ahead, passes=passes)
            if reason is not None:
                seen.append((reason, self._line.refused(cmd.kind, cmd.place, reason)))
            return reason is None

        try:
            hold, running = self._slots.claim(cmd.kind, limit, decide)
        except BaseException:
            for _, place in seen:
                if place != cmd.place:
                    self._line.leave(place)
            raise
        if hold is not None:
            self._line.leave(cmd.place)
            return SlotGranted(hold, changes)
        if running is None:
            return SlotWithheld(limit, UNCOUNTED, "busy", changes, cmd.place)
        reason, place = seen[0]
        fault = None if cmd.place is None else self._line.fault(cmd.kind)
        return SlotWithheld(limit, running, reason if fault is None else f"{reason}; line fault: {fault}", changes, place)

    def _in_process(self, cmd: ClaimSlot, top: int, changes: tuple[LimitChanged, ...]) -> SlotGranted | SlotWithheld:
        hold: int | None = None
        with self._lock:
            count = sum(1 for kind in self._local.values() if kind == cmd.kind)
            if count < top and (cmd.ceiling is None or count < cmd.ceiling):
                hold = self._next_local
                self._next_local -= 1
                self._local[hold] = cmd.kind
        if hold is not None:
            self._line.leave(cmd.place)
            return SlotGranted(hold, changes)
        return SlotWithheld(top, count, "limit" if count >= top else "project ceiling", changes, cmd.place)

    def _news(self, ring: RingRead, reading: Reading, facts: HostFacts, tops: Ceilings, costs: Costs) -> tuple[LimitChanged, ...]:
        top = ring.samples[-1].seq if ring.samples else 0
        with self._lock:
            if top < self._reported:
                self._reported = 0
            fresh = [change for change in reading.changes if change.seq > self._reported]
            self._reported = max([self._reported, *(change.seq for change in fresh)])
        return tuple(_event(change, facts, tops, costs) for change in fresh)

    def _once(self, key: str, reason: str, kind: SlotKind, facts: HostFacts, tops: Ceilings, costs: Costs) -> tuple[LimitChanged, ...]:
        with self._lock:
            if key in self._told:
                return ()
            self._told.add(key)
        return (LimitChanged(kind, None, tops.of(kind), reason, _base(kind, facts, tops, costs)),)

    def _sample_quietly(self) -> None:
        if not self._governed:
            return
        with contextlib.suppress(MachineConfigError, SlotLocksUnavailable):
            if self._machine.config().mode == "adaptive":
                self._sampler.refresh()


def _short(newest: Sample | None, kind: SlotKind, facts: HostFacts, costs: Costs) -> bool:
    available = newest.load.mem_available_mb if newest else None
    return available is not None and available < reserve(facts) + costs.of(kind)


def _event(change: LimitChange, facts: HostFacts, tops: Ceilings, costs: Costs) -> LimitChanged:
    sample = change.sample
    running = {"agent": sample.agents_running, "gate": sample.gates_running}
    inputs = {"seq": sample.seq, **asdict(sample.load), "running": running, **_base(change.kind, facts, tops, costs)}
    return LimitChanged(change.kind, change.old, change.new, change.reason, inputs)


def _base(kind: SlotKind, facts: HostFacts, tops: Ceilings, costs: Costs) -> dict[str, object]:
    return {"cores": facts.cores, "ceiling": tops.of(kind), "cost_mb": costs.of(kind)}
