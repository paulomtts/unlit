import pytest

from unlit.modules.resources.application.logic.host_text import (
    is_rotational,
    on_tmpfs,
    pressure,
    read_cores,
    read_facts,
    read_load,
    read_memory,
)
from unlit.modules.resources.domain.host import HostFacts, HostLoad

MEMINFO = "MemTotal:       67108864 kB\nMemFree:        1024 kB\nSwapTotal:       8388608 kB\n"

LOADAVG = "0.52 0.58 0.59 1/1234 5678\n"
CPU = "some avg10=31.00 avg60=20.00 avg300=10.00 total=1\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=0\n"
MEMORY = "some avg10=14.20 avg60=6.00 avg300=2.00 total=1\nfull avg10=1.10 avg60=0.50 avg300=0.10 total=1\n"
IO = "some avg10=3.00 avg60=2.00 avg300=1.00 total=1\nfull avg10=1.00 avg60=0.50 avg300=0.20 total=1\n"
LIVE_MEMINFO = (
    "MemTotal:       67108864 kB\nMemAvailable:    2263040 kB\nSwapTotal:       8388608 kB\nSwapFree:        7864320 kB\n"
)
PSI = "some avg10=0.12 avg60=0.40 avg300=1.05 total=123456\nfull avg10=0.00 avg60=0.01 avg300=0.02 total=789\n"
ROOT_AND_TMP = "/dev/nvme0n1p2 / ext4 rw,relatime 0 0\ntmpfs /tmp tmpfs rw,nosuid,nodev 0 0\n"


@pytest.mark.parametrize("online, cores", [
    pytest.param("0-3,8-11", 8, id="a range and a range"),
    pytest.param("0-3,8-11\n", 8, id="a trailing newline"),
    pytest.param("0", 1, id="one cpu"),
    pytest.param("0,2,4", 3, id="single cpus"),
    pytest.param("0-15", 16, id="sixteen"),
    pytest.param(None, 4, id="none is the unknown machine"),
    pytest.param("", 4, id="empty is the unknown machine"),
    pytest.param("abc", 4, id="garbage is the unknown machine"),
    pytest.param("0-", 4, id="an open range is the unknown machine"),
    pytest.param("3-1", 4, id="a reversed range is the unknown machine"),
    pytest.param("\u00b2", 4, id="a digit that is not decimal is the unknown machine"),
])
def test_read_cores(online, cores):
    assert read_cores(online) == cores


@pytest.mark.parametrize("meminfo, memory", [
    pytest.param(MEMINFO, {"MemTotal": 67108864, "MemFree": 1024, "SwapTotal": 8388608}, id="the keys in kB"),
    pytest.param("HugePages_Total:       0\n", {"HugePages_Total": 0}, id="a line with no unit is kept"),
    pytest.param("MemTotal: 1024 kB\nnot a line\nCached: many kB\nBuffers: 1 2 3\n", {"MemTotal": 1024},
                 id="a malformed line is skipped"),
    pytest.param("MemTotal: 1024 kB\nSquare: \u00b2 kB\n", {"MemTotal": 1024}, id="a digit that is not decimal is skipped"),
    pytest.param(None, {}, id="none is empty"),
    pytest.param("", {}, id="empty is empty"),
])
def test_read_memory(meminfo, memory):
    assert read_memory(meminfo) == memory


@pytest.mark.parametrize("online, meminfo, flags, facts", [
    pytest.param("0-15", MEMINFO, {}, HostFacts(16, 65536, 8192), id="sixteen cores and 64 GiB"),
    pytest.param(None, None, {}, HostFacts(4, 8192, 0), id="no files is the unknown machine"),
    pytest.param("0-7", "MemTotal: 16777216 kB\n", {}, HostFacts(8, 16384, 0), id="no swap line is no swap"),
    pytest.param("0-15", MEMINFO, {"rotational": True, "temp_on_tmpfs": True}, HostFacts(16, 65536, 8192, True, True),
                 id="the storage and temp flags are carried"),
])
def test_read_facts(online, meminfo, flags, facts):
    assert read_facts(online, meminfo, **flags) == facts


@pytest.mark.parametrize("loadavg, cpu, memory, io, meminfo, load, readable", [
    pytest.param(LOADAVG, CPU, MEMORY, IO, LIVE_MEMINFO, HostLoad(0.52, 31.0, 14.2, 6.0, 1.1, 3.0, 2210, 512), True,
                 id="a full machine"),
    pytest.param(LOADAVG, None, None, None, LIVE_MEMINFO, HostLoad(0.52, None, None, None, None, None, 2210, 512), True,
                 id="no pressure files falls back to loadavg and meminfo"),
    pytest.param(None, None, None, None, None, HostLoad(None, None, None, None, None, None, None, None), False,
                 id="nothing readable"),
    pytest.param(None, None, None, None, "SwapTotal: 1024 kB\nSwapFree: 2048 kB\n",
                 HostLoad(None, None, None, None, None, None, None, 0), True, id="swap free above total is no swap used"),
    pytest.param(None, None, None, None, "MemAvailable: 2263040 kB\nSwapTotal: 8388608 kB\n",
                 HostLoad(None, None, None, None, None, None, 2210, None), True, id="no swap free line is unknown swap use"),
    pytest.param(None, None, None, None, "SwapTotal: 8388608 kB\nSwapFree: 7864320 kB\n",
                 HostLoad(None, None, None, None, None, None, None, 512), True,
                 id="no mem available line is unknown available memory"),
    pytest.param("x y z", None, None, None, None, HostLoad(None, None, None, None, None, None, None, None), False,
                 id="garbage in loadavg is None"),
])
def test_read_load(loadavg, cpu, memory, io, meminfo, load, readable):
    result = read_load(loadavg, cpu, memory, io, meminfo)

    assert result == load
    assert result.readable is readable


