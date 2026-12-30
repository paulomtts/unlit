"""Use case: claim a slot in adaptive mode, the limit sampled at the gate and replayed from the ring."""
import shutil
from collections.abc import Mapping

from tests.fakes.edges import DATA, NOW, FakeEdges, fake_edges, wired_app
from tests.modules.resources.application.host_files import BROKEN, HOST, fixed, write_config, write_host
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.application.logic.ring_codec import RECORD, RING_RECORDS, offset_of, read_ring
from unlit.modules.resources.application.services.sampler_service import SAMPLE_SECONDS
from unlit.modules.resources.contract import (
    NEW_PLACE,
    ClaimSlot,
    LimitChanged,
    ReleaseSlot,
    SlotGranted,
    SlotReleased,
    SlotUnknown,
    SlotWithheld,
)
from unlit.modules.resources.domain.sample import Sample

GOVERNOR = DATA / "unlit" / "governor"
RING = GOVERNOR / "samples.ring"
SLOTS = GOVERNOR / "slots"
AGENT = ClaimSlot("agent")
_PSI = "some avg10={} avg60=0.00 avg300=0.00 total=0\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=0\n"


def _meminfo(available_kb: int) -> str:
    return f"MemTotal: 16777216 kB\nMemAvailable: {available_kb} kB\nSwapTotal: 4194304 kB\nSwapFree: 4194304 kB\n"


CALM = {
    "sys/devices/system/cpu/online": "0-3\n",
    "proc/meminfo": _meminfo(8388608),
    "proc/loadavg": "0.50 0.40 0.30 1/200 300\n",
    "proc/pressure/cpu": _PSI.format("0.00"),
    "proc/pressure/memory": _PSI.format("0.00"),
    "proc/pressure/io": _PSI.format("0.00"),
}
MEMORY_PRESSURE = CALM | {"proc/pressure/memory": _PSI.format("14.50")}
LOW_MEMORY = CALM | {"proc/meminfo": _meminfo(2048000)}


def adaptive(agents: int = 4) -> str:
    return f'version = 1\n[resources]\nmode = "adaptive"\nagents_max = {agents}\ngates_max = 4\n'


def governed(host: Mapping[str, str] | None = CALM, config: str = adaptive()) -> tuple[FakeEdges, ResourcesController]:
    write_host(HOST, host or {})
    write_config(config)
    fakes = fake_edges()
    return fakes, wired_app(fakes, governed=True).resources


def later(fakes: FakeEdges, resources: ResourcesController, seconds: float = SAMPLE_SECONDS):
    fakes.clock.advance(seconds)
    return resources.claim(AGENT)


def samples() -> tuple[Sample, ...]:
    return read_ring(RING.read_bytes()).samples if RING.exists() else ()


STARTS = [("agent", None, 1, "start"), ("gate", None, 1, "start")]


def held_and_asking(fakes: FakeEdges, resources: ResourcesController, times: int) -> list:
    return [resources.claim(AGENT), resources.claim(AGENT), *(later(fakes, resources) for _ in range(times))]


def cut_to_one(fakes: FakeEdges, resources: ResourcesController) -> list:
    results = held_and_asking(fakes, resources, 3)
    write_host(HOST, MEMORY_PRESSURE)
    return [*results, later(fakes, resources)]


def brief(result) -> list[tuple[str, int | None, int, str]]:
    return [(change.kind, change.old, change.new, change.reason) for change in result.changes]


def told(results: list) -> list[tuple[str, object, str]]:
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


def test_a_folder_that_cannot_be_locked_counts_in_this_process_and_says_so_once():
    SLOTS.parent.mkdir(parents=True)
    SLOTS.write_text("", encoding="utf-8")
    _, resources = governed()
    results = [resources.claim(AGENT) for _ in range(5)]
    first = results[0]
    assert first == SlotGranted(-2, first.changes)
    assert [(change.kind, change.old, change.new) for change in first.changes] == [("agent", None, 4)]
    assert first.changes[0].reason.startswith("locks unavailable: ")
    assert results[1:] == [SlotGranted(-3), SlotGranted(-4), SlotGranted(-5), SlotWithheld(4, 4, "limit")]
    assert resources.release(ReleaseSlot(-2)) == SlotReleased()
    assert resources.release(ReleaseSlot(-2)) == SlotUnknown(-2)
    assert resources.claim(AGENT) == SlotGranted(-6)
    assert samples() == ()


