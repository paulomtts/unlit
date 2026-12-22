from dataclasses import astuple, dataclass


@dataclass(frozen=True)
class HostFacts:
    """What the machine is: its CPUs, its memory and its swap in MiB, whether its storage spins and whether the temp
    folder is in memory."""

    cores: int
    ram_mb: int
    swap_mb: int
    rotational: bool = False
    temp_on_tmpfs: bool = False


@dataclass(frozen=True)
class HostLoad:
    """How loaded the machine is at one moment, each value `None` when it cannot be read: the one-minute load
    average, the PSI `some avg10` of CPU, memory and IO, the memory `some avg60` and `full avg10`, the available
    memory in MiB and the swap in use in MiB (never below 0)."""

    load1: float | None
    cpu_some10: float | None
    mem_some10: float | None
    mem_some60: float | None
    mem_full10: float | None
    io_some10: float | None
    mem_available_mb: int | None
    swap_used_mb: int | None

    @property
    def readable(self) -> bool:
        """`True` exactly when at least one value is not `None`."""
        return any(value is not None for value in astuple(self))
