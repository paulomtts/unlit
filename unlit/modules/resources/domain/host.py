from dataclasses import dataclass


@dataclass(frozen=True)
class HostFacts:
    """What the machine is: its CPUs, its memory and its swap in MiB, whether its storage spins and whether the temp
    folder is in memory."""

    cores: int
    ram_mb: int
    swap_mb: int
    rotational: bool = False
    temp_on_tmpfs: bool = False
