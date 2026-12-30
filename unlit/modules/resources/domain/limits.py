from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from unlit.modules.resources.domain.sample import Sample

SlotKind = Literal["agent", "gate"]
"""The two classes of work the governor counts: an agent step and a gate (verification) step."""


Mode = Literal["adaptive", "fixed"]
"""The governor's two modes."""


@dataclass(frozen=True)
class MachineConfig:
    """The `[resources]` settings of the machine file: the governor's mode, the most agents and gates at once (`None`
    is `auto`, derived from the machine) and the nice level of a gate."""

    mode: Mode = "adaptive"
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


DEFAULT_COST_MB: Mapping[SlotKind, int] = {"agent": 1024, "gate": 2048}
"""The cost in MiB of one step of each class while fewer than `COST_MINIMUM` of its steps are measured."""

COST_WINDOW = 50
"""How many of the newest measured steps of a class its cost is judged on."""

COST_LONG_WINDOW = 500
"""How many of the newest measured steps of a class the long window of its cost holds."""

COST_LONG_PERCENT = 95
"""The percentile of the long window a class's cost is held at."""

COST_MINIMUM = 5
"""The fewest measured steps of a class that replace its default cost."""


@dataclass(frozen=True)
class StepUse:
    """What one measured step used: its wall and CPU seconds and its peak resident memory in KiB, each above 0."""

    wall_seconds: float
    cpu_seconds: float
    peak_rss_kb: int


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
