"""Use case: claim a slot in adaptive mode, the limit sampled at the gate and replayed from the ring."""
from collections.abc import Mapping

from tests.fakes.edges import DATA, FakeEdges, fake_edges, wired_app
from tests.modules.resources.application.host_files import BROKEN, HOST, fixed, write_config, write_host
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.application.logic.ring_codec import RECORD, RING_RECORDS, read_ring
from unlit.modules.resources.application.services.sampler_service import SAMPLE_SECONDS
from unlit.modules.resources.contract import ClaimSlot, ReleaseSlot, SlotGranted, SlotUnknown, SlotWithheld
from unlit.modules.resources.domain.sample import Sample

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""

RING = GOVERNOR / "samples.ring"
"""The machine's sample ring."""

SLOTS = GOVERNOR / "slots"
"""The folder of the slot files."""

AGENT = ClaimSlot("agent")
"""A claim of one `agent` slot with no project ceiling."""

_PSI = "some avg10={} avg60=0.00 avg300=0.00 total=0\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=0\n"


def _meminfo(available_kb: int) -> str:
    """A `/proc/meminfo` of 16 GiB with `available_kb` available and 4 GiB of swap, none in use."""
    return f"MemTotal: 16777216 kB\nMemAvailable: {available_kb} kB\nSwapTotal: 4194304 kB\nSwapFree: 4194304 kB\n"


CALM = {
    "sys/devices/system/cpu/online": "0-3\n",
    "proc/meminfo": _meminfo(8388608),
    "proc/loadavg": "0.50 0.40 0.30 1/200 300\n",
    "proc/pressure/cpu": _PSI.format("0.00"),
    "proc/pressure/memory": _PSI.format("0.00"),
    "proc/pressure/io": _PSI.format("0.00"),
}
"""A calm machine of 4 cores and 16 GiB, 8 GiB available."""

MEMORY_PRESSURE = CALM | {"proc/pressure/memory": _PSI.format("14.50")}
"""The calm machine with the memory PSI `some avg10` at 14.5."""

LOW_MEMORY = CALM | {"proc/meminfo": _meminfo(2048000)}
"""The calm machine with 2000 MB available: above the reserve, below the reserve plus one agent."""


def adaptive(agents: int = 4) -> str:
    """A machine file of `adaptive` mode whose ceilings are `agents` agents and 4 gates."""
    return f'version = 1\n[resources]\nmode = "adaptive"\nagents_max = {agents}\ngates_max = 4\n'


def governed(host: Mapping[str, str] | None = CALM, config: str = adaptive()) -> tuple[FakeEdges, ResourcesController]:
    """Write `host` (none for `None`) and the machine file `config`; new edge fakes and the governed controller."""
    write_host(HOST, host or {})
    write_config(config)
    fakes = fake_edges()
    return fakes, wired_app(fakes, governed=True).resources


def later(fakes: FakeEdges, resources: ResourcesController, seconds: float = SAMPLE_SECONDS):
    """Advance the clock by `seconds` and answer the claim of an `agent` slot, as a waiting step asks again."""
    fakes.clock.advance(seconds)
    return resources.claim(AGENT)


def samples() -> tuple[Sample, ...]:
    """The samples of the ring file, `()` when it does not exist."""
    return read_ring(RING.read_bytes()).samples if RING.exists() else ()


def test_two_samples_are_never_less_than_fifteen_seconds_apart():
    fakes, resources = governed()
    first_hold = resources.claim(AGENT).hold
    later(fakes, resources, 5)
    fakes.clock.advance(5)
    resources.release(ReleaseSlot(first_hold))
    second_hold = later(fakes, resources, 4).hold
    assert len(samples()) == 1
    fakes.clock.advance(1)
    resources.release(ReleaseSlot(second_hold))
    first, second = samples()
    assert second.at - first.at == SAMPLE_SECONDS


def test_fixed_mode_writes_no_sample():
    _, resources = governed(config=fixed(2, 4))
    claims = [resources.claim(AGENT) for _ in range(3)]
    assert claims == [SlotGranted(1), SlotGranted(2), SlotWithheld(2, 2, "limit")]
    assert not RING.exists()


def test_a_ring_of_the_wrong_size_is_rewritten_by_the_first_sample():
    RING.parent.mkdir(parents=True)
    RING.write_bytes(b"\x01" * 100)
    _, resources = governed()
    assert isinstance(resources.claim(AGENT), SlotGranted)
    assert [sample.seq for sample in samples()] == [1]
    assert not read_ring(RING.read_bytes()).damaged
    assert RING.stat().st_size == RING_RECORDS * RECORD.size


def test_a_broken_machine_file_never_fails_a_release():
    _, resources = governed(config=BROKEN)
    assert resources.release(ReleaseSlot(7)) == SlotUnknown(7)
    assert not GOVERNOR.exists()
