from dataclasses import dataclass
from typing import Literal

from unlit.modules.resources.domain.sample import Sample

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


@dataclass(frozen=True)
class Costs:
    """The memory in MiB one step of each class is expected to use."""

    agent_mb: int
    gate_mb: int

    def of(self, kind: SlotKind) -> int:
        """The cost of the class `kind`: `agent_mb` for `"agent"`, `gate_mb` for `"gate"`."""
        return self.agent_mb if kind == "agent" else self.gate_mb


@dataclass(frozen=True)
class LimitChange:
    """The limit of the class `kind` went from `old` to `new` at the sample `seq`, for `reason`; `sample` is that
    sample. `old` is `None` only for the reason `start`."""

    seq: int
    kind: SlotKind
    old: int | None
    new: int
    reason: str
    sample: Sample


@dataclass(frozen=True)
class Reading:
    """The limit of each class, the state of the ring, every change of the replay in ascending `seq` order (`agent`
    before `gate` at the same `seq`) and the newest sample that counts (`None` when none counts)."""

    agent: int
    gate: int
    state: Literal["live", "stale", "empty", "damaged"]
    changes: tuple[LimitChange, ...]
    newest: Sample | None

    def of(self, kind: SlotKind) -> int:
        """The limit of the class `kind`: `agent` for `"agent"`, `gate` for `"gate"`."""
        return self.agent if kind == "agent" else self.gate
