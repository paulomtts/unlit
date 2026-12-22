from dataclasses import asdict

from unlit.modules.resources.application.logic.host_text import read_facts
from unlit.modules.resources.application.ports.host_reader import HostReader
from unlit.modules.resources.domain.host import HostFacts

CPU_LIST = "/sys/devices/system/cpu/online"
MEMINFO = "/proc/meminfo"


class MachineService:
    def __init__(self, reader: HostReader, governed: bool) -> None:
        self._reader = reader
        self._governed = governed
        self._facts: HostFacts | None = None

    def view(self) -> dict[str, object]:
        """`{"mode": "off"}` when the governor is off, reading nothing; otherwise `{"mode": "adaptive", "facts": {...}}`
        with the machine's facts, read from the host on the first call only and the same on every later call."""
        if not self._governed:
            return {"mode": "off"}
        if self._facts is None:
            self._facts = read_facts(self._reader.read(CPU_LIST), self._reader.read(MEMINFO))
        return {"mode": "adaptive", "facts": asdict(self._facts)}
