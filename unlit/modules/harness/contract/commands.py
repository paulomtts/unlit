from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ReadLimit:
    """Read the usage-limit hit that the end of the `claude` log at `log` reports."""

    log: Path


@dataclass(frozen=True)
class ResolveIsolation:
    """Resolve the isolation request `requested` into the launcher mode this host can run."""

    requested: str
