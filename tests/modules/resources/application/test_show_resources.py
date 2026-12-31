"""Use case: show what the resource governor knows of the machine."""
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, FakeEdges, fake_edges, wired_app
from tests.modules.resources.application.host_files import BROKEN, CONFIG, HOST, fixed, write_config, write_host
from tests.modules.resources.application.run_events import RUNS_DB, newer_runs_db, write_step_costs
from tests.modules.resources.application.wired import controller, governed_controller_in
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.application.logic.control_law import STALE_SECONDS
from unlit.modules.resources.application.logic.ring_codec import read_ring
from unlit.modules.resources.application.services.sampler_service import SAMPLE_SECONDS
from unlit.modules.resources.contract import ClaimSlot, ResourcesRefused, ResourcesShown, ShowResources

MACHINE = {
    "sys/devices/system/cpu/online": "0-15\n",
    "proc/meminfo": "MemTotal:       67108864 kB\nSwapTotal:       8388608 kB\n",
}

UNREAD_LOAD = dict.fromkeys(
    ("load1", "cpu_some10", "mem_some10", "mem_some60", "mem_full10", "io_some10", "mem_available_mb", "swap_used_mb")
)

SPINNING_AND_TMPFS = MACHINE | {
    "sys/block/sda/queue/rotational": "1\n",
    "sys/block/loop0/queue/rotational": "0\n",
    "proc/mounts": "/dev/sda2 / ext4 rw,relatime 0 0\ntmpfs /tmp tmpfs rw,nosuid,nodev 0 0\n",
}

LOADED = MACHINE | {
    "proc/meminfo": "MemTotal:       67108864 kB\nMemAvailable:    2263040 kB\nSwapTotal:       8388608 kB\nSwapFree:        7864320 kB\n",
    "proc/loadavg": "0.52 0.58 0.59 1/1234 5678\n",
    "proc/pressure/cpu": "some avg10=31.00 avg60=20.00 avg300=10.00 total=1\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=0\n",
    "proc/pressure/memory": "some avg10=14.20 avg60=6.00 avg300=2.00 total=1\nfull avg10=1.10 avg60=0.50 avg300=0.10 total=1\n",
    "proc/pressure/io": "some avg10=3.00 avg60=2.00 avg300=1.00 total=1\nfull avg10=1.00 avg60=0.50 avg300=0.20 total=1\n",
}

BUSIER = {
    "proc/meminfo": "MemTotal:       1048576 kB\nMemAvailable:     524288 kB\nSwapTotal:       8388608 kB\nSwapFree:        8388608 kB\n",
    "proc/loadavg": "3.25 1.00 0.50 2/1300 6000\n",
    "proc/pressure/memory": "some avg10=40.00 avg60=25.00 avg300=9.00 total=2\nfull avg10=12.50 avg60=4.00 avg300=1.00 total=2\n",
}

SIXTEEN_CORES = {"cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": False, "temp_on_tmpfs": False}

UNKNOWN_MACHINE = {"cores": 4, "ram_mb": 8192, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False}

DEFAULT_COSTS = {"agent_mb": 1024, "gate_mb": 2048}


def fresh(mode: str, facts: dict[str, object], ceilings: dict[str, int], costs: dict[str, int] = DEFAULT_COSTS, *,
          gate_nice: int = 10) -> dict[str, object]:
    """The whole view of a sandbox with no sample, no slot held and no readable load: `empty` in `adaptive` mode and
    `fixed` in `fixed` mode, the limits at the ceilings, the gate niceness `gate_nice`."""
    state = "empty" if mode == "adaptive" else "fixed"
    return {"mode": mode, "state": state, "sampled_at": None, "limits": ceilings, "running": {"agent": 0, "gate": 0},
            "ceilings": ceilings, "costs": costs, "gate_nice": gate_nice, "pressure": UNREAD_LOAD, "facts": facts}


def step(kind: str, peak_mb: int, *, cpu_seconds: float = 1.0, wall_seconds: float = 2.0) -> dict[str, object]:
    """The payload of a `step_cost` event of the class `kind` whose peak is `peak_mb` MiB."""
    return {"class": kind, "wall_seconds": wall_seconds, "cpu_seconds": cpu_seconds, "peak_rss_kb": peak_mb * 1024}