@pytest.mark.parametrize("text, line, window, value", [
    pytest.param(PSI, "some", "avg10", 0.12, id="some avg10"),
    pytest.param(PSI, "full", "avg10", 0.0, id="full avg10"),
    pytest.param(PSI, "some", "avg60", 0.4, id="some avg60"),
    pytest.param("some avg60=0.40 avg300=1.05 total=1\n", "some", "avg10", None, id="a line with no avg10 is None"),
    pytest.param("some avg10=0.12 avg60=0.40 avg300=1.05 total=1\n", "full", "avg10", None, id="a missing line is None"),
    pytest.param("some avg10=abc", "some", "avg10", None, id="garbage is None"),
    pytest.param("some avg10=\u00b2", "some", "avg10", None, id="a digit that is not decimal is None"),
    pytest.param("some avg10=nan", "some", "avg10", None, id="nan is None"),
    pytest.param(None, "some", "avg10", None, id="none is None"),
    pytest.param("some avg100=1.00 avg60=0.40\n", "some", "avg10", None, id="a longer key is not the window"),
    pytest.param("some avg10=-1.00\n", "some", "avg10", None, id="a sign is None"),
    pytest.param("some avg10=1e3\n", "some", "avg10", None, id="an exponent is None"),
    pytest.param("some avg10=.5\n", "some", "avg10", None, id="a leading dot is None"),
    pytest.param("some avg10=5.\n", "some", "avg10", None, id="a trailing dot is None"),
    pytest.param("some avg10=1.2.3\n", "some", "avg10", None, id="two dots is None"),
])
def test_pressure(text, line, window, value):
    assert pressure(text, line, window) == value


@pytest.mark.parametrize("flags, rotational", [
    pytest.param({"nvme0n1": "0\n", "sda": "1\n", "sdb": "0\n"}, True, id="one spinning disk among SSDs"),
    pytest.param({"loop0": "1\n", "loop1": "1\n"}, False, id="only loop devices"),
    pytest.param({"ram0": "1", "zram0": "1", "sr0": "1", "nvme0n1": "0"}, False, id="ram zram and sr are left out"),
    pytest.param({"sda": None}, False, id="an unreadable flag is not spinning"),
    pytest.param({}, False, id="no disks"),
])
def test_is_rotational(flags, rotational):
    assert is_rotational(flags) is rotational


@pytest.mark.parametrize("mounts, folder, tmpfs", [
    pytest.param(ROOT_AND_TMP, "/tmp", True, id="/tmp on tmpfs"),
    pytest.param("tmpfs /tmp tmpfs rw 0 0\n/dev/sdb1 /tmp/disk ext4 rw 0 0\n", "/tmp/disk/run", False, id="a longer mount wins"),
    pytest.param(ROOT_AND_TMP, "/tmpfoo", False, id="a sibling with the same prefix is not held"),
    pytest.param(ROOT_AND_TMP, "/home/u/tmp", False, id="the root holds a folder with no mount of its own"),
    pytest.param("/dev/sda1 /tmp ext4 rw 0 0\ntmpfs /tmp tmpfs rw 0 0\n", "/tmp", True, id="the last mount of a point wins"),
    pytest.param("tmpfs /mnt/my\\040tmp tmpfs rw 0 0\n", "/mnt/my tmp/x", True, id="an escaped space in a mount point"),
    pytest.param("tmpfs /mnt/a\\134b tmpfs rw 0 0\n", "/mnt/a\\b", True, id="an escaped backslash in a mount point"),
    pytest.param("tmpfs /tmp tmpfs rw 0 0\n", "/tmp/", True, id="a trailing slash is the same folder"),
    pytest.param(None, "/tmp", False, id="no mounts file is not tmpfs"),
    pytest.param("tmpfs / tmpfs rw 0 0\n", "tmp", False, id="a relative folder is not tmpfs"),
    pytest.param("tmpfs /tmp\n/dev/sda1 / ext4 rw 0 0\n", "/tmp", False, id="a short line is skipped"),
])
def test_on_tmpfs(mounts, folder, tmpfs):
    assert on_tmpfs(mounts, folder) is tmpfs
