from unlit.modules.resources.domain.host import HostFacts
from unlit.modules.resources.domain.limits import Ceilings, MachineConfig

AGENT_CAP = 8
"""The most agents `auto` allows on any machine."""

GATE_CAP = 4
"""The most gates `auto` allows on any machine."""

ROTATIONAL_GATE_CAP = 2
"""The most gates `auto` allows when a disk spins."""

CORES_PER_AGENT = 2
"""The CPUs `auto` sets aside for each agent."""

CORES_PER_GATE = 4
"""The CPUs `auto` sets aside for each gate."""

GIB_PER_AGENT = 2
"""The GiB of memory `auto` sets aside for each agent."""

GIB_PER_GATE = 4
"""The GiB of memory `auto` sets aside for each gate."""

GIB_PER_GATE_ON_TMPFS = 6
"""The GiB of memory `auto` sets aside for each gate when the temp folder is in memory."""


def auto_ceilings(facts: HostFacts) -> Ceilings:
    """The ceilings of the machine `facts` with `ram_gib = ram_mb // 1024`: agents
    `min(cores // 2, ram_gib // 2)`, at least 1 and at most `AGENT_CAP`; gates `min(cores // 4, ram_gib // G)`, `G`
    being 6 when the temp folder is on tmpfs and 4 otherwise, at least 1 and at most `GATE_CAP`, then at most
    `ROTATIONAL_GATE_CAP` when a disk spins."""
    ram_gib = facts.ram_mb // 1024
    agent = min(max(min(facts.cores // CORES_PER_AGENT, ram_gib // GIB_PER_AGENT), 1), AGENT_CAP)
    per_gate = GIB_PER_GATE_ON_TMPFS if facts.temp_on_tmpfs else GIB_PER_GATE
    gate = min(max(min(facts.cores // CORES_PER_GATE, ram_gib // per_gate), 1), GATE_CAP)
    if facts.rotational:
        gate = min(gate, ROTATIONAL_GATE_CAP)
    return Ceilings(agent=agent, gate=gate)


def ceilings(config: MachineConfig, facts: HostFacts) -> Ceilings:
    """The ceilings of the machine `facts` under `config`: an explicit `agents_max` or `gates_max` is that class's
    ceiling as it is, with no cap; `None` (`auto`) is that class of `auto_ceilings(facts)`. The mode changes nothing."""
    auto = auto_ceilings(facts)
    return Ceilings(
        agent=auto.agent if config.agents_max is None else config.agents_max,
        gate=auto.gate if config.gates_max is None else config.gates_max,
    )