def no_seed(resources: ResourcesController) -> None:
    """Leave the run database as it is."""


COSTS_OF_TWO_PROJECTS = [
    (1, "r1", step("gate", 1000)),
    (1, "r1", step("gate", 2000)),
    (1, "r1", step("gate", 3000)),
    (2, "r2", step("gate", 4000)),
    (2, "r2", step("gate", 1250, cpu_seconds=400.0, wall_seconds=100.0)),
    (1, "r1", step("agent", 500)),
    (1, "r1", step("agent", 100)),
    (2, "r2", step("agent", 200)),
    (2, "r2", step("agent", 300)),
    (2, "r2", step("agent", 400)),
]


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"governed": False, "files": MACHINE}, ShowResources(), ResourcesShown({"mode": "off"}),
                 id="the governor off shows only the mode"),
    pytest.param({"governed": True, "files": MACHINE}, ShowResources(),
                 ResourcesShown(fresh("adaptive", SIXTEEN_CORES, {"agent": 8, "gate": 4})),
                 id="a machine of sixteen cores and 64 GiB"),
    pytest.param({"governed": True, "files": {}}, ShowResources(),
                 ResourcesShown(fresh("adaptive", UNKNOWN_MACHINE, {"agent": 2, "gate": 1})),
                 id="no proc at all gives the unknown machine"),
    pytest.param({"governed": True, "files": SPINNING_AND_TMPFS}, ShowResources(), ResourcesShown(fresh("adaptive", {
        "cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": True, "temp_on_tmpfs": True}, {"agent": 8, "gate": 2})),
                 id="a spinning disk and the temp folder on tmpfs"),
    pytest.param({"governed": True, "files": MACHINE,
                  "config": 'version = 1\n[resources]\nmode = "fixed"\nagents_max = 3\ngates_max = 12\n'},
                 ShowResources(), ResourcesShown(fresh("fixed", SIXTEEN_CORES, {"agent": 3, "gate": 12})),
                 id="fixed with numbers in the machine file"),
    pytest.param({"governed": True, "files": MACHINE, "config": BROKEN}, ShowResources(),
                 ResourcesRefused("MachineConfigError",
                                  f'{CONFIG}: resources.gates_max: must be an integer from 1 to 64 or "auto"'),
                 id="a broken machine file refuses naming the file and the key"),
    pytest.param({"governed": False, "files": MACHINE, "config": BROKEN}, ShowResources(),
                 ResourcesShown({"mode": "off"}),
                 id="the governor off reads no machine file"),
    pytest.param({"governed": True, "files": MACHINE, "config": "version = 1\n"}, ShowResources(),
                 ResourcesShown(fresh("adaptive", SIXTEEN_CORES, {"agent": 8, "gate": 4})),
                 id="a machine file of only the version is the defaults"),
    pytest.param({"governed": True, "files": MACHINE, "config": "version = 1\n[resources]\ngate_nice = 3\n"}, ShowResources(),
                 ResourcesShown(fresh("adaptive", SIXTEEN_CORES, {"agent": 8, "gate": 4}, gate_nice=3)),
                 id="the machine file's gate niceness is shown"),
    pytest.param({"governed": True, "files": MACHINE, "seed": lambda resources: write_step_costs(resources, COSTS_OF_TWO_PROJECTS)},
                 ShowResources(),
                 ResourcesShown(fresh("adaptive", SIXTEEN_CORES, {"agent": 8, "gate": 4}, {"agent_mb": 500, "gate_mb": 5000})),
                 id="the costs come from the recorded steps of every project"),
    pytest.param({"governed": True, "files": MACHINE,
                  "seed": lambda resources: write_step_costs(
                      resources, [(1, "r1", step("gate", 600))] * 5 + [(1, "r1", step("agent", 9000))])},
                 ShowResources(),
                 ResourcesShown(fresh("adaptive", SIXTEEN_CORES, {"agent": 8, "gate": 4}, {"agent_mb": 1024, "gate_mb": 600})),
                 id="a class with too few steps keeps its default"),
    pytest.param({"governed": True, "files": MACHINE, "seed": lambda resources: newer_runs_db()}, ShowResources(),
                 ResourcesShown(fresh("adaptive", SIXTEEN_CORES, {"agent": 8, "gate": 4})),
                 id="a refusing store gives the default costs"),
    pytest.param({"governed": False, "files": MACHINE, "seed": lambda resources: newer_runs_db()}, ShowResources(),
                 ResourcesShown({"mode": "off"}),
                 id="the governor off asks no store"),
])
def test_show_resources(given, when, then):
    write_host(HOST, given["files"])
    write_config(given.get("config"))
    resources = controller(governed=given["governed"])
    given.get("seed", no_seed)(resources)

    assert resources.show(when) == then


