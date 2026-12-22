"""Use case: claim a slot in adaptive mode, the limit sampled at the gate and replayed from the ring."""
from collections.abc import Mapping

from tests.fakes.edges import DATA, NOW, FakeEdges, fake_edges, wired_app
from tests.modules.resources.application.host_files import BROKEN, HOST, fixed, write_config, write_host
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.application.logic.ring_codec import RECORD, RING_RECORDS, offset_of, read_ring
from unlit.modules.resources.application.services.sampler_service import SAMPLE_SECONDS
from unlit.modules.resources.contract import ClaimSlot, LimitChanged, ReleaseSlot, SlotGranted, SlotReleased, SlotUnknown, SlotWithheld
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


STARTS = [("agent", None, 1, "start"), ("gate", None, 1, "start")]
"""The changes of a first counted sample, as `brief` lists them."""


def held_and_asking(fakes: FakeEdges, resources: ResourcesController, times: int) -> list:
    """One `agent` step holds from now and a second claims now and `times` more times, each `SAMPLE_SECONDS` later:
    with `times` 3 it is granted at the fourth sample, so two steps hold (holds 1 and 2) at limit 2."""
    return [resources.claim(AGENT), resources.claim(AGENT), *(later(fakes, resources) for _ in range(times))]


def cut_to_one(fakes: FakeEdges, resources: ResourcesController) -> list:
    """Every result of `held_and_asking(fakes, resources, 3)` and of one more claim under memory pressure, at limit 1."""
    results = held_and_asking(fakes, resources, 3)
    write_host(HOST, MEMORY_PRESSURE)
    return [*results, later(fakes, resources)]


def brief(result) -> list[tuple[str, int | None, int, str]]:
    """Each change of the claim result `result` as `(kind, old, new, reason)`."""
    return [(change.kind, change.old, change.new, change.reason) for change in result.changes]


def told(results: list) -> list[tuple[str, object, str]]:
    """Every change of the claim results `results`, in order, as `(kind, inputs["seq"], reason)`."""
    return [(change.kind, change.inputs["seq"], change.reason) for result in results for change in result.changes]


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


def test_the_first_step_of_a_class_starts_at_once_and_the_second_waits():
    _, resources = governed()
    first, second = resources.claim(AGENT), resources.claim(AGENT)
    assert first == SlotGranted(1, first.changes)
    assert brief(first) == STARTS
    assert second == SlotWithheld(1, 1, "limit")


def test_a_calm_minute_with_the_class_full_lets_the_second_step_start():
    fakes, resources = governed()
    results = held_and_asking(fakes, resources, 3)
    assert results[1:4] == [SlotWithheld(1, 1, "limit")] * 3
    assert results[4] == SlotGranted(2, results[4].changes)
    assert brief(results[4]) == [("agent", 1, 2, "calm")]


def test_memory_pressure_halves_the_limit_and_names_the_reason():
    fakes, resources = governed()
    withheld = cut_to_one(fakes, resources)[-1]
    assert withheld == SlotWithheld(1, 2, "limit", withheld.changes)
    assert brief(withheld) == [("agent", 2, 1, "memory pressure")]
    inputs = withheld.changes[0].inputs
    assert (inputs["seq"], inputs["mem_some10"], inputs["running"]) == (5, 14.5, {"agent": 2, "gate": 0})
    assert (inputs["ceiling"], inputs["cost_mb"], inputs["cores"]) == (4, 1024, 4)


def test_a_running_step_is_never_asked_to_stop():
    fakes, resources = governed()
    cut_to_one(fakes, resources)
    assert resources.claim(AGENT) == SlotWithheld(1, 2, "limit")
    assert later(fakes, resources) == SlotWithheld(1, 2, "limit")
    assert [resources.release(ReleaseSlot(hold)) for hold in (1, 2)] == [SlotReleased(), SlotReleased()]


def test_a_ring_gone_stale_holds_until_the_claim_samples():
    fakes, resources = governed()
    held_and_asking(fakes, resources, 2)
    assert later(fakes, resources, 300) == SlotWithheld(1, 1, "limit")
    assert samples()[-1].at == NOW.timestamp() + 330


def test_a_clock_set_back_keeps_sampling_and_does_not_raise():
    fakes, resources = governed()
    held_and_asking(fakes, resources, 2)
    first, second = later(fakes, resources, -3600), later(fakes, resources)
    assert first == SlotWithheld(1, 1, "limit", first.changes)
    assert brief(first) == STARTS
    assert [change.inputs["seq"] for change in first.changes] == [4, 4]
    assert second == SlotWithheld(1, 1, "limit")
    assert [sample.seq for sample in samples()] == [1, 2, 3, 4, 5]


def test_a_damaged_ring_falls_to_the_floor_and_heals():
    fakes, resources = governed()
    held_and_asking(fakes, resources, 3)
    assert later(fakes, resources) == SlotWithheld(2, 2, "limit")
    with RING.open("r+b") as ring:
        ring.seek(offset_of(2))
        ring.write(b"\xff" * RECORD.size)
    dropped = resources.claim(AGENT)
    assert dropped == SlotWithheld(1, 2, "limit", dropped.changes)
    assert brief(dropped) == [("agent", 2, 1, "ring damaged")]
    assert [sample.seq for sample in samples()] == [1, 3, 4, 5]
    assert brief(later(fakes, resources)) == STARTS
    assert [sample.seq for sample in samples()] == [6]
    assert not read_ring(RING.read_bytes()).damaged


def test_low_memory_withholds_a_second_step_at_any_limit():
    fakes, resources = governed()
    held_and_asking(fakes, resources, 3)
    assert resources.release(ReleaseSlot(1)) == SlotReleased()
    write_host(HOST, LOW_MEMORY)
    assert later(fakes, resources) == SlotWithheld(2, 1, "memory")


def test_a_machine_with_no_proc_runs_at_the_ceiling():
    _, resources = governed(host=None, config=adaptive(agents=3))
    results = [resources.claim(AGENT) for _ in range(4)]
    no_load = LimitChanged("agent", None, 3, "no load reading", {"cores": 4, "ceiling": 3, "cost_mb": 1024})
    assert results == [SlotGranted(1, (no_load,)), SlotGranted(2), SlotGranted(3), SlotWithheld(3, 3, "limit")]
    assert samples() == ()


def test_every_change_is_reported_once():
    fakes, resources = governed()
    expected = [("agent", 1, "start"), ("gate", 1, "start"), ("agent", 4, "calm"), ("agent", 5, "memory pressure")]
    assert told(cut_to_one(fakes, resources)) == expected
    assert told([wired_app(fakes, governed=True).resources.claim(AGENT)]) == expected


def test_a_ring_removed_while_running_reports_the_start_again():
    fakes, resources = governed()
    held_and_asking(fakes, resources, 3)
    RING.unlink()
    restarted = later(fakes, resources)
    assert restarted == SlotWithheld(1, 2, "limit", restarted.changes)
    assert brief(restarted) == STARTS
    assert [sample.seq for sample in samples()] == [1]
