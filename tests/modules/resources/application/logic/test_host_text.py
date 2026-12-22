import pytest

from unlit.modules.resources.application.logic.host_text import read_cores, read_facts, read_memory
from unlit.modules.resources.domain.host import HostFacts

MEMINFO = "MemTotal:       67108864 kB\nMemFree:        1024 kB\nSwapTotal:       8388608 kB\n"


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


@pytest.mark.parametrize("online, meminfo, facts", [
    pytest.param("0-15", MEMINFO, HostFacts(16, 65536, 8192), id="sixteen cores and 64 GiB"),
    pytest.param(None, None, HostFacts(4, 8192, 0), id="no files is the unknown machine"),
    pytest.param("0-7", "MemTotal: 16777216 kB\n", HostFacts(8, 16384, 0), id="no swap line is no swap"),
])
def test_read_facts(online, meminfo, facts):
    assert read_facts(online, meminfo) == facts
