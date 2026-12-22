from dataclasses import asdict

from unlit.modules.resources.application.logic.ceilings import ceilings
from unlit.modules.resources.application.logic.host_text import is_rotational, on_tmpfs, read_facts, read_load
from unlit.modules.resources.application.logic.machine_config import read_machine_config
from unlit.modules.resources.application.logic.step_cost import class_cost
from unlit.modules.resources.application.ports.host_reader import HostReader
from unlit.modules.resources.application.ports.machine_file import MachineFile
from unlit.modules.resources.application.ports.step_costs import StepCosts
from unlit.modules.resources.domain.host import HostFacts, HostLoad
from unlit.modules.resources.domain.limits import DEFAULT_COST_MB, Costs, MachineConfig

CPU_LIST = "/sys/devices/system/cpu/online"
MEMINFO = "/proc/meminfo"
BLOCK = "/sys/block"
MOUNTS = "/proc/mounts"
LOADAVG = "/proc/loadavg"
PRESSURE = "/proc/pressure"


class MachineService:
    def __init__(
        self, reader: HostReader, machine_file: MachineFile, governed: bool, temp_dir: str, step_costs: StepCosts
    ) -> None:
        self._reader = reader
        self._machine_file = machine_file
        self._governed = governed
        self._temp_dir = temp_dir
        self._step_costs = step_costs
        self._facts: HostFacts | None = None
        self._config: MachineConfig | None = None

    @property
    def config_path(self) -> str:
        """The path of the machine file as text, `""` when there is no config folder."""
        return self._machine_file.path

    def config(self) -> MachineConfig:
        """The settings of the machine file, `MachineConfig()` when there is none; read at the first call that
        succeeds, the same value on every later call. Raises `MachineConfigError` when the file cannot be read, is not
        TOML or breaks a rule; nothing is kept then, and the next call reads the file again."""
        if self._config is None:
            self._config = read_machine_config(self._machine_file.document())
        return self._config

    def facts(self) -> HostFacts:
        """The machine's facts: its CPUs and memory, whether a disk of `/sys/block` spins and whether `temp_dir` is on
        tmpfs by `/proc/mounts`; read from the host on the first call only, the same value on every later call. A file
        that cannot be read is an unknown fact, never an error."""
        if self._facts is None:
            read = self._reader.read
            flags = {name: read(f"{BLOCK}/{name}/queue/rotational") for name in self._reader.names(BLOCK)}
            self._facts = read_facts(
                read(CPU_LIST),
                read(MEMINFO),
                rotational=is_rotational(flags),
                temp_on_tmpfs=on_tmpfs(read(MOUNTS), self._temp_dir),
            )
        return self._facts

    def load(self) -> HostLoad:
        """The machine's load, read from `/proc/loadavg`, `/proc/pressure/{cpu,memory,io}` and `/proc/meminfo` at
        every call; a file that cannot be read gives `None` values, never an error."""
        read = self._reader.read
        return read_load(read(LOADAVG), read(f"{PRESSURE}/cpu"), read(f"{PRESSURE}/memory"), read(f"{PRESSURE}/io"), read(MEMINFO))

    def costs(self) -> Costs:
        """The cost in MiB of one step of each class: `class_cost` of the class's `recent` measured steps with its
        `DEFAULT_COST_MB` as the default, read at every call; a refusing store gives the defaults."""
        recent = self._step_costs.recent
        return Costs(
            agent_mb=class_cost(recent("agent"), DEFAULT_COST_MB["agent"]),
            gate_mb=class_cost(recent("gate"), DEFAULT_COST_MB["gate"]),
        )

    def view(self) -> dict[str, object]:
        """`{"mode": "off"}` when the governor is off, reading nothing; otherwise `{"mode": ..., "facts": {...},
        "pressure": {...}, "ceilings": {"agent": ..., "gate": ...}, "costs": {"agent_mb": ..., "gate_mb": ...}}` with
        the mode of `config()`, the fields of `facts()` and of `load()`, the ceilings of that config on those facts and
        the fields of `costs()`. Raises the `MachineConfigError` of `config()`, before any cost is read."""
        if not self._governed:
            return {"mode": "off"}
        config = self.config()
        facts = self.facts()
        return {
            "mode": config.mode,
            "facts": asdict(facts),
            "pressure": asdict(self.load()),
            "ceilings": asdict(ceilings(config, facts)),
            "costs": asdict(self.costs()),
        }