def test_a_ring_that_cannot_be_opened_counts_in_this_process_under_the_project_ceiling():
    RING.mkdir(parents=True)
    _, resources = governed()
    granted = resources.claim(ClaimSlot("agent", ceiling=1))
    assert granted == SlotGranted(-2, granted.changes)
    assert [change.reason.startswith("locks unavailable: ") for change in granted.changes] == [True]
    assert resources.claim(ClaimSlot("agent", ceiling=1)) == SlotWithheld(4, 1, "project ceiling")
    assert resources.release(ReleaseSlot(-2)) == SlotReleased()


def gate(place: int | None = None) -> ClaimSlot:
    return ClaimSlot("gate", None, place)


def test_low_memory_with_nothing_running_starts_the_first_in_line_only():
    fakes, a = governed()
    first = a.claim(gate())
    asks = []
    for _ in range(3):
        fakes.clock.advance(SAMPLE_SECONDS)
        asks.append(a.claim(gate()))
    assert isinstance(first, SlotGranted)
    assert [(ask.reason, ask.limit) for ask in asks[:2]] == [("limit", 1), ("limit", 1)]
    assert isinstance(asks[2], SlotGranted)
    b = wired_app(fakes, governed=True).resources
    c = wired_app(fakes, governed=True).resources
    waiting = [b.claim(gate(NEW_PLACE)), c.claim(gate(NEW_PLACE))]
    assert [(ask.reason, ask.limit, ask.running) for ask in waiting] == [("limit", 2, 2), ("limit", 2, 2)]
    assert [ask.place is None for ask in waiting] == [False, False]
    b_place, c_place = waiting[0].place, waiting[1].place
    write_host(HOST, LOW_MEMORY)
    fakes.clock.advance(SAMPLE_SECONDS)
    short = b.claim(gate(b_place))
    assert (short.reason, short.limit, short.place) == ("limit", 2, b_place)
    assert len(samples()) == 5
    assert [a.release(ReleaseSlot(hold)) for hold in (first.hold, asks[2].hold)] == [SlotReleased(), SlotReleased()]
    assert len(samples()) == 5
    behind = c.claim(gate(c_place))
    assert (behind.reason, behind.limit, behind.running) == ("line", 2, 0)
    assert isinstance(b.claim(gate(b_place)), SlotGranted)
    after = c.claim(gate(c_place))
    assert (after.reason, after.limit, after.running) == ("memory", 2, 1)


def test_a_line_that_cannot_be_read_keeps_the_machine_wide_limit():
    GOVERNOR.mkdir(parents=True)
    (GOVERNOR / "line").write_text("", encoding="utf-8")
    fakes, a = governed()
    held = a.claim(AGENT)
    b = wired_app(fakes, governed=True).resources
    faulted = b.claim(ClaimSlot("agent", place=NEW_PLACE))
    assert isinstance(held, SlotGranted)
    reasons = [change.reason for result in (held, faulted) for change in result.changes]
    assert [reason for reason in reasons if reason.startswith("locks unavailable")] == []
    assert (faulted.limit, faulted.running) == (1, 1)
    assert faulted.reason.startswith("limit; line fault: ")
    assert faulted.place is not None


def test_a_folder_that_cannot_be_locked_ignores_the_line_and_a_grant_leaves_the_place():
    fakes, a = governed()
    held = a.claim(AGENT)
    b = wired_app(fakes, governed=True).resources
    waiting = b.claim(ClaimSlot("agent", place=NEW_PLACE))
    assert isinstance(held, SlotGranted)
    assert (waiting.reason, waiting.place is None) == ("limit", False)
    place = waiting.place
    shutil.rmtree(SLOTS)
    SLOTS.write_text("", encoding="utf-8")
    capped = b.claim(ClaimSlot("agent", ceiling=0, place=place))
    assert (capped.reason, capped.place, capped.running) == ("project ceiling", place, 0)
    assert [change.reason.startswith("locks unavailable: ") for change in capped.changes] == [True]
    assert b.claim(ClaimSlot("agent", place=place)) == SlotGranted(-2)
    SLOTS.unlink()
    c = wired_app(fakes, governed=True).resources
    assert isinstance(c.claim(ClaimSlot("agent", place=NEW_PLACE)), SlotGranted)
