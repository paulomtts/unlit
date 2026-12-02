from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ReadLimit:
    """Read the usage-limit hit that the end of the `claude` log at `log` reports."""

    log: Path
