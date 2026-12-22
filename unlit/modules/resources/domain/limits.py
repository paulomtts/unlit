from dataclasses import dataclass
from typing import Literal

SlotKind = Literal["agent", "gate"]
"""The two classes of work the governor counts: an agent step and a gate (verification) step."""


@dataclass(frozen=True)
class MachineConfig:
    """The `[resources]` settings of the machine file: the governor's mode, the most agents and gates at once (`None`
    is `auto`, derived from the machine) and the nice level of a gate."""

    mode: Literal["adaptive", "fixed"] = "adaptive"
    agents_max: int | None = None
    gates_max: int | None = None
    gate_nice: int = 10


@dataclass(frozen=True)
class Ceilings:
    """The most steps of each class that may run at once on this machine."""

    agent: int
    gate: int

    def of(self, kind: SlotKind) -> int:
        """The ceiling of the class `kind`: `agent` for `"agent"`, `gate` for `"gate"`."""
        return self.agent if kind == "agent" else self.gate
