"""Use case: show what the resource governor knows of the machine."""
from pathlib import Path

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.resources.application.host_files import HOST, write_host
from tests.modules.resources.application.wired import controller, governed_controller_in
from unlit.modules.resources.contract import ResourcesRefused, ResourcesShown, ShowResources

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

CONFIG: Path = SANDBOX / "config" / "config.toml"
"""The machine file of `wired_app()`."""

BROKEN = 'version = 1\n[resources]\ngates_max = "two"\n'

SIXTEEN_CORES = {"cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": False, "temp_on_tmpfs": False}


def write_config(text: str | None) -> None:
    """Write `text` as the machine file, making its folder; `None` writes nothing."""
    if text is not None:
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(text, encoding="utf-8")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"governed": False, "files": MACHINE}, ShowResources(), ResourcesShown({"mode": "off"}),
                 id="the governor off shows only the mode"),
    pytest.param({"governed": True, "files": MACHINE}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": False, "temp_on_tmpfs": False}, "pressure": UNREAD_LOAD,
        "ceilings": {"agent": 8, "gate": 4}}),
                 id="a machine of sixteen cores and 64 GiB"),
    pytest.param({"governed": True, "files": {}}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 4, "ram_mb": 8192, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False}, "pressure": UNREAD_LOAD,
        "ceilings": {"agent": 2, "gate": 1}}),
                 id="no proc at all gives the unknown machine"),
    pytest.param({"governed": True, "files": SPINNING_AND_TMPFS}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": True, "temp_on_tmpfs": True}, "pressure": UNREAD_LOAD,
        "ceilings": {"agent": 8, "gate": 2}}),
                 id="a spinning disk and the temp folder on tmpfs"),
    pytest.param({"governed": True, "files": MACHINE,
                  "config": 'version = 1\n[resources]\nmode = "fixed"\nagents_max = 3\ngates_max = 12\n'},
                 ShowResources(), ResourcesShown({"mode": "fixed", "facts": SIXTEEN_CORES, "pressure": UNREAD_LOAD,
                                                  "ceilings": {"agent": 3, "gate": 12}}),
                 id="fixed with numbers in the machine file"),
    pytest.param({"governed": True, "files": MACHINE, "config": BROKEN}, ShowResources(),
                 ResourcesRefused("MachineConfigError",
                                  f'{CONFIG}: resources.gates_max: must be an integer from 1 to 64 or "auto"'),
                 id="a broken machine file refuses naming the file and the key"),
    pytest.param({"governed": False, "files": MACHINE, "config": BROKEN}, ShowResources(),
                 ResourcesShown({"mode": "off"}),
                 id="the governor off reads no machine file"),
    pytest.param({"governed": True, "files": MACHINE, "config": "version = 1\n"}, ShowResources(),
                 ResourcesShown({"mode": "adaptive", "facts": SIXTEEN_CORES, "pressure": UNREAD_LOAD,
                                 "ceilings": {"agent": 8, "gate": 4}}),
                 id="a machine file of only the version is the defaults"),
])
def test_show_resources(given, when, then):
    write_host(HOST, given["files"])
    write_config(given.get("config"))

    assert controller(governed=given["governed"]).show(when) == then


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
    assert shown == ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 4, "ram_mb": 8192, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False}, "pressure": UNREAD_LOAD,
        "ceilings": {"agent": 2, "gate": 1}})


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