def test_no_run_database_gives_the_default_costs_and_makes_none():
    write_host(HOST, MACHINE)

    shown = controller(governed=True).show(ShowResources())

    assert (shown.view["costs"], RUNS_DB.exists()) == (DEFAULT_COSTS, False)


def test_the_costs_are_read_at_each_show():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    write_step_costs(resources, [(1, "r1", step("gate", 3000))] * 4)
    first = resources.show(ShowResources()).view["costs"]

    write_step_costs(resources, [(1, "r1", step("gate", 3000))])

    assert (first, resources.show(ShowResources()).view["costs"]) == (DEFAULT_COSTS, {"agent_mb": 1024, "gate_mb": 3000})


def gate_steps(*runs: tuple[int, int]) -> list[tuple[int, str, dict[str, object]]]:
    """`count` gate step rows of peak `peak_mb` for each `(count, peak_mb)` of `runs`, oldest first, all of the run
    `r1` of project 1."""
    return [(1, "r1", step("gate", peak_mb)) for count, peak_mb in runs for _ in range(count)]


def test_ten_heavy_steps_among_the_newest_fifty_count_at_once():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    write_step_costs(resources, gate_steps((490, 2000), (10, 5000)))

    assert resources.show(ShowResources()).view["costs"] == {"agent_mb": 1024, "gate_mb": 5000}


@pytest.mark.parametrize("given, when, then", [
    pytest.param(gate_steps((26, 5000), (474, 2000)), ShowResources(), ResourcesShown({"costs": {"agent_mb": 1024, "gate_mb": 5000}}),
                 id="twenty-six heavy steps of five hundred hold the cost"),
    pytest.param(gate_steps((25, 5000), (475, 2000)), ShowResources(), ResourcesShown({"costs": {"agent_mb": 1024, "gate_mb": 2000}}),
                 id="twenty-five heavy steps of five hundred do not"),
])
def test_twenty_six_heavy_steps_of_five_hundred_hold_the_cost_and_twenty_five_do_not(given, when, then):
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    write_step_costs(resources, given)

    assert resources.show(when).view["costs"] == then.view["costs"]


def test_a_cost_that_fell_in_the_newest_fifty_is_held_by_the_long_window():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    write_step_costs(resources, gate_steps((450, 5000), (50, 4000)))

    assert resources.show(ShowResources()).view["costs"] == {"agent_mb": 1024, "gate_mb": 5000}


def test_fewer_steps_than_the_long_window_are_judged_on_all_of_them():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    write_step_costs(resources, gate_steps((4, 5000), (56, 2000)))

    assert resources.show(ShowResources()).view["costs"] == {"agent_mb": 1024, "gate_mb": 5000}


def test_the_agent_cost_takes_the_larger_too():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    write_step_costs(resources, [(1, "r1", step("agent", 3000))] * 450 + [(1, "r1", step("agent", 500))] * 50)

    assert resources.show(ShowResources()).view["costs"] == {"agent_mb": 3000, "gate_mb": 2048}


def test_the_facts_are_read_once():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    first = resources.show(ShowResources())

    write_host(HOST, {"proc/meminfo": "MemTotal:       1048576 kB\n"})

    assert resources.show(ShowResources()) == first


def test_the_temp_folder_checked_is_the_one_of_the_settings():
    write_host(HOST, MACHINE | {"proc/mounts": "/dev/sda2 / ext4 rw 0 0\ntmpfs /run/user/1000 tmpfs rw 0 0\n"})

    shown = governed_controller_in(Path("/run/user/1000/scratch")).show(ShowResources())

    assert shown.view["facts"]["temp_on_tmpfs"] is True


