from dataclasses import dataclass

from unlit.modules.resources.domain.host import HostLoad


@dataclass(frozen=True)
class Sample:
    """The `seq`-th sample of the machine, taken at `at` (Unix seconds, wall clock), with the live load `load` and the
    number of `agent` and `gate` slots held at that moment."""

    seq: int
    at: float
    load: HostLoad
    agents_running: int
    gates_running: int


@dataclass(frozen=True)
class RingRead:
    """The samples a ring holds, in ascending `seq` order, and whether the ring is damaged."""

    samples: tuple[Sample, ...]
    damaged: bool
