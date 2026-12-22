from collections.abc import Callable

from unlit.kernel.time import Clock
from unlit.modules.resources.application.logic.ceilings import ceilings
from unlit.modules.resources.application.logic.ring_codec import RECORD, RING_RECORDS, offset_of, pack, read_ring
from unlit.modules.resources.application.ports.sample_ring import SampleRing
from unlit.modules.resources.application.ports.slot_files import SlotFiles
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.domain.errors import SlotLocksUnavailable
from unlit.modules.resources.domain.sample import RingRead, Sample

SAMPLE_SECONDS = 15.0
"""A new sample is due when the ring's newest sample is at least this many seconds old, or newer than now."""


class SamplerService:
    def __init__(self, ring: Callable[[], SampleRing], machine: MachineService, slots: SlotFiles, clock: Clock) -> None:
        """Calls `ring` at the first `refresh` or `read` that gets that far, never before, and keeps the ring it answers."""
        self._make_ring = ring
        self._ring: SampleRing | None = None
        self._machine = machine
        self._slots = slots
        self._clock = clock

    def refresh(self) -> RingRead:
        """The ring as it reads after this call's sample, if any. A sample is due when the ring's newest decodable
        sample (highest `seq`) is missing, `SAMPLE_SECONDS` or more before the clock's now, or after it; with a readable
        `machine.load()` it is appended under the ring's lock taken without waiting, decided again under that lock:
        `seq` one above the newest (1 for none), `at` the clock's now in Unix seconds, that load, and the slots running
        of each class over its ceiling. A damaged ring then holds only the new sample. The lock held elsewhere or an
        unreadable load write nothing. Raises only `SlotLocksUnavailable` (with the error's text, when the ring cannot
        be created, read or locked or the slots cannot be counted); called only once `machine.config()` succeeded."""
        try:
            self._ring = self._ring or self._make_ring()
            ring = self._ring
            now = self._clock.now().timestamp()
            if _due(read_ring(ring.read()), now):
                self._append(ring, now)
            return read_ring(ring.read())
        except OSError as error:
            raise SlotLocksUnavailable(str(error)) from error

    def read(self) -> RingRead:
        """The ring as it reads now, with no sample appended whether one is due or not. Raises only
        `SlotLocksUnavailable`, with the error's text, when the ring cannot be created or read."""
        try:
            self._ring = self._ring or self._make_ring()
            return read_ring(self._ring.read())
        except OSError as error:
            raise SlotLocksUnavailable(str(error)) from error

    def _append(self, ring: SampleRing, now: float) -> None:
        load = self._machine.load()
        if not load.readable:
            return
        tops = ceilings(self._machine.config(), self._machine.facts())
        agents = self._slots.running("agent", tops.agent)
        gates = self._slots.running("gate", tops.gate)

        def edit(data: bytes) -> tuple[int, bytes] | None:
            read = read_ring(data)
            if not _due(read, now):
                return None
            seq = read.samples[-1].seq + 1 if read.samples else 1
            record = pack(Sample(seq=seq, at=now, load=load, agents_running=agents, gates_running=gates))
            if not read.damaged:
                return offset_of(seq), record
            whole = bytearray(RING_RECORDS * RECORD.size)
            whole[offset_of(seq) : offset_of(seq) + RECORD.size] = record
            return 0, bytes(whole)

        ring.append(edit)


def _due(read: RingRead, now: float) -> bool:
    if not read.samples:
        return True
    newest = read.samples[-1].at
    return now - newest >= SAMPLE_SECONDS or newest > now