def test_the_pressure_is_read_at_each_call():
    write_host(HOST, LOADED)
    resources = controller(governed=True)
    first = resources.show(ShowResources()).view

    write_host(HOST, BUSIER)
    second = resources.show(ShowResources()).view

    assert first["pressure"] == {
        "load1": 0.52, "cpu_some10": 31.0, "mem_some10": 14.2, "mem_some60": 6.0, "mem_full10": 1.1, "io_some10": 3.0,
        "mem_available_mb": 2210, "swap_used_mb": 512}
    assert second["pressure"] == {
        "load1": 3.25, "cpu_some10": 31.0, "mem_some10": 40.0, "mem_some60": 25.0, "mem_full10": 12.5, "io_some10": 3.0,
        "mem_available_mb": 512, "swap_used_mb": 0}
    assert second["facts"] == first["facts"]


def test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal():
    (HOST / "proc" / "meminfo").mkdir(parents=True)
    (HOST / "sys" / "devices" / "system" / "cpu" / "online").mkdir(parents=True)

    shown = controller(governed=True).show(ShowResources())

    assert not isinstance(shown, ResourcesRefused)
    assert shown == ResourcesShown(fresh("adaptive", UNKNOWN_MACHINE, {"agent": 2, "gate": 1}))


def test_a_machine_file_that_is_not_toml_refuses():
    write_host(HOST, MACHINE)
    write_config("version = ")

    shown = controller(governed=True).show(ShowResources())

    assert isinstance(shown, ResourcesRefused)
    assert shown.kind == "MachineConfigError"
    assert shown.message.startswith(f"{CONFIG}: is not TOML: ")


def test_a_fixed_machine_file_is_seen_at_the_next_show():
    write_host(HOST, MACHINE)
    write_config(BROKEN)
    resources = controller(governed=True)
    refused = resources.show(ShowResources())

    write_config('version = 1\n[resources]\nmode = "fixed"\n')

    assert isinstance(refused, ResourcesRefused)
    assert resources.show(ShowResources()).view["mode"] == "fixed"


def test_a_machine_file_changed_after_a_good_show_is_not_read_again():
    write_host(HOST, MACHINE)
    write_config('version = 1\n[resources]\nmode = "fixed"\n')
    resources = controller(governed=True)
    first = resources.show(ShowResources())

    write_config(BROKEN)

    assert resources.show(ShowResources()) == first


RING = DATA / "unlit" / "governor" / "samples.ring"
SLOTS = DATA / "unlit" / "governor" / "slots"
GATE = ClaimSlot("gate")
_PSI = "some avg10=0.00 avg60=0.00 avg300=0.00 total=0\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=0\n"
CALM = {
    "sys/devices/system/cpu/online": "0-3\n",
    "proc/meminfo": "MemTotal: 16777216 kB\nMemAvailable: 8388608 kB\nSwapTotal: 4194304 kB\nSwapFree: 4194304 kB\n",
    "proc/loadavg": "0.50 0.40 0.30 1/200 300\n",
    "proc/pressure/cpu": _PSI,
    "proc/pressure/memory": _PSI,
    "proc/pressure/io": _PSI,
}
CALM_FACTS = {"cores": 4, "ram_mb": 16384, "swap_mb": 4096, "rotational": False, "temp_on_tmpfs": False}
CALM_PRESSURE = {
    "load1": 0.5, "cpu_some10": 0.0, "mem_some10": 0.0, "mem_some60": 0.0, "mem_full10": 0.0, "io_some10": 0.0,
    "mem_available_mb": 8192, "swap_used_mb": 0,
}
TWO_GATES = 'version = 1\n[resources]\nmode = "adaptive"\nagents_max = 4\ngates_max = 2\n'


def governed(config: str = TWO_GATES) -> tuple[FakeEdges, ResourcesController]:
    """New edge fakes and the governed controller over them, on the calm host of four CPUs and 16 GiB and `config`."""
    write_host(HOST, CALM)
    write_config(config)
    fakes = fake_edges()
    return fakes, wired_app(fakes, governed=True).resources


def two_gates_held(fakes: FakeEdges, resources: ResourcesController) -> None:
    """Gate claims 15 s apart until the replayed gate limit is 2 and two gate slots are held: samples 1 to 4."""
    resources.claim(GATE)
    for _ in range(3):
        fakes.clock.advance(SAMPLE_SECONDS)
        resources.claim(GATE)


