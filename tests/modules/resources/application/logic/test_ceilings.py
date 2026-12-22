import pytest

from unlit.modules.resources.application.logic.ceilings import auto_ceilings, ceilings
from unlit.modules.resources.domain.host import HostFacts
from unlit.modules.resources.domain.limits import Ceilings, MachineConfig


def machine(cores: int, gib: int, *, rotational: bool = False, temp_on_tmpfs: bool = False) -> HostFacts:
    """The facts of a machine of `cores` CPUs and `gib` GiB of memory, without swap."""
    return HostFacts(cores=cores, ram_mb=gib * 1024, swap_mb=0, rotational=rotational, temp_on_tmpfs=temp_on_tmpfs)


@pytest.mark.parametrize("config, facts, expected", [
    pytest.param(MachineConfig(), machine(16, 64), Ceilings(8, 4), id="sixteen cores and 64 GiB"),
    pytest.param(MachineConfig(), machine(8, 16), Ceilings(4, 2), id="eight cores and 16 GiB"),
    pytest.param(MachineConfig(), machine(4, 8), Ceilings(2, 1), id="four cores and 8 GiB"),
    pytest.param(MachineConfig(), machine(2, 2), Ceilings(1, 1), id="two cores and 2 GiB"),
    pytest.param(MachineConfig(), machine(64, 256), Ceilings(8, 4), id="sixty-four cores and 256 GiB are capped"),
    pytest.param(MachineConfig(), machine(16, 16, temp_on_tmpfs=True), Ceilings(8, 2),
                 id="a tmpfs temp folder costs memory"),
    pytest.param(MachineConfig(), machine(16, 64, rotational=True), Ceilings(8, 2),
                 id="a spinning disk holds gates at two"),
    pytest.param(MachineConfig(gates_max=12), machine(16, 64), Ceilings(8, 12), id="an explicit 12 wins over auto"),
    pytest.param(MachineConfig(agents_max=20, gates_max=5), machine(16, 64, rotational=True), Ceilings(20, 5),
                 id="an explicit number is not capped by the disk"),
    pytest.param(MachineConfig(mode="fixed"), machine(16, 64), Ceilings(8, 4), id="fixed mode keeps the same ceilings"),
])
def test_ceilings(config, facts, expected):
    assert ceilings(config, facts) == expected


@pytest.mark.parametrize("facts", [
    pytest.param(machine(8, 16), id="eight cores and 16 GiB"),
    pytest.param(machine(16, 16, temp_on_tmpfs=True), id="a tmpfs temp folder"),
])
def test_auto_ceilings_is_ceilings_of_the_defaults(facts):
    assert auto_ceilings(facts) == ceilings(MachineConfig(), facts)