def one_agent_held(fakes: FakeEdges, resources: ResourcesController) -> None:
    """One agent slot held by a claim."""
    resources.claim(ClaimSlot("agent"))


def gone_stale(fakes: FakeEdges, resources: ResourcesController) -> None:
    """One agent held, its claim's sample the only one, then the clock a second past `STALE_SECONDS` after it."""
    one_agent_held(fakes, resources)
    fakes.clock.advance(STALE_SECONDS + 1)


def seqs() -> list[int]:
    """The `seq` of every sample of the ring, none when it is missing."""
    return [sample.seq for sample in read_ring(RING.read_bytes()).samples] if RING.exists() else []


def calm_view(state: str, sampled_at: str | None, limits: dict[str, int], running: dict[str, int],
              ceilings: dict[str, int], mode: str = "adaptive") -> dict[str, object]:
    """The whole view on the calm host, its costs the defaults and its gate niceness 10."""
    return {"mode": mode, "state": state, "sampled_at": sampled_at, "limits": limits, "running": running,
            "ceilings": ceilings, "costs": DEFAULT_COSTS, "gate_nice": 10, "pressure": CALM_PRESSURE, "facts": CALM_FACTS}


@pytest.mark.parametrize("given, when, then, ring", [
    pytest.param({"config": TWO_GATES, "seed": two_gates_held}, ShowResources(),
                 ResourcesShown(calm_view("live", "2026-01-01T00:00:45Z", {"agent": 1, "gate": 2}, {"agent": 0, "gate": 2},
                                          {"agent": 4, "gate": 2})), ([1, 2, 3, 4], True),
                 id="two gates held of a limit of two"),
    pytest.param({"config": TWO_GATES, "seed": gone_stale}, ShowResources(),
                 ResourcesShown(calm_view("stale", "2026-01-01T00:00:00Z", {"agent": 1, "gate": 1}, {"agent": 1, "gate": 0},
                                          {"agent": 4, "gate": 2})), ([1], True),
                 id="a stale ring says so"),
    pytest.param({"config": fixed(3, 2), "seed": one_agent_held}, ShowResources(),
                 ResourcesShown(calm_view("fixed", None, {"agent": 3, "gate": 2}, {"agent": 1, "gate": 0},
                                          {"agent": 3, "gate": 2}, mode="fixed")), ([], False),
                 id="fixed mode shows the ceilings as the limits"),
])
def test_show_the_governors_live_numbers(given, when, then, ring):
    fakes, resources = governed(given["config"])
    given["seed"](fakes, resources)

    assert resources.show(when) == then
    assert (seqs(), RING.exists()) == ring


def test_showing_writes_no_sample_and_holds_no_slot():
    fakes, resources = governed()
    two_gates_held(fakes, resources)
    fakes.clock.advance(SAMPLE_SECONDS)
    ring, slots = RING.read_bytes(), sorted(path.name for path in SLOTS.iterdir())

    first, second = resources.show(ShowResources()), resources.show(ShowResources())

    assert (RING.read_bytes(), sorted(path.name for path in SLOTS.iterdir())) == (ring, slots)
    assert first == second
    assert first.view["running"] == {"agent": 0, "gate": 2}


def test_a_ring_that_cannot_be_opened_refuses_the_show():
    RING.mkdir(parents=True)
    _, resources = governed()

    shown = resources.show(ShowResources())

    assert isinstance(shown, ResourcesRefused)
    assert shown.kind == "SlotLocksUnavailable"
    assert shown.message != ""


def test_a_show_does_not_eat_the_changes_a_claim_reports():
    fakes, resources = governed()
    two_gates_held(fakes, resources)
    shown_first = wired_app(fakes, governed=True).resources

    shown_first.show(ShowResources())
    after_show = shown_first.claim(GATE)
    without_show = wired_app(fakes, governed=True).resources.claim(GATE)

    assert [(change.kind, change.old, change.new, change.reason) for change in after_show.changes] == [
        ("agent", None, 1, "start"), ("gate", None, 1, "start"), ("gate", 1, 2, "calm")]
    assert after_show.changes == without_show.changes
